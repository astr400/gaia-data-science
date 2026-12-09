#!/usr/bin/env python3
"""Raw vs design-weighted M_G densities (p=0.01) with a volume completeness proxy."""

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
from gaia_common.sample import ONE_PERCENT_N_PIXELS, N_PIXELS, load_sample

P_INCLUDE = ONE_PERCENT_N_PIXELS / N_PIXELS  # 0.01


def main() -> None:
    paths = analysis_paths("21-05-design-weighted-densities")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    t0 = time.perf_counter()

    parent = add_absolute_g_mag(
        load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    )
    vol = add_absolute_g_mag(
        load_sample(analysis_paths("03-volume-limited-cmd").sample_parquet_path)
    )
    parent = parent.dropna(subset=["absolute_g_mag", "phot_g_mean_mag", "bp_rp", "parallax"]).copy()
    vol = vol.dropna(subset=["absolute_g_mag", "phot_g_mean_mag", "bp_rp", "parallax"]).copy()

    # Design weight for HEALPix inclusion.
    w_design = np.full(len(parent), 1.0 / P_INCLUDE)

    # Empirical completeness proxy: in overlapping nearby bins, ratio of
    # volume density to field density (clipped), transferred onto parent rows.
    # Use coarse G × colour bins for stars with ϖ>10 (volume-complete regime).
    near_parent = parent.loc[parent["parallax"] > 10].copy()
    g_edges = np.arange(5, 18.1, 1.0)
    c_edges = np.array([-0.5, 0.5, 1.0, 1.5, 2.0, 2.5, 3.5])
    near_parent["gbin"] = pd.cut(near_parent["phot_g_mean_mag"], g_edges)
    near_parent["cbin"] = pd.cut(near_parent["bp_rp"], c_edges)
    vol = vol.copy()
    vol["gbin"] = pd.cut(vol["phot_g_mean_mag"], g_edges)
    vol["cbin"] = pd.cut(vol["bp_rp"], c_edges)
    n_f = near_parent.groupby(["gbin", "cbin"], observed=True).size()
    n_v = vol.groupby(["gbin", "cbin"], observed=True).size()
    # Completeness proxy: vol/field in shared nearby sky is not sky-matched;
    # use ratio clipped as a didactic selection weight relative to bright bins.
    ratio = (n_v / n_f.replace(0, np.nan)).dropna()
    # Normalize so median weight ~1 among finite bins.
    ratio = ratio / ratio.median()
    ratio = ratio.clip(0.2, 5.0)

    parent["gbin"] = pd.cut(parent["phot_g_mean_mag"], g_edges)
    parent["cbin"] = pd.cut(parent["bp_rp"], c_edges)
    comp = parent.set_index(["gbin", "cbin"]).index.map(lambda ix: float(ratio[ix]) if ix in ratio.index else 1.0)
    w_comp = np.asarray(comp, dtype=float)
    w_full = w_design * (1.0 / np.clip(w_comp, 0.2, 5.0))

    bins = np.linspace(-2, 14, 40)
    centers = 0.5 * (bins[:-1] + bins[1:])
    raw, _ = np.histogram(parent["absolute_g_mag"], bins=bins)
    w_hist, _ = np.histogram(parent["absolute_g_mag"], bins=bins, weights=w_full)
    # Shape diverge: total-variation distance between normalized histograms.
    p = raw / max(raw.sum(), 1)
    q = w_hist / max(w_hist.sum(), 1)
    tv = 0.5 * float(np.abs(p - q).sum())
    # Peak location shift
    peak_raw = float(centers[int(np.argmax(raw))])
    peak_w = float(centers[int(np.argmax(w_hist))])
    verdict = "support" if tv >= 0.05 or abs(peak_raw - peak_w) >= 0.4 else "cut"

    fig, ax = plt.subplots(figsize=(7.4, 4.8))
    ax.plot(centers, p, "o-", label="raw (normalized)", color="0.35")
    ax.plot(centers, q, "s--", label=r"design×comp weighted", color="C2")
    ax.set_xlabel(r"$M_G$")
    ax.set_ylabel("normalized counts")
    ax.set_title(rf"LF shapes (TV={tv:.3f}, $p={P_INCLUDE:.4f}$)")
    ax.legend(fontsize=8)
    ax.invert_xaxis()  # optional; keep bright left? Actually MG bright is left if inverted - skip
    fig.tight_layout()
    fig.savefig(paths.img_dir / "lf_raw_vs_weighted.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.0, 4.6))
    ax.bar(centers - 0.1, raw, width=0.2, label="raw counts", color="0.5", alpha=0.8)
    # Rescale weighted to raw total for visual compare of shape only
    w_scaled = w_hist * (raw.sum() / max(w_hist.sum(), 1))
    ax.bar(centers + 0.1, w_scaled, width=0.2, label="weighted (rescaled Σ)", color="C2", alpha=0.75)
    ax.set_xlabel(r"$M_G$")
    ax.set_ylabel("counts")
    ax.set_title("Absolute-magnitude histograms")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "lf_counts_overlay.png", dpi=160)
    plt.close(fig)

    summary = {
        "avenue": "Design-weighted densities",
        "device": "cpu",
        "elapsed_s": {"total": round(time.perf_counter() - t0, 3)},
        "n": int(len(parent)),
        "n_volume": int(len(vol)),
        "p_include": P_INCLUDE,
        "n_pixels": ONE_PERCENT_N_PIXELS,
        "tv_distance": tv,
        "peak_mg_raw": peak_raw,
        "peak_mg_weighted": peak_w,
        "note": "Not a true Galactic LF; HEALPix design weight + didactic completeness proxy.",
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"verdict": verdict, "tv": tv, "peaks": [peak_raw, peak_w]}, indent=2))


if __name__ == "__main__":
    main()
