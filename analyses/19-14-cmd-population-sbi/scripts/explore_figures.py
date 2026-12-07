#!/usr/bin/env python3
"""Toy CMD SBI: closed-form estimators vs amortized neural posterior."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.ml_device import resolve_device
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

SEED = 0
N_STAR = 2_000
N_TRAIN = 2_500
N_TEST = 400
BINARY_OFFSET = 0.75
RIDGE_BRIGHT = 0.60
UNRED_COLOUR = 1.0  # didactic MS colour anchor


def _simulate_catalog(
    rng: np.random.Generator,
    f_b: float,
    age_shift: float,
    reddening: float,
    n: int = N_STAR,
) -> tuple[np.ndarray, np.ndarray]:
    """Toy MS: colour ~ N(1,0.25), MG ~ 3.5 + 3.2*colour + age + noise; binaries; reddening."""
    colour = rng.normal(1.0, 0.28, size=n)
    mg = 3.5 + 3.2 * colour + age_shift + rng.normal(0.0, 0.25, size=n)
    binary = rng.random(n) < f_b
    mg = mg.copy()
    mg[binary] -= BINARY_OFFSET + rng.normal(0.0, 0.05, size=int(binary.sum()))
    # Reddening: shift colour red and MG fainter (didactic R~3).
    colour = colour + reddening
    mg = mg + 3.0 * reddening
    return colour, mg


def _summaries(colour: np.ndarray, mg: np.ndarray) -> np.ndarray:
    """Fixed-length summary vector for SBI."""
    ok = np.isfinite(colour) & np.isfinite(mg)
    c, m = colour[ok], mg[ok]
    if len(c) < 50:
        return np.full(8, np.nan)
    # Approximate ridge as linear MS for speed in the sim loop.
    ridge = 3.5 + 3.2 * (c - 0.0)  # unreddened ridge in intrinsic colour approx
    # Use observed colour with a naive ridge in observed space:
    ridge_obs = 3.5 + 3.2 * c
    bright = (ridge_obs - m) >= RIDGE_BRIGHT
    return np.array(
        [
            float(np.median(c)),
            float(np.median(m)),
            float(np.std(c)),
            float(np.std(m)),
            float(bright.mean()),
            float(np.percentile(c, 90) - np.percentile(c, 10)),
            float(np.percentile(m, 90) - np.percentile(m, 10)),
            float(np.mean(m)),
        ],
        dtype=float,
    )


def _closed_form(summaries: np.ndarray) -> np.ndarray:
    """Degenerate inversions from summaries: [f_b, age_shift, E]."""
    med_c, med_m, _, _, bright_frac, *_ = summaries
    f_b = float(np.clip(bright_frac / 0.85, 0.0, 1.0))
    e_hat = float(np.clip(med_c - UNRED_COLOUR, 0.0, 1.5))
    # Age from median MG after a crude reddening undo — still entangled.
    age = float(med_m - 3.0 * e_hat - (3.5 + 3.2 * UNRED_COLOUR))
    return np.array([f_b, age, e_hat], dtype=float)


def _make_dataset(rng: np.random.Generator, n: int) -> tuple[np.ndarray, np.ndarray]:
    x = np.zeros((n, 8), dtype=float)
    theta = np.zeros((n, 3), dtype=float)
    for i in range(n):
        f_b = float(rng.uniform(0.05, 0.55))
        age = float(rng.uniform(-1.0, 1.5))
        e = float(rng.uniform(0.0, 0.8))
        colour, mg = _simulate_catalog(rng, f_b, age, e)
        x[i] = _summaries(colour, mg)
        theta[i] = (f_b, age, e)
    return x, theta


def _train_net(x_train: np.ndarray, y_train: np.ndarray, x_val: np.ndarray, y_val: np.ndarray, device: str):
    import torch
    import torch.nn as nn

    torch.manual_seed(SEED)
    model = nn.Sequential(
        nn.Linear(x_train.shape[1], 64),
        nn.ReLU(),
        nn.Linear(64, 32),
        nn.ReLU(),
        nn.Linear(32, 3),
    ).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=1e-2)
    loss_fn = nn.MSELoss()
    xt = torch.as_tensor(x_train, dtype=torch.float32, device=device)
    yt = torch.as_tensor(y_train, dtype=torch.float32, device=device)
    xv = torch.as_tensor(x_val, dtype=torch.float32, device=device)
    yv = torch.as_tensor(y_val, dtype=torch.float32, device=device)
    best_state, best, stale = None, float("inf"), 0
    for _ in range(200):
        model.train()
        opt.zero_grad()
        loss = loss_fn(model(xt), yt)
        loss.backward()
        opt.step()
        model.eval()
        with torch.no_grad():
            val = float(loss_fn(model(xv), yv))
        if val + 1e-5 < best:
            best, best_state, stale = val, {k: v.detach().clone() for k, v in model.state_dict().items()}, 0
        else:
            stale += 1
            if stale >= 15:
                break
    if best_state is not None:
        model.load_state_dict(best_state)
    model.eval()
    return model


def _predict_net(model, x: np.ndarray, device: str) -> np.ndarray:
    import torch

    with torch.no_grad():
        pred = model(torch.as_tensor(x, dtype=torch.float32, device=device))
    return pred.detach().cpu().numpy()


def _mae(pred: np.ndarray, true: np.ndarray) -> np.ndarray:
    return np.mean(np.abs(pred - true), axis=0)


def _clip_params(theta: np.ndarray) -> np.ndarray:
    """Physical bounds: f_b in [0,1], E >= 0."""
    out = np.asarray(theta, dtype=float).copy()
    if out.ndim == 1:
        out[0] = np.clip(out[0], 0.0, 1.0)
        out[2] = np.clip(out[2], 0.0, 1.5)
        return out
    out[:, 0] = np.clip(out[:, 0], 0.0, 1.0)
    out[:, 2] = np.clip(out[:, 2], 0.0, 1.5)
    return out


def main() -> None:
    paths = analysis_paths("19-14-cmd-population-sbi")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    rng = np.random.default_rng(SEED)

    t0 = time.perf_counter()
    x_all, theta_all = _make_dataset(rng, N_TRAIN + N_TEST)
    x_train, x_test = x_all[:N_TRAIN], x_all[N_TRAIN:]
    y_train, y_test = theta_all[:N_TRAIN], theta_all[N_TRAIN:]
    # Val split from train
    n_val = max(200, N_TRAIN // 5)
    x_fit, y_fit = x_train[:-n_val], y_train[:-n_val]
    x_val, y_val = x_train[-n_val:], y_train[-n_val:]

    scaler_x = StandardScaler().fit(x_fit)
    scaler_y = StandardScaler().fit(y_fit)
    x_fit_s = scaler_x.transform(x_fit)
    x_val_s = scaler_x.transform(x_val)
    x_test_s = scaler_x.transform(x_test)
    y_fit_s = scaler_y.transform(y_fit)
    y_val_s = scaler_y.transform(y_val)

    closed_test = np.vstack([_closed_form(row) for row in x_test])
    mae_closed = _mae(closed_test, y_test)

    device, device_note = resolve_device()
    if device == "cpu-numpy":
        # Linear fallback in summary space.
        from sklearn.linear_model import Ridge

        ridge = Ridge(alpha=1.0).fit(x_fit_s, y_fit)
        net_test = _clip_params(ridge.predict(x_test_s))
        backend = "cpu-ridge"
        model = ridge

        def predict(x):
            return _clip_params(ridge.predict(x))

    else:
        fit_device = device if device == "cuda" else "cpu"
        model = _train_net(x_fit_s, y_fit_s, x_val_s, y_val_s, fit_device)
        net_test = _clip_params(
            scaler_y.inverse_transform(_predict_net(model, x_test_s, fit_device))
        )
        backend = fit_device

        def predict(x):
            return _clip_params(scaler_y.inverse_transform(_predict_net(model, x, fit_device)))

    mae_net = _mae(net_test, y_test)
    sim_s = time.perf_counter() - t0

    # Real MS box summaries.
    parent = add_absolute_g_mag(
        load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    )
    ms = parent.loc[
        (parent["bp_rp"] > 0.4)
        & (parent["bp_rp"] < 1.8)
        & (parent["absolute_g_mag"] > 2.0)
        & (parent["absolute_g_mag"] < 9.0)
    ].dropna(subset=["bp_rp", "absolute_g_mag"])
    real_sum = _summaries(ms["bp_rp"].to_numpy(dtype=float), ms["absolute_g_mag"].to_numpy(dtype=float))
    real_closed = _closed_form(real_sum)
    real_net = predict(scaler_x.transform(real_sum.reshape(1, -1)))[0]

    # Degeneracy demo: fixed summaries-ish path — vary E and age that closed form confuses.
    demo_true = []
    demo_closed = []
    demo_net = []
    for e, age in [(0.1, 0.8), (0.5, -0.2), (0.7, -0.8)]:
        c, m = _simulate_catalog(rng, 0.25, age, e, n=N_STAR)
        s = _summaries(c, m)
        demo_true.append((0.25, age, e))
        demo_closed.append(_closed_form(s))
        demo_net.append(predict(scaler_x.transform(s.reshape(1, -1)))[0])
    demo_true = np.asarray(demo_true)
    demo_closed = np.asarray(demo_closed)
    demo_net = np.asarray(demo_net)

    # Support if neural beats closed-form on f_b and age (where closed-form fails).
    # Reddening from median colour is already easy; not required for support.
    improve_fb = float(mae_closed[0] - mae_net[0])
    improve_age = float(mae_closed[1] - mae_net[1])
    improve_e = float(mae_closed[2] - mae_net[2])
    verdict = "support" if (improve_fb > 0.1 and improve_age > 0.05) else "cut"

    labels = [r"$f_b$", r"$\Delta_{\mathrm{age}}$", r"$E$"]
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.2), constrained_layout=True)
    for i, ax in enumerate(axes):
        ax.scatter(y_test[:, i], closed_test[:, i], s=10, alpha=0.45, label="closed-form", c="C0")
        ax.scatter(y_test[:, i], net_test[:, i], s=10, alpha=0.45, label=f"neural ({backend})", c="C1")
        lim = [
            float(np.min(y_test[:, i]) - 0.1),
            float(np.max(y_test[:, i]) + 0.1),
        ]
        ax.plot(lim, lim, "k--", lw=1)
        ax.set_xlim(*lim)
        ax.set_ylim(*lim)
        ax.set_xlabel("True")
        ax.set_ylabel("Estimated")
        ax.set_title(rf"{labels[i]}  MAE {mae_closed[i]:.2f}→{mae_net[i]:.2f}")
        ax.set_aspect("equal", adjustable="box")
        if i == 0:
            ax.legend(fontsize=7, frameon=False)
    fig.savefig(paths.img_dir / "sbi_sim_recovery.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), constrained_layout=True)
    # Degeneracy: age vs E recovery for the three demos
    axes[0].scatter(demo_true[:, 2], demo_true[:, 1], s=80, marker="*", c="k", label="true")
    axes[0].scatter(demo_closed[:, 2], demo_closed[:, 1], s=50, c="C0", label="closed-form")
    axes[0].scatter(demo_net[:, 2], demo_net[:, 1], s=50, c="C1", label="neural")
    for i in range(len(demo_true)):
        axes[0].plot(
            [demo_true[i, 2], demo_closed[i, 2]],
            [demo_true[i, 1], demo_closed[i, 1]],
            "C0-",
            lw=0.8,
            alpha=0.5,
        )
        axes[0].plot(
            [demo_true[i, 2], demo_net[i, 2]],
            [demo_true[i, 1], demo_net[i, 1]],
            "C1-",
            lw=0.8,
            alpha=0.5,
        )
    axes[0].set_xlabel(r"$E$")
    axes[0].set_ylabel(r"$\Delta_{\mathrm{age}}$")
    axes[0].set_title("Entangled pair: closed-form vs neural")
    axes[0].legend(fontsize=7, frameon=False)

    # Real CMD
    axes[1].hexbin(ms["bp_rp"], ms["absolute_g_mag"], gridsize=60, cmap="viridis", mincnt=3)
    axes[1].set_xlim(0.2, 2.0)
    axes[1].set_ylim(9, 2)
    axes[1].set_xlabel(r"$BP-RP$")
    axes[1].set_ylabel(r"$M_G$")
    axes[1].set_title(
        rf"Real MS box $N={len(ms):,}$"
        "\n"
        rf"closed $f_b$={real_closed[0]:.2f} $E$={real_closed[2]:.2f} | "
        rf"net $f_b$={real_net[0]:.2f} $E$={real_net[2]:.2f}"
    )
    fig.savefig(paths.img_dir / "sbi_degeneracy_and_real.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # MAE bar chart
    fig, ax = plt.subplots(figsize=(6.5, 4), constrained_layout=True)
    xpos = np.arange(3)
    ax.bar(xpos - 0.2, mae_closed, 0.4, label="closed-form")
    ax.bar(xpos + 0.2, mae_net, 0.4, label=f"neural ({backend})")
    ax.set_xticks(xpos)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Holdout MAE")
    ax.set_title("Simulation recovery")
    ax.legend(frameon=False)
    fig.savefig(paths.img_dir / "sbi_mae_bars.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    summary = {
        "avenue": "2-3 SBI / forward modeling",
        "device": device if backend != "cpu-ridge" else "cpu",
        "device_note": device_note,
        "backend": backend,
        "elapsed_s": round(sim_s, 3),
        "n_train_sims": N_TRAIN,
        "n_test_sims": N_TEST,
        "n_stars_per_sim": N_STAR,
        "n_real_ms_box": int(len(ms)),
        "mae_closed_form": {
            "f_b": float(mae_closed[0]),
            "age_shift": float(mae_closed[1]),
            "reddening": float(mae_closed[2]),
        },
        "mae_neural": {
            "f_b": float(mae_net[0]),
            "age_shift": float(mae_net[1]),
            "reddening": float(mae_net[2]),
        },
        "mae_improvement_f_b": improve_fb,
        "mae_improvement_age": improve_age,
        "mae_improvement_reddening": improve_e,
        "real_closed_form": {
            "f_b": float(real_closed[0]),
            "age_shift": float(real_closed[1]),
            "reddening": float(real_closed[2]),
        },
        "real_neural": {
            "f_b": float(real_net[0]),
            "age_shift": float(real_net[1]),
            "reddening": float(real_net[2]),
        },
        "note": "Toy simulator; real-data params are illustrative under misspecification.",
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
