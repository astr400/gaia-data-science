#!/usr/bin/env python3
"""What the Kiel block and streak really contain (instead of cutting them).

Block (T_eff 6000-7300 K, log g 2.5-3.5): compared against GSP-Spec (RVS) for the
same stars from the 12-01 cache (same 1% level-8 footprint), and against the
GSP-Phot solutions of their CMD neighbours at low latitude.

Streak (log g 0.8-1.5, T_eff 6000-7200 K): CMD white dwarfs; GSP-Phot T_eff and
log g against observed colour, to show the solution does not track the star.

Writes figures and ``img/summary_globs.json``.
"""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LogNorm

from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

ANALYSIS_ID = "23-01-kiel-gspphot-artefacts"
SPEC_ID = "12-01-ap-rvs-gspspec"

BLOCK = {"teff": (6000.0, 7300.0), "logg": (2.5, 3.5)}
STREAK = {"teff": (6000.0, 7200.0), "logg": (0.8, 1.5)}
WD_MG_MIN, WD_BPRP_MAX = 10.0, 1.0
# Observed-CMD box holding the block at low latitude (from its 5-95% range).
CMD_BOX = {"bp_rp": (1.9, 2.6), "absolute_g_mag": (1.5, 3.8), "abs_b_max": 10.0}

BLOCK_C, OTHER_C, GREY = "#f47230", "#257de0", "0.55"


def _in(frame: pd.DataFrame, box: dict) -> pd.Series:
    return frame["teff_gspphot"].between(*box["teff"]) & frame["logg_gspphot"].between(*box["logg"])


def _kiel(ax, title: str, tlim=(9000, 3000), glim=(5.5, 0.0)) -> None:
    ax.set_xlim(*tlim)
    ax.set_ylim(*glim)
    ax.set_xlabel(r"$T_{\mathrm{eff}}$ (K)")
    ax.set_ylabel(r"$\log g$ (cgs)")
    ax.set_title(title)


def _background(ax, t, g) -> None:
    h, xe, ye = np.histogram2d(t, g, bins=(np.linspace(3000, 9000, 151), np.linspace(0, 5.5, 141)))
    ax.pcolormesh(xe, ye, np.where(h > 0, h, np.nan).T, cmap="Greys",
                  norm=LogNorm(vmin=1, vmax=max(h.max(), 2)), rasterized=True)


def _box(ax, box: dict, color="k") -> None:
    (t0, t1), (g0, g1) = box["teff"], box["logg"]
    ax.plot([t0, t1, t1, t0, t0], [g0, g0, g1, g1, g0], color=color, lw=1.0, ls="--")


def _q(s: pd.Series) -> list[float]:
    return [round(float(v), 3) for v in s.quantile([0.25, 0.5, 0.75])]


