#!/usr/bin/env python3
"""Unseen compact companion candidates from NSS∩parent (no BH labels)."""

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

CANDIDATE_TYPES = ("Orbital", "AstroSpectroSB1", "SB1")
SIG_MIN = 5.0
RUWE_CUT = 1.4


def is_wd_primary(frame: pd.DataFrame) -> pd.Series:
    return (
        (frame["bp_rp"] > -0.5)
        & (frame["bp_rp"] < 1.0)
        & (frame["absolute_g_mag"] > 10.0)
        & (frame["absolute_g_mag"] < 15.0)
    )


def main() -> None:
    paths = analysis_paths("20-05-unseen-compact-companions")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    t0 = time.perf_counter()

    parent = add_absolute_g_mag(
        load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    )
    nss_path = analysis_paths("16-01-nss-solution-census").cache_dir / "nss_all_types.parquet"
    nss = add_absolute_g_mag(pd.read_parquet(nss_path))

    # Baseline: RUWE present fraction by type (Part 5.3 / MNAR).
    baseline = {}
    for stype, sub in nss.groupby("solution_type"):
        ruwe = pd.to_numeric(sub["ruwe"], errors="coerce")
        baseline[str(stype)] = {
            "n": int(len(sub)),
            "frac_ruwe_finite": float(np.isfinite(ruwe).mean()),
            "frac_ruwe_gt_1p4": float((ruwe > RUWE_CUT).mean()),
        }

    pool = nss.loc[nss["solution_type"].isin(CANDIDATE_TYPES)].copy()
    period = pd.to_numeric(pool["period"], errors="coerce")
    sig = pd.to_numeric(pool["significance"], errors="coerce")
    pool = pool.assign(period=period, significance=sig)
    pool = pool.loc[np.isfinite(pool["period"]) & np.isfinite(pool["significance"])]
    pool = pool.loc[pool["significance"] >= SIG_MIN]
    pool = pool.loc[~is_wd_primary(pool)].copy()

    ruwe = pd.to_numeric(pool["ruwe"], errors="coerce")
    pool = pool.assign(ruwe=ruwe)
    # Soft priority: significance × log10(period) — not a mass function.
    pool = pool.assign(
        priority=pool["significance"] * np.log10(np.clip(pool["period"], 1e-2, None))
    )

    # Candidate class: Orbital with finite RUWE>1.4, or AstroSpectroSB1/SB1
    # (astrometric/spectroscopic single-lined) regardless of RUWE MNAR.
    orbital_hi = (pool["solution_type"] == "Orbital") & (pool["ruwe"] > RUWE_CUT)
    sb_like = pool["solution_type"].isin(("AstroSpectroSB1", "SB1"))
    candidates = pool.loc[orbital_hi | sb_like].copy()

    # Structure checks vs raw Orbital census.
    n_orb = int((nss["solution_type"] == "Orbital").sum())
    cand_frac_of_orbital_hi = float(orbital_hi.sum() / max(n_orb, 1))
    med_period_cand = float(np.nanmedian(candidates["period"])) if len(candidates) else float("nan")
    med_period_all = float(np.nanmedian(pool["period"])) if len(pool) else float("nan")
    # AstroSpectroSB1 MNAR: finite RUWE fraction should be very low.
    asb = nss.loc[nss["solution_type"] == "AstroSpectroSB1"]
    asb_ruwe_frac = float(np.isfinite(pd.to_numeric(asb["ruwe"], errors="coerce")).mean()) if len(asb) else float("nan")

    structured = (
        len(candidates) >= 200
        and np.isfinite(med_period_cand)
        and asb_ruwe_frac < 0.05  # MNAR honesty preserved
        and candidates["solution_type"].nunique() >= 2
    )
    # Cut if we only rediscover Orbital dominance without SB/ASB structure.
    only_orbital = len(candidates) > 0 and (candidates["solution_type"] == "Orbital").mean() > 0.95
    verdict = "support" if structured and not only_orbital else "cut"

    fig, ax = plot_cmd(
        parent["bp_rp"],
        parent["absolute_g_mag"],
        gridsize=80,
        mincnt=2,
        xlim=(-0.5, 3.5),
        ylim=(-4, 14),
        title="Field CMD + unseen-companion candidates",
    )
    colors = {"Orbital": "C0", "SB1": "C1", "AstroSpectroSB1": "C2"}
    for stype, color in colors.items():
        sub = candidates.loc[candidates["solution_type"] == stype]
        if sub.empty:
            continue
        ax.scatter(
            sub["bp_rp"],
            sub["absolute_g_mag"],
            s=10,
            c=color,
            alpha=0.5,
            label=f"{stype} (N={len(sub):,})",
            zorder=3,
        )
    ax.legend(loc="lower left", fontsize=7)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_companion_candidates.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.4, 5.0))
    for stype, color in colors.items():
        sub = candidates.loc[candidates["solution_type"] == stype]
        if sub.empty:
            continue
        p = sub["period"].to_numpy(dtype=float)
        r = sub["ruwe"].to_numpy(dtype=float)
        ax.scatter(
            np.log10(p),
            r,
            s=12,
            c=color,
            alpha=0.45,
            label=stype,
        )
    ax.axhline(RUWE_CUT, color="k", ls="--", lw=1)
    ax.set_xlabel(r"$\log_{10}(P/\mathrm{day})$")
    ax.set_ylabel("RUWE")
    ax.set_title("Period–RUWE (null RUWE = MNAR, not plotted)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "period_ruwe_candidates.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    counts = candidates["solution_type"].value_counts().reindex(list(colors), fill_value=0)
    ax.bar(range(len(counts)), counts.values, color=[colors[k] for k in counts.index], alpha=0.85)
    ax.set_xticks(range(len(counts)))
    ax.set_xticklabels(list(counts.index), rotation=20, ha="right", fontsize=8)
    ax.set_ylabel("candidates")
    ax.set_title(rf"Candidate class (sig≥{SIG_MIN:g}, non-WD primary)")
    for i, v in enumerate(counts.values):
        ax.text(i, v + max(counts.values.max(), 1) * 0.02, f"{int(v):,}", ha="center", fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "candidate_type_counts.png", dpi=160)
    plt.close(fig)

    elapsed = time.perf_counter() - t0
    summary = {
        "avenue": "W16 / Parts 2.2–5.3 unseen compact companions",
        "device": "cpu",
        "elapsed_s": {"total": round(elapsed, 3)},
        "n": int(len(nss)),
        "n_pool": int(len(pool)),
        "n_candidates": int(len(candidates)),
        "candidate_counts": {k: int(v) for k, v in counts.items()},
        "baseline_ruwe_by_type": baseline,
        "astro_spectro_sb1_finite_ruwe_frac": asb_ruwe_frac,
        "median_period_candidates_day": med_period_cand,
        "median_period_pool_day": med_period_all,
        "orbital_hi_ruwe_frac_of_all_orbital": cand_frac_of_orbital_hi,
        "mass_function_note": (
            "Teaching join lacks K / a0; priority=significance*log10(P) is a soft rank only. "
            "No BH/NS labels."
        ),
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(
        json.dumps(
            {
                "verdict": verdict,
                "n_candidates": int(len(candidates)),
                "counts": {k: int(v) for k, v in counts.items()},
                "asb_ruwe_frac": asb_ruwe_frac,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
