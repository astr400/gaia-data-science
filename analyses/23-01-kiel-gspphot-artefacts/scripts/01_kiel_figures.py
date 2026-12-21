#!/usr/bin/env python3
"""Audit the GSP-Phot Kiel diagram: which features are stars, which are the pipeline.

Reads the 23-01 cache (``00_fetch_sample.py``) and writes figures + ``summary.json``
to ``img/``. Three suspected artefacts from the 11-01 Kiel panel:

1. a hard-edged block at T_eff ~ 6000-7300 K, log g ~ 2.5-3.5 (red, metal-rich);
2. a short streak at log g ~ 1.1, T_eff ~ 6500 K (blue, very metal-poor);
3. sharp edges / pile-ups at the model-grid limits (log g, T_eff, [M/H]).

Each is traced to a cause that does not need the Kiel diagram itself: extinction,
CMD position (white dwarfs), best library, and the posterior width.
"""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LogNorm
from scipy.stats import binned_statistic_2d

from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

ANALYSIS_ID = "23-01-kiel-gspphot-artefacts"

# Kiel window used by 11-01 (cool right, low gravity up).
TEFF_LIM = (9000.0, 3000.0)
LOGG_LIM = (5.5, 0.0)
BINS = (np.linspace(3000, 9000, 241), np.linspace(0.0, 5.5, 221))

# Suspected features (boxes in T_eff, log g).
BLOCK = {"teff": (6000.0, 7300.0), "logg": (2.5, 3.5)}
STREAK = {"teff": (6000.0, 7200.0), "logg": (0.8, 1.5)}

# CMD white-dwarf region: faint and blue, well below the main sequence.
WD_MG_MIN = 10.0
WD_BPRP_MAX = 1.0

# Cleaning thresholds (stated, not tuned per feature).
A0_MAX = 2.0  # mag; drop heavy-extinction solutions
LOGG_WIDTH_MAX = 0.3  # dex; 84-16% posterior width
TEFF_REL_WIDTH_MAX = 0.10  # (84-16%)/T_eff
POE_MIN = 10.0
RUWE_MAX = 1.4

# Categorical slots (validated reference palette, fixed order).
SLOTS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]


def _in_box(frame: pd.DataFrame, box: dict) -> pd.Series:
    return frame["teff_gspphot"].between(*box["teff"]) & frame["logg_gspphot"].between(*box["logg"])


def _kiel_axes(ax, title: str | None = None) -> None:
    ax.set_xlim(*TEFF_LIM)
    ax.set_ylim(*LOGG_LIM)
    ax.set_xlabel(r"$T_{\mathrm{eff}}$ (K)")
    ax.set_ylabel(r"$\log g$ (cgs)")
    if title:
        ax.set_title(title)


def _draw_box(ax, box: dict, label: str, color: str = "k") -> None:
    (t0, t1), (g0, g1) = box["teff"], box["logg"]
    ax.plot([t0, t1, t1, t0, t0], [g0, g0, g1, g1, g0], color=color, lw=1.2, ls="--")
    # Label sits just above the box's top-left corner (T_eff and log g axes are inverted).
    ax.annotate(label, (t1, g0), xytext=(0, 3), textcoords="offset points",
                ha="left", va="bottom", fontsize=9, color=color)


def _density(ax, frame: pd.DataFrame, *, cmap: str = "viridis", vmax: float | None = None):
    h, xe, ye = np.histogram2d(frame["teff_gspphot"], frame["logg_gspphot"], bins=BINS)
    if vmax is None:
        # A library can be empty inside the Kiel window (e.g. hot-star grids).
        vmax = max(float(h.max()), 2.0)
    h = np.where(h > 0, h, np.nan)
    mesh = ax.pcolormesh(xe, ye, h.T, cmap=cmap, norm=LogNorm(vmin=1, vmax=vmax), rasterized=True)
    return mesh


