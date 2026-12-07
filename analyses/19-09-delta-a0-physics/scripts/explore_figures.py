#!/usr/bin/env python3
"""Unconstrained vs soft inequality-constrained Delta A0 vs |b|."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from gaia_common.ml_device import resolve_device
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

SEED = 0
LAMBDA_HINGE = 2.0


def _fit_constrained_torch(x: np.ndarray, delta: np.ndarray, device: str):
    import torch
    import torch.nn as nn

    torch.manual_seed(SEED)
    # Features: |b|, a_map; predict delta.
    model = nn.Sequential(nn.Linear(x.shape[1], 16), nn.Tanh(), nn.Linear(16, 1)).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=1e-2)
    xt = torch.as_tensor(x, dtype=torch.float32, device=device)
    yt = torch.as_tensor(delta, dtype=torch.float32, device=device).view(-1, 1)
    for _ in range(200):
        model.train()
        opt.zero_grad()
        pred = model(xt)
        mse = torch.mean((pred - yt) ** 2)
        # Soft constraint: predicted delta should not be largely positive
        # (stellar A0 above the TGE column).
        hinge_pred = torch.relu(pred.view(-1))
        loss = mse + LAMBDA_HINGE * torch.mean(hinge_pred)
        loss.backward()
        opt.step()
    model.eval()
    with torch.no_grad():
        pred = model(xt).view(-1).detach().cpu().numpy()
    return pred


def main() -> None:
    paths = analysis_paths("19-09-delta-a0-physics")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    frame = load_sample(analysis_paths("14-01-tge-vs-stellar-extinction").sample_parquet_path)
    a_star = pd.to_numeric(frame["azero_gspphot"], errors="coerce").to_numpy(dtype=float)
    a_map = pd.to_numeric(frame["a0_tge"], errors="coerce").to_numpy(dtype=float)
    abs_b = np.abs(pd.to_numeric(frame["b"], errors="coerce").to_numpy(dtype=float))
    ok = np.isfinite(a_star) & np.isfinite(a_map) & np.isfinite(abs_b)
    a_star, a_map, abs_b = a_star[ok], a_map[ok], abs_b[ok]
    frame = frame.loc[ok].reset_index(drop=True)
    delta = a_star - a_map
    viol_frac = float(np.mean(a_star > a_map))

    # Unconstrained: linear delta ~ |b| + a_map
    x = np.column_stack([abs_b, a_map])
    t0 = time.perf_counter()
    lin = LinearRegression().fit(x, delta)
    pred_free = lin.predict(x)
    free_s = time.perf_counter() - t0

    device, device_note = resolve_device()
    # Standardize for torch.
    mu, sig = x.mean(0), x.std(0)
    sig = np.where(sig < 1e-6, 1.0, sig)
    xs = (x - mu) / sig
    if device == "cuda":
        t1 = time.perf_counter()
        pred_con = _fit_constrained_torch(xs, delta, device)
        con_s = time.perf_counter() - t1
        backend = "cuda"
    else:
        # CPU ridge-like: shrink positive deltas.
        t1 = time.perf_counter()
        lin_pos = LinearRegression().fit(x, np.minimum(delta, 0))
        pred_con = lin_pos.predict(x)
        con_s = time.perf_counter() - t1
        backend = "cpu-shrink"
        device = "cpu"

    # Bin means vs |b|
    bins = np.linspace(0, 90, 10)
    centers = 0.5 * (bins[:-1] + bins[1:])

    def bin_mean(values):
        out = []
        for i in range(len(bins) - 1):
            m = (abs_b >= bins[i]) & (abs_b < bins[i + 1])
            out.append(float(np.mean(values[m])) if m.any() else np.nan)
        return out

    obs_bin = bin_mean(delta)
    free_bin = bin_mean(pred_free)
    con_bin = bin_mean(pred_con)
    viol_free = float(np.mean(pred_free > 0))
    viol_con = float(np.mean(pred_con > 0))
    # Support if constraint cuts positive-delta predictions while keeping |b| structure.
    corr_free = float(np.corrcoef(abs_b, pred_free)[0, 1])
    corr_con = float(np.corrcoef(abs_b, pred_con)[0, 1])
    verdict = (
        "support"
        if (viol_con + 0.05 < viol_free) and (abs(corr_con) > 0.5 * abs(corr_free) + 1e-6)
        else "cut"
    )

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), constrained_layout=True)
    axes[0].scatter(a_map, a_star, s=3, c=abs_b, cmap="viridis", alpha=0.35, rasterized=True, vmax=60)
    axes[0].plot([0, 8], [0, 8], "k--", lw=1)
    axes[0].set_xlim(0, 8)
    axes[0].set_ylim(0, 8)
    axes[0].set_xlabel(r"$A_{0,\mathrm{TGE}}$")
    axes[0].set_ylabel(r"$A_{0,\star}$")
    axes[0].set_title(rf"Violations $A_* > A_{{\mathrm{{TGE}}}}$: {viol_frac:.2f}")
    axes[0].set_aspect("equal")

    axes[1].plot(centers, obs_bin, "k-", label="observed")
    axes[1].plot(centers, free_bin, "C0--", label="unconstrained")
    axes[1].plot(centers, con_bin, "C1-", label="soft constraint")
    axes[1].axhline(0, color="0.5", lw=0.8)
    axes[1].set_xlabel(r"$|b|$ (deg)")
    axes[1].set_ylabel(r"Mean $\Delta A_0$")
    axes[1].set_title("Residual vs latitude")
    axes[1].legend(frameon=False, fontsize=7)

    axes[2].hist(pred_free, bins=40, alpha=0.55, density=True, label="unconstrained")
    axes[2].hist(pred_con, bins=40, alpha=0.55, density=True, label="constrained")
    axes[2].axvline(0, color="k", ls="--", lw=1)
    axes[2].set_xlabel(r"Predicted $\Delta A_0$")
    axes[2].set_ylabel("Density")
    axes[2].set_title(rf"backend={backend}")
    axes[2].legend(frameon=False, fontsize=7)
    fig.savefig(paths.img_dir / "delta_a0_constraint.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.5), constrained_layout=True)
    sc = ax.scatter(
        frame["l"],
        frame["b"],
        c=delta,
        s=4,
        cmap="coolwarm",
        alpha=0.45,
        vmin=-2,
        vmax=2,
        rasterized=True,
    )
    ax.set_xlabel(r"$\ell$")
    ax.set_ylabel(r"$b$")
    ax.set_title(r"Observed $\Delta A_0$ on sky")
    ax.set_xlim(360, 0)
    fig.colorbar(sc, ax=ax, label=r"$A_{0,\star}-A_{0,\mathrm{TGE}}$")
    fig.savefig(paths.img_dir / "delta_a0_sky.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    summary = {
        "avenue": "4.4 physics-informed Delta A0",
        "device": device,
        "device_note": device_note,
        "elapsed_s": {"unconstrained": round(free_s, 3), "constrained": round(con_s, 3)},
        "n": int(len(delta)),
        "violation_frac_observed": viol_frac,
        "pred_positive_frac_unconstrained": viol_free,
        "pred_positive_frac_constrained": viol_con,
        "corr_absb_pred_unconstrained": corr_free,
        "corr_absb_pred_constrained": corr_con,
        "lambda_hinge": LAMBDA_HINGE,
        "backend": backend,
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
