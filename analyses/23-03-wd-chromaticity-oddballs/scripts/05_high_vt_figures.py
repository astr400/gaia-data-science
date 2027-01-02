#!/usr/bin/env python3
"""Figures for reports/high-velocity-wd.md (cached data only, no archive queries).

Reads every cached Parquet table for the white dwarf locus and quality cuts, and
``high_vt_wd_literature.csv`` in the 23-03 cache for the published-list matches
(that CSV was made ad hoc; see the report).
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from gaia_common.paths import analysis_paths, cache_root

NEED = ["source_id", "parallax", "parallax_over_error", "pmra", "pmdec", "phot_g_mean_mag", "bp_rp"]
OPTIONAL = ["ruwe", "ipd_frac_multi_peak"]
VT_MIN = 200.0
LISTED, UNLISTED, OTHER = "#2a78d6", "#eb6834", "#b5b4ae"


def load_white_dwarfs() -> pd.DataFrame:
    frames = []
    for path in sorted(cache_root().rglob("*.parquet")):
        names = set(pq.read_schema(path).names)
        if not set(NEED) <= names:
            continue
        df = pd.read_parquet(path, columns=NEED + [c for c in OPTIONAL if c in names])
        df = df[df["source_id"].notna()].astype({"source_id": "int64"})
        for col in df.columns.drop("source_id"):
            df[col] = pd.to_numeric(df[col], errors="coerce").astype(float)
        df = df[(df["parallax"] > 0) & (df["bp_rp"] < 2.5)]
        mg = df["phot_g_mean_mag"] + 5 * np.log10(df["parallax"]) - 10
        keep = (mg > 9.63 + 3.25 * df["bp_rp"]) & (mg < 18)
        frames.append(df[keep].assign(mg=mg[keep]))
    wd = pd.concat(frames).groupby("source_id").first()
    wd = wd[(wd["parallax_over_error"] >= 10) & (wd["ruwe"] < 1.4)
            & (wd["ipd_frac_multi_peak"].fillna(0) <= 2) & wd["pmra"].notna()].copy()
    wd["vt"] = 4.74047 * np.hypot(wd["pmra"], wd["pmdec"]) / wd["parallax"]
    return wd


def main() -> None:
    paths = analysis_paths("23-03-wd-chromaticity-oddballs")
    wd = load_white_dwarfs()
    lit = pd.read_csv(paths.cache_dir / "high_vt_wd_literature.csv").set_index("source_id")
    fast = wd[wd["vt"] > VT_MIN]
    if set(fast.index) != set(lit.index):
        raise SystemExit("candidates differ from the literature table; rematch first")
    listed = fast.index.isin(lit.index[lit["any_halo"]])
    groups = [(fast[listed], LISTED, "o", "on a published list"),
              (fast[~listed], UNLISTED, "^", "on none of the lists")]
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

    def save(fig, name):
        fig.savefig(paths.img_dir / name, dpi=160, bbox_inches="tight")
        plt.close(fig)

    def candidates(ax, x, y):
        for df, color, marker, label in groups:
            ax.scatter(df[x], df[y], s=42, c=color, marker=marker, edgecolors="white",
                       linewidths=0.8, label=f"{label} ({len(df)})", zorder=3)

    fig, ax = plt.subplots(figsize=(6.4, 5.4))
    ax.scatter(wd["bp_rp"], wd["mg"], s=2, c=OTHER, alpha=0.35, linewidths=0, rasterized=True,
               label=f"all quality-cut white dwarfs ({len(wd):,})")
    candidates(ax, "bp_rp", "mg")
    ax.set(xlim=(-0.6, 2.5), ylim=(18, 8), xlabel=r"$G_{\rm BP}-G_{\rm RP}$ (mag)", ylabel=r"$M_G$ (mag)")
    ax.set_title(r"Candidates with $v_{\rm tan}>200$ km/s on the color-magnitude diagram")
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    save(fig, "high_vt_wd_cmd.png")

    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    ax.hist(wd["vt"], bins=np.arange(0, 525, 20), color="#8a8984", edgecolor="white", linewidth=1)
    ax.axvline(VT_MIN, color="#333333", linewidth=1, linestyle="--")
    ax.text(VT_MIN + 6, 2000, f"{len(fast)} above 200 km/s")
    ax.set(yscale="log", xlabel=r"$v_{\rm tan}$ (km/s)", ylabel="white dwarfs per 20 km/s")
    ax.set_title(f"Tangential velocities of {len(wd):,} white dwarfs")
    save(fig, "high_vt_wd_hist.png")

    fast = fast.assign(d=1000 / fast["parallax"])
    groups = [(fast[listed], *groups[0][1:]), (fast[~listed], *groups[1][1:])]
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    candidates(ax, "d", "vt")
    ax.set(xscale="log", xlabel=r"distance $1/\varpi$ (pc)", ylabel=r"$v_{\rm tan}$ (km/s)")
    ax.set_xticks([30, 50, 100, 200, 500], ["30", "50", "100", "200", "500"])
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_title("Candidate speed against distance")
    ax.legend(frameon=False, fontsize=8)
    save(fig, "high_vt_wd_distance.png")
    print(f"{len(wd):,} white dwarfs, {len(fast)} fast ({listed.sum()} listed)")


if __name__ == "__main__":
    main()
