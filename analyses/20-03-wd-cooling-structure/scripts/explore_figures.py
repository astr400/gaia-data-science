#!/usr/bin/env python3
"""Complete 100 pc WD cooling track: density structure beyond pedagogy N."""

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

PEDAGOGY_N = 801
WIDTH_MIN_SUPPORT = 0.15  # mag; measurable track width in colour bins


def wd_mask(frame: pd.DataFrame) -> pd.Series:
    return (
        (frame["bp_rp"] > -0.5)
        & (frame["bp_rp"] < 1.0)
        & (frame["absolute_g_mag"] > 10.0)
        & (frame["absolute_g_mag"] < 15.0)
        & (frame["absolute_g_mag"] > 9.0 + 4.5 * frame["bp_rp"])
    )


def main() -> None:
    paths = analysis_paths("20-03-wd-cooling-structure")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    t0 = time.perf_counter()

    vol = add_absolute_g_mag(
        load_sample(analysis_paths("03-volume-limited-cmd").sample_parquet_path)
    )
    wd = vol.loc[wd_mask(vol)].copy()
    n_wd = len(wd)

    # Rolling colour-bin median and IQR width along the cooling track.
    bins = np.linspace(-0.3, 1.0, 14)
    wd = wd.assign(cbin=pd.cut(wd["bp_rp"], bins))
    stats = wd.groupby("cbin", observed=True)["absolute_g_mag"].agg(
        n="count", med="median", q25=lambda s: s.quantile(0.25), q75=lambda s: s.quantile(0.75)
    )
    stats["width"] = stats["q75"] - stats["q25"]
    centers = np.array([(iv.left + iv.right) / 2 for iv in stats.index])
    mean_width = float(stats.loc[stats["n"] >= 30, "width"].mean()) if (stats["n"] >= 30).any() else float("nan")
    # Pile-up: local max in colour histogram relative to neighbours.
    hist_n = stats["n"].to_numpy(dtype=float)
    pile_up = False
    if len(hist_n) >= 3:
        for i in range(1, len(hist_n) - 1):
            if hist_n[i] >= 1.3 * hist_n[i - 1] and hist_n[i] >= 1.3 * hist_n[i + 1] and hist_n[i] >= 80:
                pile_up = True
                break

    # Optional XP join if cached.
    xp_note = "no xp cache"
    teff_spread = None
    xp_path = analysis_paths("11-01-ap-xp-teaser").sample_parquet_path
    if xp_path.is_file():
        xp = pd.read_parquet(xp_path)
        if "source_id" in xp.columns and "teff_gspphot" in xp.columns:
            merged = wd.merge(xp[["source_id", "teff_gspphot"]], on="source_id", how="inner")
            if len(merged) >= 50:
                teff_spread = float(np.nanpercentile(merged["teff_gspphot"], 75) - np.nanpercentile(merged["teff_gspphot"], 25))
                xp_note = f"xp join N={len(merged)}"
            else:
                xp_note = f"xp join too small N={len(merged)}"
        else:
            xp_note = "xp cache missing teff_gspphot"
    else:
        xp_note = "xp parquet absent"

    structure = np.isfinite(mean_width) and mean_width >= WIDTH_MIN_SUPPORT and n_wd > PEDAGOGY_N * 5
    verdict = "support" if structure or pile_up else "cut"

    fig, ax = plot_cmd(
        vol["bp_rp"],
        vol["absolute_g_mag"],
        gridsize=70,
        mincnt=2,
        xlim=(-0.6, 3.5),
        ylim=(-1, 16),
        title=rf"100 pc CMD + WD box ($N_{{\mathrm{{WD}}}}={n_wd:,}$)",
    )
    ax.scatter(wd["bp_rp"], wd["absolute_g_mag"], s=6, c="C1", alpha=0.45, label="WD box")
    ax.legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_wd_box.png", dpi=160)
    plt.close(fig)

    fig, ax = plot_cmd(
        wd["bp_rp"],
        wd["absolute_g_mag"],
        gridsize=45,
        mincnt=1,
        xlim=(-0.5, 1.2),
        ylim=(9.5, 15.5),
        title=rf"WD cooling track density ($N={n_wd:,}$)",
    )
    # Dark strokes for legend readability on white; pale underlay for contrast on yellow hexes.
    med = stats["med"].to_numpy()
    q25 = stats["q25"].to_numpy()
    q75 = stats["q75"].to_numpy()
    ax.plot(centers, med, color="w", lw=3.2, solid_capstyle="round", zorder=4)
    ax.plot(centers, q25, color="w", lw=2.2, ls="--", zorder=4)
    ax.plot(centers, q75, color="w", lw=2.2, ls="--", zorder=4)
    ax.plot(centers, med, color="0.1", lw=1.8, label="median track", zorder=5)
    ax.plot(centers, q25, color="0.1", lw=1.2, ls="--", zorder=5)
    ax.plot(centers, q75, color="0.1", lw=1.2, ls="--", label="IQR", zorder=5)
    ax.legend(loc="upper right", fontsize=8, frameon=True)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_wd_cooling_density.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.0, 4.6))
    ax.bar(centers, stats["n"].to_numpy(), width=0.08, color="C1", alpha=0.85)
    ax.set_xlabel(r"$BP-RP$")
    ax.set_ylabel("WD count")
    ax.set_title("Cooling-track colour occupancy")
    fig.tight_layout()
    fig.savefig(paths.img_dir / "wd_colour_occupancy.png", dpi=160)
    plt.close(fig)

    elapsed = time.perf_counter() - t0
    summary = {
        "avenue": "W16 / Part 3.3 WD cooling structure",
        "device": "cpu",
        "elapsed_s": {"total": round(elapsed, 3)},
        "n": int(len(vol)),
        "n_wd": int(n_wd),
        "pedagogy_n": PEDAGOGY_N,
        "mean_iqr_width_mg": mean_width,
        "pile_up": pile_up,
        "xp_note": xp_note,
        "teff_iqr": teff_spread,
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"verdict": verdict, "n_wd": n_wd, "mean_width": mean_width, "pile_up": pile_up}, indent=2))


if __name__ == "__main__":
    main()
