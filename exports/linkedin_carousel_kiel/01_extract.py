#!/usr/bin/env python3
"""Reduce the 23-01 sample to what the Kiel carousel needs.

Run where the Gaia cache lives: ``uv run python 01_extract.py OUTDIR``. Writes
``carousel_data.npz`` and two scatter images (2.3M dots are too many to ship as data).
Boxes and cuts are those of ``analyses/23-01-kiel-gspphot-artefacts/scripts/01_kiel_figures.py``.
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import binned_statistic_2d

from gaia_common.paths import analysis_paths
from gaia_common.sample import load_sample

OUT = Path(sys.argv[1])
BG = "#0b0d14"
BINS = (np.linspace(3000, 9000, 241), np.linspace(0.0, 5.5, 221))

df = load_sample(analysis_paths("23-01-kiel-gspphot-artefacts").sample_parquet_path).reset_index(drop=True)
t, g, mh = (df[c].to_numpy(float) for c in ("teff_gspphot", "logg_gspphot", "mh_gspphot"))
block = (t >= 6000) & (t <= 7300) & (g >= 2.5) & (g <= 3.5)
streak = (t >= 6000) & (t <= 7200) & (g >= 0.8) & (g <= 1.5)
wd = ((df["absolute_g_mag"] > 10) & (df["bp_rp"] < 1.0)).to_numpy()
lw = (df["logg_gspphot_upper"] - df["logg_gspphot_lower"]).to_numpy(float)
tw = ((df["teff_gspphot_upper"] - df["teff_gspphot_lower"]) / df["teff_gspphot"]).to_numpy(float)
keep = (~wd & (df["azero_gspphot"] <= 2.0) & (lw <= 0.3) & (tw <= 0.10)
        & (df["parallax_over_error"] >= 10) & (df["ruwe"] <= 1.4)).to_numpy(bool)
seen = (t >= 3000) & (t <= 9000) & (g >= 0) & (g <= 5.5)


def maps(m):
    count = np.histogram2d(t[m], g[m], bins=BINS)[0]
    med = binned_statistic_2d(t[m], g[m], mh[m], statistic="median", bins=BINS).statistic
    return count.astype("int32"), np.where(count >= 3, med, np.nan).astype("float32")


c_all, m_all = maps(seen)
c_cut, m_cut = maps(seen & keep)
dwarf = (t >= 6000) & (t <= 7300) & (g >= 3.8) & (g <= 4.4)
num = {
    "n_all": len(df), "n_seen": int(seen.sum()), "n_keep": int(keep.sum()), "n_block": int(block.sum()),
    "n_streak": int(streak.sum()), "block_near_plane": float((df["b"].abs()[block] < 10).mean()),
    "dwarf_near_plane": float((df["b"].abs()[dwarf] < 10).mean()),
    "block_a0": float(df["azero_gspphot"][block].median()), "streak_wd": float(wd[streak].mean()),
    "streak_teff_iqr": float(np.subtract(*np.percentile(t[streak], [75, 25]))),
    "streak_colour_p5": float(df["bp_rp"][streak].quantile(0.05)), "streak_colour_p95": float(df["bp_rp"][streak].quantile(0.95)),
    "block_survive": float(keep[block].mean()), "streak_survive": float(keep[streak].mean()),
    "block_logg_width": float(np.nanmedian(lw[block])), "dwarf_logg_width": float(np.nanmedian(lw[dwarf])),
    "wd_removed": int(wd.sum()),
}
print(num)
np.savez_compressed(OUT / "carousel_data.npz", count=c_all, count_cut=c_cut, mh=m_all, mh_cut=m_cut, **num)
for name, size, s in (("scatter_wide.png", (8.96, 8.1), 5), ("scatter_tall.png", (4.48, 5.67), 1.8)):
    fig = plt.figure(figsize=size, facecolor=BG)
    ax = fig.add_axes((0, 0, 1, 1), facecolor=BG)
    ax.axis("off")
    ax.scatter(t[seen], g[seen], c=mh[seen], s=s, cmap="coolwarm", alpha=0.55, vmin=-1, vmax=0.5, lw=0)
    ax.set(xlim=(9000, 3000), ylim=(5.5, 0))
    fig.savefig(OUT / name, dpi=200, facecolor=BG)
    plt.close(fig)
