#!/usr/bin/env python3
"""Photometry-only vs GSP-Phot pipeline features for distance-diverge labels."""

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
from gaia_common.ml_metrics import plot_reliability
from gaia_common.ml_splits import fold_masks, healpix_block_folds
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

SEED = 0
N_FOLDS = 5
DIVERGE_FRAC = 0.25  # |d_gsp - d_plx| / d_plx


def _cv(x: np.ndarray, y: np.ndarray, folds: np.ndarray) -> tuple[list[float], list[float], np.ndarray]:
    aucs, briers = [], []
    oof = np.full(len(y), np.nan)
    for fold_id in range(N_FOLDS):
        train, test = fold_masks(folds, fold_id)
        if y[train].sum() == 0 or y[test].sum() == 0:
            continue
        scaler = StandardScaler().fit(x[train])
        model = LogisticRegression(max_iter=2000, random_state=SEED)
        model.fit(scaler.transform(x[train]), y[train])
        prob = model.predict_proba(scaler.transform(x[test]))[:, 1]
        oof[test] = prob
        aucs.append(float(roc_auc_score(y[test], prob)))
        briers.append(float(brier_score_loss(y[test], prob)))
    return aucs, briers, oof


def main() -> None:
    paths = analysis_paths("19-07-deredden-leakage")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    frame = add_absolute_g_mag(
        load_sample(analysis_paths("11-01-ap-xp-teaser").sample_parquet_path)
    )
    plx = pd.to_numeric(frame["parallax"], errors="coerce").to_numpy(dtype=float)
    d_plx = np.where(plx > 0, 1000.0 / plx, np.nan)
    d_gsp = pd.to_numeric(frame["distance_gspphot"], errors="coerce").to_numpy(dtype=float)
    rel = np.abs(d_gsp - d_plx) / d_plx
    y = (rel > DIVERGE_FRAC).astype(int)

    phot = np.column_stack(
        [
            pd.to_numeric(frame["bp_rp"], errors="coerce"),
            pd.to_numeric(frame["absolute_g_mag"], errors="coerce"),
            pd.to_numeric(frame["phot_g_mean_mag"], errors="coerce"),
            plx,
        ]
    )
    # Leaky: same-pipeline stellar parameters + A0 used in isochrone-informed fits.
    leaky = np.column_stack(
        [
            phot,
            pd.to_numeric(frame["teff_gspphot"], errors="coerce"),
            pd.to_numeric(frame["logg_gspphot"], errors="coerce"),
            pd.to_numeric(frame["mh_gspphot"], errors="coerce"),
            pd.to_numeric(frame["azero_gspphot"], errors="coerce"),
        ]
    )
    sid = pd.to_numeric(frame["source_id"], errors="coerce").to_numpy(dtype=np.int64)
    ok = (
        np.isfinite(phot).all(1)
        & np.isfinite(leaky).all(1)
        & np.isfinite(rel)
        & np.isfinite(sid)
        & (plx > 0)
    )
    phot, leaky, y, sid, rel = phot[ok], leaky[ok], y[ok], sid[ok], rel[ok]
    frame = frame.loc[ok].reset_index(drop=True)
    a0 = pd.to_numeric(frame["azero_gspphot"], errors="coerce").to_numpy(dtype=float)

    folds = healpix_block_folds(sid, n_folds=N_FOLDS, seed=SEED)
    t0 = time.perf_counter()
    phot_auc, phot_brier, phot_oof = _cv(phot, y, folds)
    leak_auc, leak_brier, leak_oof = _cv(leaky, y, folds)
    elapsed = time.perf_counter() - t0

    gap = float(np.mean(leak_auc) - np.mean(phot_auc))
    # Leakage support if pipeline features inflate AUC over photometry alone.
    verdict = "support" if gap > 0.03 else "cut"

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), constrained_layout=True)
    axes[0].boxplot([phot_auc, leak_auc], tick_labels=["photometry", "phot+GSP-Phot"])
    axes[0].set_ylabel("Block-fold ROC-AUC")
    axes[0].set_title(rf"Distance diverge >{DIVERGE_FRAC:.0%} ($N={len(y):,}$)")

    plot_reliability(y, phot_oof, ax=axes[1], label="photometry")
    plot_reliability(y, leak_oof, ax=axes[1], label="leaky pipeline")
    axes[1].legend(frameon=False, fontsize=8)
    axes[1].set_title("Reliability (OOF)")

    d_plx_ok = 1000.0 / pd.to_numeric(frame["parallax"], errors="coerce").to_numpy(dtype=float)
    d_gsp_ok = pd.to_numeric(frame["distance_gspphot"], errors="coerce").to_numpy(dtype=float)
    sc = axes[2].scatter(
        d_plx_ok,
        d_gsp_ok,
        c=a0,
        s=2,
        cmap="magma",
        alpha=0.3,
        rasterized=True,
        vmin=0,
        vmax=float(np.nanpercentile(a0, 95)),
    )
    lim = [0, 5000]
    axes[2].plot(lim, lim, "k--", lw=1)
    axes[2].set_xlim(*lim)
    axes[2].set_ylim(*lim)
    axes[2].set_xlabel(r"$d_{\varpi}$ (pc)")
    axes[2].set_ylabel(r"$d_{\mathrm{GSP}}$ (pc)")
    axes[2].set_title(r"Distances coloured by $A_{0,\star}$")
    fig.colorbar(sc, ax=axes[2], fraction=0.046, label=r"$A_0$")
    fig.savefig(paths.img_dir / "leakage_auc_reliability.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 5), constrained_layout=True)
    axes[0].hexbin(frame["bp_rp"], frame["absolute_g_mag"], gridsize=60, cmap="viridis", mincnt=3)
    axes[0].set_xlim(-0.5, 3.5)
    axes[0].set_ylim(14, -2)
    axes[0].set_xlabel(r"$BP-RP$")
    axes[0].set_ylabel(r"$M_G$")
    axes[0].set_title("Observed CMD")
    diverge = y.astype(bool)
    axes[1].scatter(
        frame.loc[~diverge, "bp_rp"],
        frame.loc[~diverge, "absolute_g_mag"],
        s=1,
        c="0.7",
        alpha=0.15,
        rasterized=True,
    )
    axes[1].scatter(
        frame.loc[diverge, "bp_rp"],
        frame.loc[diverge, "absolute_g_mag"],
        s=2,
        c="C3",
        alpha=0.35,
        rasterized=True,
        label=rf"diverge ($N={int(diverge.sum()):,}$)",
    )
    axes[1].set_xlim(-0.5, 3.5)
    axes[1].set_ylim(14, -2)
    axes[1].set_xlabel(r"$BP-RP$")
    axes[1].set_ylabel(r"$M_G$")
    axes[1].set_title(r"Where $d_{\mathrm{GSP}}$ diverges from $d_{\varpi}$")
    axes[1].legend(loc="lower left", fontsize=8, frameon=False)
    fig.savefig(paths.img_dir / "cmd_observed_vs_circular.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    summary = {
        "avenue": "4.1 dereddening circularity / leakage",
        "device": "cpu",
        "elapsed_s": round(elapsed, 3),
        "n": int(len(y)),
        "positive_frac": float(y.mean()),
        "diverge_frac_threshold": DIVERGE_FRAC,
        "phot_auc_mean": float(np.mean(phot_auc)),
        "phot_auc_std": float(np.std(phot_auc)),
        "leaky_auc_mean": float(np.mean(leak_auc)),
        "leaky_auc_std": float(np.std(leak_auc)),
        "auc_gap_leaky_minus_phot": gap,
        "phot_brier_mean": float(np.mean(phot_brier)),
        "leaky_brier_mean": float(np.mean(leak_brier)),
        "verdict": verdict,
        "note": "Leaky features add GSP-Phot Teff/logg/[M/H]/A0 to photometry when predicting distance diverge.",
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
