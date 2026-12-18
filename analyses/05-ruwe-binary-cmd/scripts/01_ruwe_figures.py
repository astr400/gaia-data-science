#!/usr/bin/env python3
"""Export RUWE-split CMD figures for the binary-proxy chapter."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler

from gaia_common.clustering import cmd_ridge_track, interpolate_ridge_mg
from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

BINARY_OFFSET = 0.75
SOFT_THRESHOLD = 0.5
SEED = 0


def main() -> None:
    paths = analysis_paths("05-ruwe-binary-cmd")
    poc = analysis_paths("01-poc-hr-diagram")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    paths.cache_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    threshold = 1.4
    sample = add_absolute_g_mag(load_sample(poc.sample_parquet_path))
    with_ruwe = sample.dropna(subset=["ruwe"]).copy()
    high = with_ruwe.loc[with_ruwe["ruwe"] > threshold]
    low = with_ruwe.loc[with_ruwe["ruwe"] <= threshold]

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), sharex=True, sharey=True)
    plot_cmd(
        low["bp_rp"],
        low["absolute_g_mag"],
        ax=axes[0],
        gridsize=80,
        title=f"RUWE ≤ {threshold} (N={len(low):,})",
    )
    plot_cmd(
        high["bp_rp"],
        high["absolute_g_mag"],
        ax=axes[1],
        gridsize=50,
        title=f"RUWE > {threshold} (N={len(high):,})",
    )
    fig.tight_layout()
    split = fig_dir / "cmd_ruwe_split.png"
    fig.savefig(split, dpi=160, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    plot_cmd(
        low["bp_rp"],
        low["absolute_g_mag"],
        ax=ax,
        gridsize=80,
        title="High RUWE over low-RUWE density",
    )
    ax.scatter(
        high["bp_rp"],
        high["absolute_g_mag"],
        s=2,
        c="tomato",
        alpha=0.25,
        label=f"RUWE>{threshold}",
    )
    ax.legend(loc="lower left")
    fig.tight_layout()
    overlay = fig_dir / "cmd_ruwe_overlay.png"
    fig.savefig(overlay, dpi=160, bbox_inches="tight")
    plt.close(fig)

    # Soft vs hard binary proxy: RUWE∪ridge excess vs GMM on CMD residuals.
    work = with_ruwe.dropna(subset=["bp_rp", "absolute_g_mag"]).copy()
    ridge = cmd_ridge_track(work["bp_rp"], work["absolute_g_mag"], prefer="faint")
    ridge_mg = interpolate_ridge_mg(ridge, work["bp_rp"])
    delta = ridge_mg - work["absolute_g_mag"].to_numpy(dtype=float)
    ok = np.isfinite(delta)
    work = work.loc[ok].reset_index(drop=True)
    delta = delta[ok]
    ruwe = pd.to_numeric(work["ruwe"], errors="coerce").to_numpy(dtype=float)
    hard = (ruwe > threshold) | (delta >= BINARY_OFFSET)
    # Photometric (ridge excess) vs astrometric (RUWE) proxy cross-tab,
    # on stars with a defined ridge and a published RUWE.
    phot = delta >= BINARY_OFFSET
    ast = ruwe > threshold
    crosstab = {
        "n_common": int(len(work)),
        "n_phot": int(phot.sum()),
        "n_ruwe_hi": int(ast.sum()),
        "phot_true_ruwe_true": int((phot & ast).sum()),
        "phot_true_ruwe_false": int((phot & ~ast).sum()),
        "phot_false_ruwe_true": int((~phot & ast).sum()),
        "phot_false_ruwe_false": int((~phot & ~ast).sum()),
    }
    features = np.column_stack(
        [delta, pd.to_numeric(work["bp_rp"], errors="coerce").to_numpy(dtype=float)]
    )
    finite = np.isfinite(features).all(axis=1)
    work = work.loc[finite].reset_index(drop=True)
    features = features[finite]
    hard = hard[finite]
    xs = StandardScaler().fit_transform(features)
    gmm = GaussianMixture(n_components=2, covariance_type="full", random_state=SEED)
    gmm.fit(xs)
    bright_k = int(np.argmax(gmm.means_[:, 0]))
    gmm_prob = gmm.predict_proba(xs)[:, bright_k]
    gmm_label = gmm_prob >= SOFT_THRESHOLD
    disagree_frac = float(np.mean(hard != gmm_label))

    fig, axes = plt.subplots(1, 2, figsize=(11, 5), constrained_layout=True)
    axes[0].scatter(
        work.loc[~hard, "bp_rp"],
        work.loc[~hard, "absolute_g_mag"],
        s=1,
        c="0.7",
        alpha=0.15,
        rasterized=True,
    )
    axes[0].scatter(
        work.loc[hard, "bp_rp"],
        work.loc[hard, "absolute_g_mag"],
        s=2,
        c="C1",
        alpha=0.35,
        rasterized=True,
        label=rf"hard ($N={int(hard.sum()):,}$)",
    )
    axes[0].set_xlim(-0.5, 3.5)
    axes[0].set_ylim(14, -2)
    axes[0].set_xlabel(r"$BP-RP$")
    axes[0].set_ylabel(r"$M_G$")
    axes[0].set_title(r"Hard: $\mathrm{RUWE}>1.4$ or ridge excess")
    axes[0].legend(loc="lower left", fontsize=8, frameon=False)
    sc = axes[1].scatter(
        work["bp_rp"],
        work["absolute_g_mag"],
        c=gmm_prob,
        s=1,
        cmap="magma",
        alpha=0.35,
        rasterized=True,
        vmin=0,
        vmax=1,
    )
    axes[1].set_xlim(-0.5, 3.5)
    axes[1].set_ylim(14, -2)
    axes[1].set_xlabel(r"$BP-RP$")
    axes[1].set_ylabel(r"$M_G$")
    axes[1].set_title(rf"Soft ridge membership (disagree {disagree_frac:.0%})")
    fig.colorbar(sc, ax=axes[1], fraction=0.046, label=r"$P$(bright)")
    soft = fig_dir / "cmd_hard_vs_soft_binary.png"
    fig.savefig(soft, dpi=160, bbox_inches="tight")
    plt.close(fig)

    summary = pd.DataFrame(
        [
            {"subset": "all POC", "N": len(sample)},
            {"subset": "RUWE missing", "N": int(sample["ruwe"].isna().sum())},
            {"subset": f"RUWE ≤ {threshold}", "N": len(low)},
            {"subset": f"RUWE > {threshold}", "N": len(high)},
        ]
    )
    summary.to_csv(paths.cache_dir / "ruwe_counts.csv", index=False)

    meta = {
        "figures": ["cmd_ruwe_split.png", "cmd_ruwe_overlay.png", "cmd_hard_vs_soft_binary.png"],
        "threshold": threshold,
        "n_low": len(low),
        "n_high": len(high),
        "n_hard_proxy": int(hard.sum()),
        "n_soft_proxy": int(gmm_label.sum()),
        "hard_soft_disagree_frac": round(disagree_frac, 4),
        "phot_ruwe_crosstab": crosstab,
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Wrote {split.name}, {overlay.name}, {soft.name}, ruwe_counts.csv")


if __name__ == "__main__":
    main()