def _median_map(ax, frame: pd.DataFrame, column: str, *, cmap: str, vmin: float, vmax: float,
                min_count: int = 3):
    x, y, v = frame["teff_gspphot"], frame["logg_gspphot"], frame[column]
    stat = binned_statistic_2d(x, y, v, statistic="median", bins=BINS)
    count = binned_statistic_2d(x, y, v, statistic="count", bins=BINS).statistic
    z = np.where(count >= min_count, stat.statistic, np.nan)
    return ax.pcolormesh(stat.x_edge, stat.y_edge, z.T, cmap=cmap, vmin=vmin, vmax=vmax,
                         rasterized=True)


def _savefig(fig, path) -> None:
    fig.tight_layout()
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    paths = analysis_paths(ANALYSIS_ID)
    out = paths.img_dir
    out.mkdir(parents=True, exist_ok=True)
    configure_plots()
    if not paths.sample_parquet_path.is_file():
        raise FileNotFoundError(f"Missing {paths.sample_parquet_path}; run 00_fetch_sample.py")

    df = load_sample(paths.sample_parquet_path).reset_index(drop=True)
    df["libname_gspphot"] = df["libname_gspphot"].astype(str).str.strip()
    df["logg_width"] = df["logg_gspphot_upper"] - df["logg_gspphot_lower"]
    df["teff_rel_width"] = (df["teff_gspphot_upper"] - df["teff_gspphot_lower"]) / df["teff_gspphot"]
    df["mh_width"] = df["mh_gspphot_upper"] - df["mh_gspphot_lower"]
    df["delta_mg"] = df["absmag_g_gspphot"] - (df["absolute_g_mag"] - df["ag_gspphot"])
    n = len(df)
    kiel = df[df["teff_gspphot"].between(3000, 9000) & df["logg_gspphot"].between(0, 5.5)]

    block = _in_box(df, BLOCK)
    streak = _in_box(df, STREAK)
    wd = (df["absolute_g_mag"] > WD_MG_MIN) & (df["bp_rp"] < WD_BPRP_MAX)
    hot_dwarf = df["teff_gspphot"].between(*BLOCK["teff"]) & df["logg_gspphot"].between(3.8, 4.4)

    libs = df["libname_gspphot"].value_counts()
    lib_order = list(libs.index)
    lib_color = {name: SLOTS[i % len(SLOTS)] for i, name in enumerate(lib_order[: len(SLOTS)])}

    figures: list[str] = []

    # 1 — Same stars, two renderings: alpha scatter (11-01) vs log density.
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.5), sharey=True)
    sc = axes[0].scatter(kiel["teff_gspphot"], kiel["logg_gspphot"], c=kiel["mh_gspphot"], s=4,
                         cmap="coolwarm", alpha=0.55, vmin=-1.0, vmax=0.5, rasterized=True,
                         linewidths=0)
    _kiel_axes(axes[0], r"11-01 rendering: scatter coloured by $[\mathrm{M/H}]$")
    fig.colorbar(sc, ax=axes[0], pad=0.02, label=r"$[\mathrm{M/H}]$ (dex)")
    mesh = _density(axes[1], kiel)
    _kiel_axes(axes[1], rf"Star counts per bin ($N={len(kiel):,}$)")
    axes[1].set_ylabel("")
    fig.colorbar(mesh, ax=axes[1], pad=0.02, label=r"$N$ per bin")
    for ax in axes:
        _draw_box(ax, BLOCK, "block")
        _draw_box(ax, STREAK, "streak")
    _savefig(fig, out / "kiel_scatter_vs_density.png")
    figures.append("kiel_scatter_vs_density.png")

    # 2 — Best library: small multiples, one density panel per library.
    shown = [name for name in lib_order if libs[name] >= 100][:6]
    ncol = min(3, len(shown))
    nrow = int(np.ceil(len(shown) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(4.6 * ncol, 4.0 * nrow), sharex=True, sharey=True,
                             squeeze=False)
    for ax, name in zip(axes.flat, shown):
        sub = kiel[kiel["libname_gspphot"] == name]
        _density(ax, sub)
        _kiel_axes(ax, f"{name}  ($N={len(sub):,}$, {libs[name] / n:.1%})")
        _draw_box(ax, BLOCK, "")
        _draw_box(ax, STREAK, "")
    for ax in list(axes.flat)[len(shown):]:
        ax.set_visible(False)
    for ax in axes[:, 1:].flat:
        ax.set_ylabel("")
    for ax in axes[:-1, :].flat:
        ax.set_xlabel("")
    fig.suptitle("GSP-Phot Kiel diagram split by best library", y=1.0)
    _savefig(fig, out / "kiel_by_library.png")
    figures.append("kiel_by_library.png")

    # 3 — Block = extinction: median A0 map + where the block sits on the CMD and sky.
    fig, axes = plt.subplots(1, 3, figsize=(17, 5.2), gridspec_kw={"width_ratios": [1.15, 1, 1]})
    mesh = _median_map(axes[0], kiel, "azero_gspphot", cmap="magma", vmin=0, vmax=5)
    _kiel_axes(axes[0], r"Median $A_0$ per Kiel bin")
    _draw_box(axes[0], BLOCK, "block", color="#257de0")
    fig.colorbar(mesh, ax=axes[0], pad=0.02, label=r"median $A_0$ (mag)")
    plot_cmd(df["bp_rp"], df["absolute_g_mag"], ax=axes[1], title=None, cmap="Greys", gridsize=100)
    axes[1].scatter(df.loc[block, "bp_rp"], df.loc[block, "absolute_g_mag"], s=3, c=SLOTS[1],
                    alpha=0.6, linewidths=0, rasterized=True, label=f"block ($N={int(block.sum()):,}$)")
    axes[1].scatter(df.loc[hot_dwarf, "bp_rp"].iloc[::20], df.loc[hot_dwarf, "absolute_g_mag"].iloc[::20],
                    s=3, c=SLOTS[0], alpha=0.4, linewidths=0, rasterized=True,
                    label=r"same $T_{\rm eff}$, $\log g$ 3.8–4.4 (1 in 20)")
    axes[1].set_title("Observed CMD position")
    axes[1].legend(loc="upper right", frameon=True, markerscale=4, fontsize=8)
    axes[2].hist(df.loc[hot_dwarf, "azero_gspphot"], bins=np.linspace(0, 8, 81), density=True,
                 histtype="step", lw=2, color=SLOTS[0], label=r"$\log g$ 3.8–4.4")
    axes[2].hist(df.loc[block, "azero_gspphot"], bins=np.linspace(0, 8, 81), density=True,
                 histtype="step", lw=2, color=SLOTS[1], label="block")
    axes[2].set_xlabel(r"$A_0$ from GSP-Phot (mag)")
    axes[2].set_ylabel("density")
    axes[2].set_title(r"Extinction, same $T_{\mathrm{eff}}$ range")
    axes[2].legend(frameon=False)
    _savefig(fig, out / "block_is_extinction.png")
    figures.append("block_is_extinction.png")

    # 4 — Streak = white dwarfs fitted with non-degenerate models.
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.5))
    plot_cmd(df["bp_rp"], df["absolute_g_mag"], ax=axes[0], title=None, cmap="Greys", gridsize=100,
             ylim=(-2.0, 16.0))
    axes[0].scatter(df.loc[wd, "bp_rp"], df.loc[wd, "absolute_g_mag"], s=4, c=SLOTS[0], alpha=0.6,
                    linewidths=0, rasterized=True, label=rf"WD region ($N={int(wd.sum()):,}$)")
    axes[0].scatter(df.loc[streak, "bp_rp"], df.loc[streak, "absolute_g_mag"], s=6, c=SLOTS[1],
                    alpha=0.8, linewidths=0, rasterized=True, label=rf"Kiel streak ($N={int(streak.sum()):,}$)")
    axes[0].axhline(WD_MG_MIN, color="0.4", lw=0.8, ls=":")
    axes[0].set_title("Observed CMD")
    axes[0].legend(loc="upper right", frameon=True, markerscale=3, fontsize=8)
    _density(axes[1], kiel[~wd.loc[kiel.index]], cmap="Greys")
    axes[1].scatter(df.loc[wd, "teff_gspphot"], df.loc[wd, "logg_gspphot"], s=5, c=SLOTS[0],
                    alpha=0.7, linewidths=0, rasterized=True, label="WD region")
    _kiel_axes(axes[1], "Where CMD white dwarfs land in the Kiel diagram")
    _draw_box(axes[1], STREAK, "streak")
    axes[1].legend(loc="lower left", frameon=True, markerscale=3, fontsize=8)
    _savefig(fig, out / "streak_is_white_dwarfs.png")
    figures.append("streak_is_white_dwarfs.png")

    # 5 — Grid edges: 1D marginals with fine bins.
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.4))
    hot = df["teff_gspphot"].between(6000, 9000)
    axes[0].hist(df.loc[hot, "logg_gspphot"], bins=np.arange(0, 5.6, 0.02), color=SLOTS[0])
    axes[0].set_xlabel(r"$\log g$ (cgs)")
    axes[0].set_title(r"$\log g$, $6000<T_{\mathrm{eff}}<9000$ K")
    axes[1].hist(df["teff_gspphot"], bins=np.arange(2500, 12000, 25), color=SLOTS[0])
    axes[1].set_xlabel(r"$T_{\mathrm{eff}}$ (K)")
    axes[1].set_title(r"$T_{\mathrm{eff}}$, all stars")
    axes[2].hist(df["mh_gspphot"], bins=np.arange(-4.0, 1.01, 0.02), color=SLOTS[0])
    axes[2].set_xlabel(r"$[\mathrm{M/H}]$ (dex)")
    axes[2].set_title(r"$[\mathrm{M/H}]$, all stars")
    for ax in axes:
        ax.set_yscale("log")
        ax.set_ylabel("stars per bin")
    _savefig(fig, out / "grid_edge_marginals.png")
    figures.append("grid_edge_marginals.png")

    # 6 — Posterior width: the artefacts are where the fit is least constrained.
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.5), sharey=True)
    m0 = _median_map(axes[0], kiel, "logg_width", cmap="viridis", vmin=0, vmax=0.6)
    _kiel_axes(axes[0], r"Median $\log g$ posterior width (84%−16%)")
    fig.colorbar(m0, ax=axes[0], pad=0.02, label="dex")
    m1 = _median_map(axes[1], kiel, "teff_rel_width", cmap="viridis", vmin=0, vmax=0.15)
    _kiel_axes(axes[1], r"Median relative $T_{\mathrm{eff}}$ width")
    axes[1].set_ylabel("")
    fig.colorbar(m1, ax=axes[1], pad=0.02, label=r"$\Delta T_{\mathrm{eff}}/T_{\mathrm{eff}}$")
    for ax in axes:
        _draw_box(ax, BLOCK, "block", color="w")
        _draw_box(ax, STREAK, "streak", color="w")
    _savefig(fig, out / "kiel_posterior_width.png")
    figures.append("kiel_posterior_width.png")

    # 7 — Cleaned Kiel: stated cuts, before vs after, coloured by median [M/H].
    cuts = {
        "not_cmd_white_dwarf": ~wd,
        f"a0_le_{A0_MAX}": df["azero_gspphot"] <= A0_MAX,
        f"logg_width_le_{LOGG_WIDTH_MAX}": df["logg_width"] <= LOGG_WIDTH_MAX,
        f"teff_rel_width_le_{TEFF_REL_WIDTH_MAX}": df["teff_rel_width"] <= TEFF_REL_WIDTH_MAX,
        f"poe_ge_{POE_MIN:g}": df["parallax_over_error"] >= POE_MIN,
        f"ruwe_le_{RUWE_MAX}": df["ruwe"] <= RUWE_MAX,
    }
    keep = np.ones(n, dtype=bool)
    cut_flow = {"all": n}
    for name, mask in cuts.items():
        keep &= mask.to_numpy()
        cut_flow[name] = int(keep.sum())
    clean = df[keep]
    clean_kiel = clean[clean["teff_gspphot"].between(3000, 9000) & clean["logg_gspphot"].between(0, 5.5)]

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.5), sharey=True)
    m0 = _median_map(axes[0], kiel, "mh_gspphot", cmap="coolwarm", vmin=-1.0, vmax=0.5)
    _kiel_axes(axes[0], rf"All GSP-Phot ($N={len(kiel):,}$)")
    m1 = _median_map(axes[1], clean_kiel, "mh_gspphot", cmap="coolwarm", vmin=-1.0, vmax=0.5)
    _kiel_axes(axes[1], rf"After stated cuts ($N={len(clean_kiel):,}$)")
    axes[1].set_ylabel("")
    for ax in axes:
        _draw_box(ax, BLOCK, "block")
        _draw_box(ax, STREAK, "streak")
    fig.colorbar(m1, ax=axes, pad=0.02, label=r"median $[\mathrm{M/H}]$ (dex)")
    fig.savefig(out / "kiel_before_after_cuts.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append("kiel_before_after_cuts.png")

    # Summary numbers.
    def frac(mask_num, mask_den):
        den = int(mask_den.sum())
        return round(float((mask_num & mask_den).sum()) / den, 4) if den else None

    def med(mask, col):
        return round(float(df.loc[mask, col].median()), 4) if mask.any() else None

    top_lib_block = df.loc[block, "libname_gspphot"].value_counts(normalize=True).round(4).to_dict()
    top_lib_streak = df.loc[streak, "libname_gspphot"].value_counts(normalize=True).round(4).to_dict()
    summary = {
        "n": n,
        "libraries": {k: int(v) for k, v in libs.items()},
        "block": {
            "n": int(block.sum()),
            "median_a0": med(block, "azero_gspphot"),
            "median_bp_rp": med(block, "bp_rp"),
            "median_absolute_g_mag": med(block, "absolute_g_mag"),
            "median_mh": med(block, "mh_gspphot"),
            "median_logg_width": med(block, "logg_width"),
            "frac_abs_b_lt_10": frac(df["b"].abs() < 10, block),
            "frac_a0_gt_2": frac(df["azero_gspphot"] > A0_MAX, block),
            "library_mix": top_lib_block,
            "frac_survive_cuts": frac(pd.Series(keep, index=df.index), block),
        },
        "hot_dwarf_reference": {
            "n": int(hot_dwarf.sum()),
            "median_a0": med(hot_dwarf, "azero_gspphot"),
            "median_bp_rp": med(hot_dwarf, "bp_rp"),
            "median_logg_width": med(hot_dwarf, "logg_width"),
            "frac_abs_b_lt_10": frac(df["b"].abs() < 10, hot_dwarf),
        },
        "streak": {
            "n": int(streak.sum()),
            "frac_in_cmd_wd_region": frac(wd, streak),
            "median_absolute_g_mag": med(streak, "absolute_g_mag"),
            "median_bp_rp": med(streak, "bp_rp"),
            "median_mh": med(streak, "mh_gspphot"),
            "library_mix": top_lib_streak,
            "frac_survive_cuts": frac(pd.Series(keep, index=df.index), streak),
        },
        "cmd_white_dwarfs": {
            "n": int(wd.sum()),
            "median_logg": med(wd, "logg_gspphot"),
            "frac_logg_lt_3": frac(df["logg_gspphot"] < 3, wd),
        },
        "grid_edges": {
            "logg_max": round(float(df["logg_gspphot"].max()), 4),
            "mh_max": round(float(df["mh_gspphot"].max()), 4),
            "n_mh_at_max": int((df["mh_gspphot"] >= df["mh_gspphot"].max() - 1e-3).sum()),
            "teff_min": round(float(df["teff_gspphot"].min()), 2),
            "n_teff_le_2510": int((df["teff_gspphot"] <= 2510).sum()),
        },
        "cut_flow": cut_flow,
        "thresholds": {
            "block": BLOCK, "streak": STREAK, "wd_mg_min": WD_MG_MIN, "wd_bprp_max": WD_BPRP_MAX,
            "a0_max": A0_MAX, "logg_width_max": LOGG_WIDTH_MAX,
            "teff_rel_width_max": TEFF_REL_WIDTH_MAX, "poe_min": POE_MIN, "ruwe_max": RUWE_MAX,
        },
        "figures": figures,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
