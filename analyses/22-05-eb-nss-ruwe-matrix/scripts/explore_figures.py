#!/usr/bin/env python3
"""Week 3 binary taxonomy: EB vs NSS vs RUWE overlap census."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

RUWE_CUT = 1.4
CANDIDATE_TYPES = ("Orbital", "AstroSpectroSB1", "SB1")


def main() -> None:
    paths = analysis_paths("22-05-eb-nss-ruwe-matrix")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    t0 = time.perf_counter()

    vari = add_absolute_g_mag(
        load_sample(analysis_paths("15-01-variability-census").sample_parquet_path)
    )
    eb = vari.loc[vari["var_family"] == "EclipsingBinary"].copy()
    parent = load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    nss = pd.read_parquet(
        analysis_paths("16-01-nss-solution-census").cache_dir / "nss_all_types.parquet"
    )

    # Attach RUWE from variability frame or parent.
    if "ruwe" not in eb.columns:
        eb = eb.merge(parent[["source_id", "ruwe"]], on="source_id", how="left")
    eb_ruwe = pd.to_numeric(eb["ruwe"], errors="coerce")
    n_eb = int(len(eb))
    n_eb_ruwe_hi = int((eb_ruwe > RUWE_CUT).sum())
    frac_eb_ruwe = float((eb_ruwe > RUWE_CUT).mean()) if n_eb else float("nan")

    nss_ids = set(nss["source_id"].astype(np.int64))
    eb_ids = set(eb["source_id"].astype(np.int64))
    n_eb_nss = int(len(eb_ids & nss_ids))
    frac_eb_nss = n_eb_nss / n_eb if n_eb else float("nan")

    # NSS candidates with RUWE (non-EB).
    pool = nss.loc[nss["solution_type"].isin(CANDIDATE_TYPES)].copy()
    pool_ids = set(pool["source_id"].astype(np.int64))
    n_nss_cand = int(len(pool))
    n_nss_and_eb = int(len(pool_ids & eb_ids))
    nss_ruwe = pd.to_numeric(pool["ruwe"], errors="coerce")
    finite = np.isfinite(nss_ruwe)
    frac_nss_ruwe = float((nss_ruwe[finite] > RUWE_CUT).mean()) if finite.any() else float("nan")
    n_nss_not_eb = int(len(pool_ids - eb_ids))

    # Parent RUWE rate for context.
    parent_ruwe = pd.to_numeric(parent["ruwe"], errors="coerce")
    frac_parent_ruwe = float((parent_ruwe > RUWE_CUT).mean())

    rates_ok = (
        n_eb >= 50
        and np.isfinite(frac_eb_ruwe)
        and np.isfinite(frac_eb_nss)
        and abs(frac_eb_ruwe - frac_eb_nss) >= 0.05
    )
    verdict = "support" if rates_ok else "cut"

    # Overlap matrix heatmap-style bars
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    labels = [
        "EB",
        rf"EB∩RUWE$>{RUWE_CUT}$",
        "EB∩NSS",
        "NSS cand",
        "NSS cand∩EB",
        rf"parent RUWE$>{RUWE_CUT}$",
    ]
    vals = [n_eb, n_eb_ruwe_hi, n_eb_nss, n_nss_cand, n_nss_and_eb, int((parent_ruwe > RUWE_CUT).sum())]
    ax.bar(range(len(vals)), vals, color="C0", alpha=0.85)
    ax.set_xticks(range(len(vals)))
    ax.set_xticklabels(labels, rotation=25, ha="right", fontsize=8)
    ax.set_ylabel("Count")
    ax.set_title("Eclipsing / NSS / RUWE overlap census")
    for i, v in enumerate(vals):
        ax.text(i, v, f"{v:,}", ha="center", va="bottom", fontsize=7)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "overlap_counts.png", dpi=160)
    plt.close(fig)

    # Rate comparison
    fig, ax = plt.subplots(figsize=(6.8, 4.4))
    rate_labels = [rf"EB: RUWE$>{RUWE_CUT}$", "EB: has NSS", rf"NSS cand: RUWE$>{RUWE_CUT}$", rf"parent RUWE$>{RUWE_CUT}$"]
    rate_vals = [frac_eb_ruwe, frac_eb_nss, frac_nss_ruwe, frac_parent_ruwe]
    ax.bar(range(4), rate_vals, color=["C0", "C1", "C3", "0.6"], alpha=0.85)
    ax.set_xticks(range(4))
    ax.set_xticklabels(rate_labels, rotation=20, ha="right", fontsize=8)
    ax.set_ylabel("Fraction")
    ax.set_title("Channel rates (Week 3 taxonomy)")
    for i, v in enumerate(rate_vals):
        if np.isfinite(v):
            ax.text(i, v, f"{v:.3f}", ha="center", va="bottom", fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "channel_rates.png", dpi=160)
    plt.close(fig)

    # CMD: EB vs EB∩NSS
    poc = add_absolute_g_mag(parent)
    fig, ax = plot_cmd(
        poc["bp_rp"],
        poc["absolute_g_mag"],
        gridsize=80,
        mincnt=2,
        xlim=(-0.5, 3.5),
        ylim=(-4.5, 14),
        title="Eclipsing binaries ± NSS overlap",
    )
    ax.scatter(
        eb["bp_rp"],
        eb["absolute_g_mag"],
        s=10,
        c="C0",
        alpha=0.45,
        label=f"EB (N={n_eb:,})",
        zorder=3,
    )
    eb_nss = eb.loc[eb["source_id"].isin(nss_ids)]
    if len(eb_nss):
        ax.scatter(
            eb_nss["bp_rp"],
            eb_nss["absolute_g_mag"],
            s=18,
            c="C3",
            alpha=0.7,
            label=f"EB∩NSS (N={len(eb_nss):,})",
            zorder=4,
        )
    ax.legend(loc="lower left", fontsize=7)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_eb_nss.png", dpi=160)
    plt.close(fig)

    summary = {
        "analysis_id": "22-05-eb-nss-ruwe-matrix",
        "verdict": verdict,
        "n_eb": n_eb,
        "n_eb_ruwe_gt_1p4": n_eb_ruwe_hi,
        "frac_eb_ruwe_gt_1p4": frac_eb_ruwe,
        "n_eb_nss": n_eb_nss,
        "frac_eb_nss": frac_eb_nss,
        "n_nss_candidates": n_nss_cand,
        "n_nss_cand_and_eb": n_nss_and_eb,
        "n_nss_cand_not_eb": n_nss_not_eb,
        "frac_nss_cand_ruwe_gt_1p4": frac_nss_ruwe,
        "frac_parent_ruwe_gt_1p4": frac_parent_ruwe,
        "rate_gap_eb_ruwe_minus_eb_nss": float(frac_eb_ruwe - frac_eb_nss)
        if np.isfinite(frac_eb_ruwe) and np.isfinite(frac_eb_nss)
        else None,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "figures": [
            "overlap_counts.png",
            "channel_rates.png",
            "cmd_eb_nss.png",
        ],
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
