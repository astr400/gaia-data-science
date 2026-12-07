#!/usr/bin/env python3
"""Blended-flag baseline versus post-flag autoencoder anomaly scores."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.ml_device import resolve_device
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

SEED = 0
FEATURE_COLS = ("bp_rp", "absolute_g_mag", "ruwe", "parallax", "pmra", "pmdec")
TOP_FRAC = 0.02


def _features(frame: pd.DataFrame) -> np.ndarray:
    return np.column_stack(
        [pd.to_numeric(frame[c], errors="coerce").to_numpy(dtype=float) for c in FEATURE_COLS]
    )


def _train_ae_torch(x_train: np.ndarray, x_val: np.ndarray, device: str):
    import torch
    import torch.nn as nn

    torch.manual_seed(SEED)
    d = x_train.shape[1]
    model = nn.Sequential(
        nn.Linear(d, 16),
        nn.ReLU(),
        nn.Linear(16, 4),
        nn.ReLU(),
        nn.Linear(4, 16),
        nn.ReLU(),
        nn.Linear(16, d),
    ).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=1e-2)
    loss_fn = nn.MSELoss()
    xt = torch.as_tensor(x_train, dtype=torch.float32, device=device)
    xv = torch.as_tensor(x_val, dtype=torch.float32, device=device)
    best_state = None
    best = float("inf")
    stale = 0
    for _ in range(120):
        model.train()
        opt.zero_grad()
        loss = loss_fn(model(xt), xt)
        loss.backward()
        opt.step()
        model.eval()
        with torch.no_grad():
            val = float(loss_fn(model(xv), xv))
        if val + 1e-5 < best:
            best = val
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
            stale = 0
        else:
            stale += 1
            if stale >= 12:
                break
    if best_state is not None:
        model.load_state_dict(best_state)
    model.eval()
    return model


def _score_torch(model, x: np.ndarray, device: str) -> np.ndarray:
    import torch

    with torch.no_grad():
        xt = torch.as_tensor(x, dtype=torch.float32, device=device)
        recon = model(xt)
        mse = ((recon - xt) ** 2).mean(dim=1)
    return mse.detach().cpu().numpy()


def _train_ae_numpy(x_train: np.ndarray, x_val: np.ndarray):
    """Linear bottleneck PCA-like fallback when CUDA/torch unavailable."""
    # Use truncated SVD via eig of covariance as a cheap AE stand-in.
    mu = x_train.mean(axis=0)
    xc = x_train - mu
    _, _, vt = np.linalg.svd(xc, full_matrices=False)
    w = vt[:4].T  # d x 4

    def score(x: np.ndarray) -> np.ndarray:
        z = (x - mu) @ w
        recon = z @ w.T + mu
        return np.mean((recon - x) ** 2, axis=1)

    return score


def main() -> None:
    paths = analysis_paths("19-05-blended-anomaly")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    sample = add_absolute_g_mag(
        load_sample(analysis_paths("03-volume-limited-cmd").sample_parquet_path)
    )
    raw = _features(sample)
    blended = pd.to_numeric(sample["blended"], errors="coerce").fillna(0).to_numpy(dtype=float) > 0.5
    ok = np.isfinite(raw).all(axis=1)
    sample = sample.loc[ok].reset_index(drop=True)
    raw = raw[ok]
    blended = blended[ok]

    device, device_note = resolve_device()
    scaler = StandardScaler().fit(raw[~blended])
    xs = scaler.transform(raw)

    t0 = time.perf_counter()
    x_nb = xs[~blended]
    x_tr, x_va = train_test_split(x_nb, test_size=0.2, random_state=SEED)
    if device in ("cuda", "cpu"):
        try:
            import torch  # noqa: F401

            model = _train_ae_torch(x_tr, x_va, device if device == "cuda" else "cpu")
            scores = _score_torch(model, xs, device if device == "cuda" else "cpu")
            backend = device
        except Exception as exc:
            device_note = f"{device_note}; torch AE failed ({exc}); numpy fallback"
            score_fn = _train_ae_numpy(x_tr, x_va)
            scores = score_fn(xs)
            backend = "cpu-numpy"
            device = "cpu-numpy"
    else:
        score_fn = _train_ae_numpy(x_tr, x_va)
        scores = score_fn(xs)
        backend = "cpu-numpy"
    elapsed = time.perf_counter() - t0

    thr = float(np.quantile(scores, 1.0 - TOP_FRAC))
    anomaly = scores >= thr
    unflagged_anom = anomaly & ~blended
    flagged_ok = blended & ~anomaly
    # Support if a meaningful share of top anomalies are unflagged (need audit).
    unflagged_share = float(unflagged_anom.sum() / max(anomaly.sum(), 1))
    verdict = "support" if unflagged_share > 0.3 else "cut"

    fig, axes = plt.subplots(1, 2, figsize=(11, 5), constrained_layout=True)
    plot_cmd(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        ax=axes[0],
        gridsize=55,
        title=rf"Volume sample ($N={len(sample):,}$)",
        ylim=(-1, 16),
        mincnt=2,
    )
    axes[0].scatter(
        sample.loc[blended, "bp_rp"],
        sample.loc[blended, "absolute_g_mag"],
        s=8,
        c="C1",
        alpha=0.6,
        label=rf"blended ($N={int(blended.sum()):,}$)",
    )
    axes[0].legend(loc="lower left", fontsize=8, frameon=False)

    axes[1].scatter(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        s=3,
        c="0.8",
        alpha=0.2,
        rasterized=True,
    )
    axes[1].scatter(
        sample.loc[unflagged_anom, "bp_rp"],
        sample.loc[unflagged_anom, "absolute_g_mag"],
        s=14,
        c="C3",
        alpha=0.8,
        label=rf"unflagged top-{TOP_FRAC:.0%} ($N={int(unflagged_anom.sum()):,}$)",
    )
    axes[1].scatter(
        sample.loc[anomaly & blended, "bp_rp"],
        sample.loc[anomaly & blended, "absolute_g_mag"],
        s=14,
        c="C0",
        alpha=0.8,
        label=rf"flagged ∩ anomaly ($N={int((anomaly & blended).sum()):,}$)",
    )
    axes[1].set_xlim(-0.5, 3.5)
    axes[1].set_ylim(16, -1)
    axes[1].set_xlabel(r"$BP-RP$")
    axes[1].set_ylabel(r"$M_G$")
    axes[1].set_title("AE anomalies vs blended flag")
    axes[1].legend(loc="lower left", fontsize=7, frameon=False)
    fig.savefig(paths.img_dir / "cmd_blended_vs_anomaly.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), constrained_layout=True)
    axes[0].hist(np.log10(scores[~blended] + 1e-12), bins=40, alpha=0.7, label="not blended")
    axes[0].hist(np.log10(scores[blended] + 1e-12), bins=40, alpha=0.7, label="blended")
    axes[0].axvline(np.log10(thr + 1e-12), color="k", ls="--", lw=1)
    axes[0].set_xlabel(r"$\log_{10}$ reconstruction MSE")
    axes[0].set_ylabel("Count")
    axes[0].legend(frameon=False)
    axes[0].set_title(f"backend={backend}")

    axes[1].scatter(
        sample.loc[unflagged_anom, "l"],
        sample.loc[unflagged_anom, "b"],
        s=12,
        c="C3",
        alpha=0.7,
        label="unflagged anomaly",
    )
    axes[1].scatter(
        sample.loc[blended, "l"],
        sample.loc[blended, "b"],
        s=8,
        c="C1",
        alpha=0.4,
        label="blended flag",
    )
    axes[1].set_xlabel(r"$\ell$ (deg)")
    axes[1].set_ylabel(r"$b$ (deg)")
    axes[1].set_title("Sky audit")
    axes[1].legend(frameon=False, fontsize=7)
    fig.savefig(paths.img_dir / "score_hist_and_sky.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    summary = {
        "avenue": "2.3 blended anomaly post-flag",
        "device": device,
        "device_note": device_note,
        "elapsed_s": round(elapsed, 3),
        "n": int(len(sample)),
        "n_blended": int(blended.sum()),
        "top_frac": TOP_FRAC,
        "score_threshold": thr,
        "n_anomaly": int(anomaly.sum()),
        "n_unflagged_anomaly": int(unflagged_anom.sum()),
        "n_flagged_not_anomaly": int(flagged_ok.sum()),
        "unflagged_share_of_anomaly": unflagged_share,
        "features": list(FEATURE_COLS),
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
