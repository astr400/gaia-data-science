#!/usr/bin/env python3
"""Split the 100 pc white dwarf sequence into A and B branches from photometry alone.

Reads ``23-03`` ``features.parquet`` (photometry columns only), fits one and two Gaussians,
each plus a flat background, in M_G in each color bin, and writes ``branches.parquet`` to this analysis cache, plus
``img/branches_cmd.png`` and ``img/summary.json``. Reading R0b in ``plan.md``
(the original R0, without the background term, was cut; see the plan).
"""

from __future__ import annotations

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from mixture import fit_mixture

from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots

ANALYSIS_ID = "23-04-wd-cooling-branches"
SOURCE_ID = "23-03-wd-chromaticity-oddballs"

EDGES = np.linspace(0.1, 0.7, 7)
MIN_POE = 20.0
RUWE_MAX = 1.4
MG_RANGE = (9.0, 16.0)
WINDOW = 1.0  # mag either side of the bin's trend line; drops binaries and junk
POSTERIOR = 0.9
MIN_DBIC, MIN_SEP, MIN_BINS = 10.0, 0.2, 4  # R0
COLUMNS = ["source_id", "bp_rp", "absolute_g_mag", "parallax_over_error", "ruwe",
           "in_volume", "hygiene_pass", "snr_tier"]


def fit_bin(color: np.ndarray, mg: np.ndarray) -> tuple[np.ndarray, dict]:
    """Label each star of one color bin (reading R0b): ``A``, ``B``, ``ambiguous``, ``outside``."""
    slope, zero = np.polyfit(color, mg, 1)
    resid = mg - (slope * color + zero)
    resid -= np.median(resid)
    keep = np.abs(resid) < WINDOW
    x = resid[keep]
    one = fit_mixture(x, 1, WINDOW)
    two = fit_mixture(x, 2, WINDOW)
    prob = two["resp"]  # columns: A (smaller M_G, brighter), B, background
    sep = float(two["mu"][1] - two["mu"][0])
    dbic = float(one["bic"] - two["bic"])
    passes = bool(dbic > MIN_DBIC and sep >= MIN_SEP)
    labels = np.full(len(mg), "outside", dtype=object)
    labels[keep] = (np.select([prob[:, 0] >= POSTERIOR, prob[:, 1] >= POSTERIOR], ["A", "B"], "ambiguous")
                    if passes else "bin_failed")
    stats = {"n": int(keep.sum()), "delta_bic": dbic, "separation_mag": sep, "sigma_mag": two["sigma"].tolist(),
             "weights_a_b_background": two["weight"].tolist(), "passes": passes}
    return labels, stats


def main() -> None:
    paths = analysis_paths(ANALYSIS_ID, ensure_cache=True)
    source = analysis_paths(SOURCE_ID).cache_dir / "features.parquet"
    df = pd.read_parquet(source, columns=COLUMNS)
    df = df[df["in_volume"] & (df["parallax_over_error"] >= MIN_POE) & (df["ruwe"] < RUWE_MAX)
            & df["absolute_g_mag"].between(*MG_RANGE) & df["bp_rp"].notna()].reset_index(drop=True)

    df["branch"], df["color_bin"] = "outside", -1
    bins = []
    for i, (lo, hi) in enumerate(zip(EDGES[:-1], EDGES[1:])):
        sel = (df["bp_rp"] >= lo) & (df["bp_rp"] < hi)
        labels, stats = fit_bin(df.loc[sel, "bp_rp"].to_numpy(), df.loc[sel, "absolute_g_mag"].to_numpy())
        df.loc[sel, "branch"], df.loc[sel, "color_bin"] = labels, i
        bins.append({"bp_rp": [round(float(lo), 2), round(float(hi), 2)], **stats})
    df.to_parquet(paths.cache_dir / "branches.parquet", index=False)

    n_pass = sum(b["passes"] for b in bins)
    summary = {"rule": "R0b", "n_sample": int(len(df)), "counts": df.loc[df["color_bin"] >= 0, "branch"].value_counts().to_dict(),
               "bins": bins, "r0b_bins_passing": n_pass, "r0b": "support" if n_pass >= MIN_BINS else "cut"}
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    configure_plots()
    fig, ax = plt.subplots(figsize=(7, 6))
    for name, color in [("outside", "0.8"), ("ambiguous", "0.55"), ("bin_failed", "0.35"), ("A", "C0"), ("B", "C1")]:
        sub = df[df["branch"] == name]
        ax.scatter(sub["bp_rp"], sub["absolute_g_mag"], s=1, color=color, label=f"{name} (N={len(sub):,})", rasterized=True)
    ax.set_xlim(-0.2, 1.0)
    ax.set_ylim(15.5, 10.5)
    ax.set_xlabel("BP − RP (mag)")
    ax.set_ylabel("$M_G$ (mag)")
    ax.set_title("White dwarfs within 100 pc: cooling branches")
    ax.legend(markerscale=5, loc="upper right")
    fig.tight_layout()
    fig.savefig(paths.img_dir / "branches_cmd.png", dpi=150)
    plt.close(fig)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