def main() -> None:
    paths = analysis_paths(ANALYSIS_ID)
    out = paths.img_dir
    out.mkdir(parents=True, exist_ok=True)
    configure_plots()

    df = load_sample(paths.sample_parquet_path).reset_index(drop=True)
    df["libname_gspphot"] = df["libname_gspphot"].astype(str).str.strip()
    spec = load_sample(analysis_paths(SPEC_ID).sample_parquet_path)
    spec = spec[["source_id", "teff_gspspec", "logg_gspspec", "mh_gspspec"]].dropna()

    block = _in(df, BLOCK)
    streak = _in(df, STREAK)
    wd = (df["absolute_g_mag"] > WD_MG_MIN) & (df["bp_rp"] < WD_BPRP_MAX)
    cmd_box = (
        df["bp_rp"].between(*CMD_BOX["bp_rp"])
        & df["absolute_g_mag"].between(*CMD_BOX["absolute_g_mag"])
        & (df["b"].abs() < CMD_BOX["abs_b_max"])
    )
    figures: list[str] = []

    # 1 — Block vs GSP-Spec: same stars, RVS parameters.
    matched = df[block].merge(spec, on="source_id", how="inner")
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.6), sharex=True, sharey=True)
    for ax in axes:
        _background(ax, spec["teff_gspspec"], spec["logg_gspspec"])
        _box(ax, BLOCK)
    axes[0].scatter(matched["teff_gspphot"], matched["logg_gspphot"], s=5, c=BLOCK_C, alpha=0.6,
                    linewidths=0, rasterized=True)
    _kiel(axes[0], rf"Block stars, GSP-Phot ($N={len(matched):,}$ with RVS)")
    axes[1].scatter(matched["teff_gspspec"], matched["logg_gspspec"], s=5, c=BLOCK_C, alpha=0.6,
                    linewidths=0, rasterized=True)
    _kiel(axes[1], "Same stars, GSP-Spec (RVS)")
    axes[1].set_ylabel("")
    fig.text(0.5, -0.01, "Grey: all GSP-Spec stars in the footprint (GSP-Spec Kiel)", ha="center",
             fontsize=9, color="0.35")
    fig.tight_layout()
    fig.savefig(out / "block_vs_gspspec.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append("block_vs_gspspec.png")

    # 2 — Block in context: its CMD neighbours mostly get cool-giant solutions.
    box = df[cmd_box]
    in_block = block[box.index]
    fig, axes = plt.subplots(1, 3, figsize=(18, 5.4))
    plot_cmd(df.loc[df["b"].abs() < CMD_BOX["abs_b_max"], "bp_rp"],
             df.loc[df["b"].abs() < CMD_BOX["abs_b_max"], "absolute_g_mag"],
             ax=axes[0], title=None, cmap="Greys", gridsize=100)
    axes[0].scatter(box.loc[~in_block, "bp_rp"].iloc[::10], box.loc[~in_block, "absolute_g_mag"].iloc[::10],
                    s=3, c=OTHER_C, alpha=0.4, linewidths=0, rasterized=True,
                    label=rf"CMD box, not block (1 in 10 of {int((~in_block).sum()):,})")
    axes[0].scatter(box.loc[in_block, "bp_rp"], box.loc[in_block, "absolute_g_mag"], s=3, c=BLOCK_C,
                    alpha=0.6, linewidths=0, rasterized=True,
                    label=rf"block ($N={int(in_block.sum()):,}$)")
    axes[0].set_title(rf"Observed CMD, $|b|<{CMD_BOX['abs_b_max']:g}^\circ$")
    axes[0].legend(loc="upper right", frameon=True, markerscale=4, fontsize=8)

    _background(axes[1], df["teff_gspphot"], df["logg_gspphot"])
    axes[1].scatter(box.loc[~in_block, "teff_gspphot"].iloc[::10],
                    box.loc[~in_block, "logg_gspphot"].iloc[::10], s=3, c=OTHER_C, alpha=0.4,
                    linewidths=0, rasterized=True)
    axes[1].scatter(box.loc[in_block, "teff_gspphot"], box.loc[in_block, "logg_gspphot"], s=3,
                    c=BLOCK_C, alpha=0.6, linewidths=0, rasterized=True)
    _box(axes[1], BLOCK)
    _kiel(axes[1], "GSP-Phot solutions for the CMD box")

    g_bins = np.arange(10, 19.01, 0.5)
    centers = 0.5 * (g_bins[1:] + g_bins[:-1])
    idx = np.digitize(box["phot_g_mean_mag"], g_bins) - 1
    frac = [in_block[idx == i].mean() if (idx == i).sum() >= 30 else np.nan for i in range(len(centers))]
    lib_a = [(box["libname_gspphot"][idx == i] == "A").mean() if (idx == i).sum() >= 30 else np.nan
             for i in range(len(centers))]
    axes[2].plot(centers, frac, "o-", color=BLOCK_C, label="in block")
    axes[2].plot(centers, lib_a, "s--", color=OTHER_C, label='best library "A"')
    axes[2].set_xlabel(r"$G$ (mag)")
    axes[2].set_ylabel("fraction of CMD-box stars")
    axes[2].set_title("Faint stars fall into the block")
    axes[2].legend(frameon=False)
    fig.tight_layout()
    fig.savefig(out / "block_cmd_context.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append("block_cmd_context.png")

    # 3 — Streak: GSP-Phot T_eff and log g do not follow white-dwarf colour.
    w = df[wd]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.0), sharex=True)
    for ax, col, label in ((axes[0], "teff_gspphot", r"GSP-Phot $T_{\mathrm{eff}}$ (K)"),
                           (axes[1], "logg_gspphot", r"GSP-Phot $\log g$ (cgs)")):
        ax.scatter(w.loc[~streak[w.index], "bp_rp"], w.loc[~streak[w.index], col], s=6, c=OTHER_C,
                   alpha=0.6, linewidths=0, label="other CMD white dwarfs")
        ax.scatter(w.loc[streak[w.index], "bp_rp"], w.loc[streak[w.index], col], s=6, c=BLOCK_C,
                   alpha=0.6, linewidths=0, label="in Kiel streak")
        ax.set_xlabel(r"observed $\mathrm{BP}-\mathrm{RP}$ (mag)")
        ax.set_ylabel(label)
    for ax in axes:
        ax.set_xlim(-0.7, 1.05)  # a few BP/RP-blended sources reach BP-RP ~ -6
    axes[0].set_title(rf"CMD white dwarfs ($N={len(w):,}$)")
    axes[1].set_title("Gravity assigned")
    axes[1].invert_yaxis()
    axes[0].legend(frameon=True, markerscale=3, fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "streak_pinned_solution.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append("streak_pinned_solution.png")

    # Summary numbers.
    wd_bins = [(-0.6, 0.0), (0.0, 0.2), (0.2, 0.4), (0.4, 0.7), (0.7, 1.0)]
    summary = {
        "block": {
            "n": int(block.sum()),
            "n_with_gspspec": int(len(matched)),
            "gspspec_teff_q": _q(matched["teff_gspspec"]),
            "gspspec_logg_q": _q(matched["logg_gspspec"]),
            "gspspec_mh_q": _q(matched["mh_gspspec"]),
            "gspphot_teff_q_matched": _q(matched["teff_gspphot"]),
            "gspphot_logg_q_matched": _q(matched["logg_gspphot"]),
            "frac_spec_cool_giant": round(float(((matched["teff_gspspec"] < 5200)
                                                 & (matched["logg_gspspec"] < 3.0)).mean()), 3),
            "median_g_mag_all": round(float(df.loc[block, "phot_g_mean_mag"].median()), 2),
            "median_g_mag_with_spec": round(float(matched["phot_g_mean_mag"].median()), 2),
        },
        "cmd_box": {
            "definition": CMD_BOX,
            "n": int(cmd_box.sum()),
            "frac_in_block": round(float(in_block.mean()), 4),
            "not_block_teff_median": round(float(box.loc[~in_block, "teff_gspphot"].median()), 0),
            "not_block_logg_median": round(float(box.loc[~in_block, "logg_gspphot"].median()), 3),
            "frac_in_block_by_g": {f"{c:.2f}": (None if np.isnan(v) else round(float(v), 4))
                                   for c, v in zip(centers, frac)},
        },
        "streak": {
            "n": int(streak.sum()),
            "n_cmd_wd": int((streak & wd).sum()),
            "teff_q_streak": _q(df.loc[streak, "teff_gspphot"]),
            "logg_q_streak": _q(df.loc[streak, "logg_gspphot"]),
            "wd_by_colour": {
                f"{lo}..{hi}": {
                    "n": int(w["bp_rp"].between(lo, hi).sum()),
                    "frac_streak": round(float(streak[w.index][w["bp_rp"].between(lo, hi)].mean()), 3),
                    "teff_median": round(float(w.loc[w["bp_rp"].between(lo, hi), "teff_gspphot"].median()), 0),
                    "logg_median": round(float(w.loc[w["bp_rp"].between(lo, hi), "logg_gspphot"].median()), 3),
                }
                for lo, hi in wd_bins
            },
            "n_not_cmd_wd": int((streak & ~wd).sum()),
        },
        "figures": figures,
    }
    (out / "summary_globs.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
