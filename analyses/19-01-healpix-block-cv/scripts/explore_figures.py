#!/usr/bin/env python3
"""Random CV versus HEALPix block CV for a high-RUWE proxy."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.preprocessing import StandardScaler

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.ml_splits import fold_masks, healpix_block_folds, random_folds
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

N_FOLDS = 5
SEED = 0
RUWE_CUT = 1.4


def _prepare(frame: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray, pd.DataFrame]:
    x = np.column_stack(
        [
            pd.to_numeric(frame["bp_rp"], errors="coerce").to_numpy(dtype=float),
            pd.to_numeric(frame["absolute_g_mag"], errors="coerce").to_numpy(dtype=float),
        ]
    )
    y = (pd.to_numeric(frame["ruwe"], errors="coerce").to_numpy(dtype=float) > RUWE_CUT).astype(int)
    sid = pd.to_numeric(frame["source_id"], errors="coerce").to_numpy(dtype=np.int64)
    ok = np.isfinite(x).all(axis=1) & np.isfinite(sid) & np.isfinite(
        pd.to_numeric(frame["ruwe"], errors="coerce").to_numpy(dtype=float)
    )
    return x[ok], y[ok], sid[ok], frame.loc[ok].reset_index(drop=True)


def _cv_scores(
    x: np.ndarray,
    y: np.ndarray,
    folds: np.ndarray,
) -> tuple[list[float], list[float], np.ndarray]:
    aucs: list[float] = []
    briers: list[float] = []
    oof = np.full(len(y), np.nan)
    for fold_id in range(N_FOLDS):
        train, test = fold_masks(folds, fold_id)
        if y[train].sum() == 0 or y[test].sum() == 0:
            continue
        scaler = StandardScaler().fit(x[train])
        model = LogisticRegression(max_iter=1000, random_state=SEED)
        model.fit(scaler.transform(x[train]), y[train])
        prob = model.predict_proba(scaler.transform(x[test]))[:, 1]
        oof[test] = prob
        aucs.append(float(roc_auc_score(y[test], prob)))
        briers.append(float(brier_score_loss(y[test], prob)))
    return aucs, briers, oof


def main() -> None:
    paths = analysis_paths("19-01-healpix-block-cv")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    parent = add_absolute_g_mag(
        load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    )
    x, y, sid, clean = _prepare(parent)

    t0 = time.perf_counter()
    random = random_folds(len(y), n_folds=N_FOLDS, seed=SEED, stratify=y)
    block = healpix_block_folds(sid, n_folds=N_FOLDS, seed=SEED)
    rand_auc, rand_brier, rand_oof = _cv_scores(x, y, random)
    block_auc, block_brier, block_oof = _cv_scores(x, y, block)
    elapsed = time.perf_counter() - t0

    # Spatial structure: mean |OOF residual| in |b| bins for each protocol.
    abs_b = np.abs(pd.to_numeric(clean["b"], errors="coerce").to_numpy(dtype=float))
    bins = np.linspace(0, 90, 7)
    bin_centers = 0.5 * (bins[:-1] + bins[1:])
    rand_resid, block_resid = [], []
    for i in range(len(bins) - 1):
        m = (abs_b >= bins[i]) & (abs_b < bins[i + 1]) & np.isfinite(rand_oof) & np.isfinite(block_oof)
        if m.sum() < 50:
            rand_resid.append(np.nan)
            block_resid.append(np.nan)
            continue
        rand_resid.append(float(np.mean(np.abs(rand_oof[m] - y[m]))))
        block_resid.append(float(np.mean(np.abs(block_oof[m] - y[m]))))

    mean_gap = float(np.nanmean(rand_auc) - np.nanmean(block_auc))
    std_ratio = float(np.nanstd(block_auc) / max(np.nanstd(rand_auc), 1e-6))
    # Support if random CV looks optimistic, or block folds are clearly more variable.
    verdict = "support" if mean_gap > 0.01 or std_ratio > 1.25 else "cut"

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), constrained_layout=True)
    axes[0].boxplot([rand_auc, block_auc], tick_labels=["random", "HEALPix block"])
    axes[0].set_ylabel("Fold ROC-AUC")
    axes[0].set_title(rf"High-RUWE proxy ($N={len(y):,}$, pos={y.mean():.3f})")
    axes[1].plot(bin_centers, rand_resid, "o-", label="random OOF")
    axes[1].plot(bin_centers, block_resid, "s-", label="block OOF")
    axes[1].set_xlabel(r"$|b|$ (deg)")
    axes[1].set_ylabel(r"Mean $|p-\mathrm{label}|$")
    axes[1].set_title("Latitude residual structure")
    axes[1].legend(frameon=False)
    fig.savefig(paths.img_dir / "cv_random_vs_block.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # Sky scatter of block − random OOF probability (where both finite).
    both = np.isfinite(rand_oof) & np.isfinite(block_oof)
    fig, ax = plt.subplots(figsize=(8, 4.2), constrained_layout=True)
    sc = ax.scatter(
        clean.loc[both, "l"],
        clean.loc[both, "b"],
        c=(block_oof - rand_oof)[both],
        s=1,
        cmap="coolwarm",
        vmin=-0.05,
        vmax=0.05,
        rasterized=True,
    )
    ax.set_xlabel(r"$\ell$ (deg)")
    ax.set_ylabel(r"$b$ (deg)")
    ax.set_title("Block − random OOF probability")
    fig.colorbar(sc, ax=ax, label=r"$p_{\mathrm{block}}-p_{\mathrm{random}}$")
    fig.savefig(paths.img_dir / "oof_prob_sky_diff.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    summary = {
        "avenue": "1.1 HEALPix block CV",
        "device": "cpu",
        "elapsed_s": round(elapsed, 3),
        "n": int(len(y)),
        "positive_frac": float(y.mean()),
        "ruwe_cut": RUWE_CUT,
        "n_folds": N_FOLDS,
        "random_auc_mean": float(np.mean(rand_auc)),
        "random_auc_std": float(np.std(rand_auc)),
        "block_auc_mean": float(np.mean(block_auc)),
        "block_auc_std": float(np.std(block_auc)),
        "random_brier_mean": float(np.mean(rand_brier)),
        "block_brier_mean": float(np.mean(block_brier)),
        "auc_mean_gap_random_minus_block": mean_gap,
        "auc_std_ratio_block_over_random": std_ratio,
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
