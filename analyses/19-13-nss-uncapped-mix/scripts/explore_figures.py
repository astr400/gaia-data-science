#!/usr/bin/env python3
"""Capped equal-target NSS panels versus n_total abundance weights."""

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
from gaia_common.plotting import configure_plots

RUWE_CUT = 1.4


def main() -> None:
    paths = analysis_paths("19-13-nss-uncapped-mix")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    parent = analysis_paths("16-01-nss-solution-census")
    frame = add_absolute_g_mag(pd.read_parquet(parent.cache_dir / "nss_all_types.parquet"))
    manifest = json.loads(parent.manifest_path.read_text())
    queries = manifest if isinstance(manifest, list) else manifest.get("queries", [])

    n_total = {}
    n_rows = {}
    for q in queries:
        st = q.get("solution_type")
        if not st:
            continue
        n_total[st] = float(q.get("n_total") or 0)
        n_rows[st] = int(q.get("n_rows") or 0)

    types = [t for t in n_total if n_total[t] > 0]
    types = sorted(types, key=lambda t: -n_total[t])

    t0 = time.perf_counter()
    capped_counts = frame["solution_type"].value_counts()
    capped_frac = {t: float(capped_counts.get(t, 0) / max(len(frame), 1)) for t in types}
    total_sum = sum(n_total[t] for t in types)
    abund_frac = {t: float(n_total[t] / total_sum) for t in types}

    # Inverse sample-fraction weights: each cached row represents 1/sample_fraction catalogue rows.
    weight = np.zeros(len(frame), dtype=float)
    for t in types:
        m = frame["solution_type"].to_numpy() == t
        frac = n_rows.get(t, 0) / max(n_total[t], 1)
        # weight proportional to n_total/n_rows so weighted mix recovers abund_frac
        w = n_total[t] / max(n_rows.get(t, 1), 1)
        weight[m] = w

    ruwe = pd.to_numeric(frame["ruwe"], errors="coerce")
    high = (ruwe > RUWE_CUT).fillna(False).to_numpy()
    # Complete-case RUWE high fraction capped vs weighted (among rows with RUWE).
    has_ruwe = ruwe.notna().to_numpy()
    frac_hi_capped = {}
    frac_hi_weighted = {}
    for t in types:
        m = (frame["solution_type"].to_numpy() == t) & has_ruwe
        if not m.any():
            frac_hi_capped[t] = float("nan")
            frac_hi_weighted[t] = float("nan")
            continue
        frac_hi_capped[t] = float(high[m].mean())
        frac_hi_weighted[t] = float(np.average(high[m], weights=weight[m]))

    # Period medians capped vs weighted.
    period = pd.to_numeric(frame["period"], errors="coerce").to_numpy(dtype=float)
    med_period_capped = {}
    med_period_weighted = {}
    for t in types:
        m = (frame["solution_type"].to_numpy() == t) & np.isfinite(period) & (period > 0)
        if not m.any():
            med_period_capped[t] = float("nan")
            med_period_weighted[t] = float("nan")
            continue
        med_period_capped[t] = float(np.median(period[m]))
        # weighted median
        order = np.argsort(period[m])
        pw, ww = period[m][order], weight[m][order]
        cdf = np.cumsum(ww) / ww.sum()
        med_period_weighted[t] = float(pw[np.searchsorted(cdf, 0.5)])

    elapsed = time.perf_counter() - t0

    # TV distance between capped and abundance mixes.
    tv = 0.5 * sum(abs(capped_frac[t] - abund_frac[t]) for t in types)
    verdict = "support" if tv > 0.15 else "cut"

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.5), constrained_layout=True)
    xpos = np.arange(len(types))
    axes[0].bar(xpos - 0.2, [capped_frac[t] for t in types], 0.4, label="capped sample mix")
    axes[0].bar(xpos + 0.2, [abund_frac[t] for t in types], 0.4, label=r"estimated $n_{\mathrm{total}}$ mix")
    axes[0].set_xticks(xpos)
    axes[0].set_xticklabels(types, rotation=30, ha="right", fontsize=7)
    axes[0].set_ylabel("Fraction")
    axes[0].set_title(rf"Family mix (TV={tv:.2f})")
    axes[0].legend(fontsize=7, frameon=False)

    axes[1].bar(xpos, [np.log10(n_total[t]) for t in types], color="C2")
    axes[1].set_xticks(xpos)
    axes[1].set_xticklabels(types, rotation=30, ha="right", fontsize=7)
    axes[1].set_ylabel(r"$\log_{10} n_{\mathrm{total}}$ (est.)")
    axes[1].set_title("Catalogue-scale family sizes")

    # Stacked: show Orbital dominance
    axes[2].pie(
        [abund_frac[t] for t in types],
        labels=[t[:6] for t in types],
        autopct=lambda p: f"{p:.0f}%" if p > 5 else "",
        textprops={"fontsize": 7},
    )
    axes[2].set_title("Abundance-weighted mix")
    fig.savefig(paths.img_dir / "nss_capped_vs_abundance.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), constrained_layout=True)
    axes[0].bar(xpos - 0.2, [frac_hi_capped[t] if np.isfinite(frac_hi_capped[t]) else 0 for t in types], 0.4, label="capped")
    axes[0].bar(xpos + 0.2, [frac_hi_weighted[t] if np.isfinite(frac_hi_weighted[t]) else 0 for t in types], 0.4, label="row-weighted")
    axes[0].set_xticks(xpos)
    axes[0].set_xticklabels(types, rotation=30, ha="right", fontsize=7)
    axes[0].set_ylabel(rf"RUWE$>{RUWE_CUT}$ (among non-null)")
    axes[0].set_title("RUWE high fraction")
    axes[0].legend(fontsize=7, frameon=False)

    axes[1].bar(xpos - 0.2, [med_period_capped[t] for t in types], 0.4, label="capped median")
    axes[1].bar(xpos + 0.2, [med_period_weighted[t] for t in types], 0.4, label="weighted median")
    axes[1].set_xticks(xpos)
    axes[1].set_xticklabels(types, rotation=30, ha="right", fontsize=7)
    axes[1].set_ylabel("Period (days)")
    axes[1].set_yscale("log")
    axes[1].set_title("Period medians")
    axes[1].legend(fontsize=7, frameon=False)
    fig.savefig(paths.img_dir / "nss_weighted_ruwe_period.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    summary = {
        "avenue": "NSS without fixed-N caps",
        "device": "cpu",
        "elapsed_s": round(elapsed, 3),
        "n_cached": int(len(frame)),
        "n_total_by_type": {t: int(n_total[t]) for t in types},
        "n_rows_by_type": {t: int(n_rows.get(t, 0)) for t in types},
        "capped_frac": capped_frac,
        "abundance_frac": abund_frac,
        "tv_capped_vs_abundance": float(tv),
        "ruwe_high_frac_capped": frac_hi_capped,
        "ruwe_high_frac_weighted": frac_hi_weighted,
        "period_median_capped": med_period_capped,
        "period_median_weighted": med_period_weighted,
        "note": "n_total from HEALPix cluster estimates in the 16-01 manifest; not a full NSS download.",
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
