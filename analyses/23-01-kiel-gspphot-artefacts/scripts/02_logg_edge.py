#!/usr/bin/env python3
"""The log g ~ 3.5 edge for hot stars: stars, or the GSP-Phot prior?

Neither GSP-Phot library has a bound at log g = 3.5 ("A" spans 2.5-4.5, MARCS
reaches 5.5), yet hot-star log g steps up and spikes there. This script compares
GSP-Phot log g with a log g whose luminosity comes from the parallax:

    log g_plx = 4.438 + log M + 4 log(T_eff / 5772 K) - log(L / L_sun),
    M_bol = M_G - A_G + BC_G(T_eff),  log L = -0.4 (M_bol - 4.74).

M, T_eff and A_G are still GSP-Phot values; only L is independent. BC_G uses the
Andrae et al. (2018) polynomial, valid for 4000-8000 K, so T_eff is held to
6000-8000 K. Writes figures and a ``logg_edge`` block to ``img/summary_logg_edge.json``.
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
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

ANALYSIS_ID = "23-01-kiel-gspphot-artefacts"

TEFF_RANGE = (6000.0, 8000.0)
POE_MIN = 10.0
EDGE = 3.5
EDGE_BAND = (3.49, 3.53)
LOW_A0 = 0.5
HIGH_A0 = 2.0
FINE_BINS = np.arange(3.0, 4.2001, 0.02)

# Andrae et al. (2018) BC_G coefficients in powers of (T_eff - 5772 K).
BCG_COEFFS = (6.000e-02, 6.731e-05, -6.647e-08, 2.859e-11, -7.197e-15)

PARSEC_FILE = "parsec_isochrones.parquet"  # cached PARSEC table (ezpadova query)

GSP_COLOR = "#257de0"
PLX_COLOR = "#f47230"


def logg_from_parallax(frame: pd.DataFrame) -> pd.Series:
    teff = frame["teff_gspphot"]
    x = teff - 5772.0
    bc_g = sum(c * x**i for i, c in enumerate(BCG_COEFFS))
    m_bol = frame["absolute_g_mag"] - frame["ag_gspphot"] + bc_g
    log_l = -0.4 * (m_bol - 4.74)
    return 4.438 + np.log10(frame["mass_gspphot"]) + 4.0 * np.log10(teff / 5772.0) - log_l


def _hist_pair(ax, d: pd.DataFrame, title: str) -> None:
    ax.hist(d["logg_gspphot"], bins=FINE_BINS, histtype="step", lw=2, color=GSP_COLOR,
            label=r"GSP-Phot $\log g$")
    ax.hist(d["logg_plx"], bins=FINE_BINS, histtype="step", lw=2, color=PLX_COLOR,
            label=r"$\log g$ from parallax luminosity")
    ax.axvline(EDGE, color="0.3", lw=0.8, ls=":")
    ax.set_xlabel(r"$\log g$ (cgs)")
    ax.set_ylabel(r"stars per 0.02 dex")
    ax.set_title(f"{title} ($N={len(d):,}$)")


def main() -> None:
    paths = analysis_paths(ANALYSIS_ID)
    out = paths.img_dir
    out.mkdir(parents=True, exist_ok=True)
    configure_plots()

    df = load_sample(paths.sample_parquet_path).reset_index(drop=True)
    df["libname_gspphot"] = df["libname_gspphot"].astype(str).str.strip()
    hot = df[
        df["teff_gspphot"].between(*TEFF_RANGE)
        & (df["parallax_over_error"] >= POE_MIN)
        & df["mass_gspphot"].gt(0)
        & df["ag_gspphot"].notna()
    ].copy()
    hot["logg_plx"] = logg_from_parallax(hot)
    hot["logg_width"] = hot["logg_gspphot_upper"] - hot["logg_gspphot_lower"]
    hot = hot[np.isfinite(hot["logg_plx"])]
    low = hot[hot["azero_gspphot"] < LOW_A0]
    high = hot[hot["azero_gspphot"] > HIGH_A0]
    figures: list[str] = []

    # 1 — Marginals: GSP-Phot steps and spikes at 3.5; parallax log g does not.
    fig, axes = plt.subplots(1, 3, figsize=(17, 4.6))
    _hist_pair(axes[0], hot, rf"$\varpi/\sigma_\varpi\geq{POE_MIN:g}$")
    _hist_pair(axes[1], low, rf"$A_0<{LOW_A0}$")
    _hist_pair(axes[2], high, rf"$A_0>{HIGH_A0:g}$")
    axes[0].legend(loc="upper left", frameon=False, fontsize=9)
    fig.suptitle(rf"Hot stars, {TEFF_RANGE[0]:.0f}–{TEFF_RANGE[1]:.0f} K", y=1.02)
    fig.tight_layout()
    fig.savefig(out / "logg_edge_marginals.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append("logg_edge_marginals.png")

    # 2 — Star by star: a horizontal ridge at GSP-Phot log g = 3.5.
    fig, ax = plt.subplots(figsize=(7.2, 6.4))
    rng = (2.8, 4.4)
    h, xe, ye = np.histogram2d(hot["logg_plx"], hot["logg_gspphot"], bins=160, range=[rng, rng])
    mesh = ax.pcolormesh(xe, ye, np.where(h > 0, h, np.nan).T, cmap="viridis",
                         norm=LogNorm(vmin=1, vmax=max(h.max(), 2)), rasterized=True)
    ax.plot(rng, rng, color="k", lw=1, ls="--", label="1:1")
    ax.axhline(EDGE, color="#ec4647", lw=1, ls=":", label=rf"GSP-Phot $\log g={EDGE}$")
    ax.set_xlim(*rng)
    ax.set_ylim(*rng)
    ax.set_xlabel(r"$\log g$ from parallax luminosity")
    ax.set_ylabel(r"GSP-Phot $\log g$")
    ax.set_title("Same stars, two gravities")
    ax.set_aspect("equal")
    ax.legend(loc="upper left", frameon=True, fontsize=9)
    fig.colorbar(mesh, ax=ax, pad=0.02, label=r"$N$ per bin")
    fig.tight_layout()
    fig.savefig(out / "logg_edge_plx_vs_gsp.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append("logg_edge_plx_vs_gsp.png")

    # 3 — Kiel zoom: where the edge sits, and what age / mass GSP-Phot assigns there.
    bins = (np.linspace(*TEFF_RANGE, 81), np.linspace(2.8, 4.4, 81))
    fig, axes = plt.subplots(1, 3, figsize=(18, 5.2), sharey=True)
    h, xe, ye = np.histogram2d(hot["teff_gspphot"], hot["logg_gspphot"], bins=bins)
    m0 = axes[0].pcolormesh(xe, ye, np.where(h > 0, h, np.nan).T, cmap="viridis",
                            norm=LogNorm(vmin=1, vmax=max(h.max(), 2)), rasterized=True)
    fig.colorbar(m0, ax=axes[0], pad=0.02, label=r"$N$ per bin")
    axes[0].set_title("Star counts")
    for ax, col, label, cmap, lims in (
        (axes[1], "age_gspphot", "median age (Gyr)", "magma", (0, 3)),
        (axes[2], "mass_gspphot", r"median mass ($M_\odot$)", "cividis", (1.2, 2.6)),
    ):
        stat = binned_statistic_2d(hot["teff_gspphot"], hot["logg_gspphot"], hot[col],
                                   statistic="median", bins=bins)
        count = binned_statistic_2d(hot["teff_gspphot"], hot["logg_gspphot"], hot[col],
                                    statistic="count", bins=bins).statistic
        z = np.where(count >= 5, stat.statistic, np.nan)
        m = ax.pcolormesh(stat.x_edge, stat.y_edge, z.T, cmap=cmap, vmin=lims[0], vmax=lims[1],
                          rasterized=True)
        fig.colorbar(m, ax=ax, pad=0.02, label=label)
        ax.set_title(f"GSP-Phot {label.split(' (')[0]}")
    for ax in axes:
        ax.set_xlim(TEFF_RANGE[1], TEFF_RANGE[0])
        ax.set_ylim(4.4, 2.8)
        ax.axhline(EDGE, color="w", lw=0.8, ls=":")
        ax.set_xlabel(r"$T_{\mathrm{eff}}$ (K)")
    axes[0].set_ylabel(r"$\log g$ (cgs)")
    fig.tight_layout()
    fig.savefig(out / "logg_edge_kiel_zoom.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append("logg_edge_kiel_zoom.png")

    # 4 — PARSEC overlay: where the isochrone main sequence runs out of gravity.
    parsec_summary = None
    parsec_path = paths.cache_dir / PARSEC_FILE
    if parsec_path.is_file():
        iso = pd.read_parquet(parsec_path)
        iso["MH_r"] = iso["MH"].round(1)
        iso["teff"] = 10.0 ** iso["logTe"]
        ms_floor = (
            iso[iso["label"] == 1].groupby(["MH_r", "logAge"])
            .apply(lambda d: d.loc[d["logg"].idxmin(), ["teff", "logg", "Mini"]], include_groups=False)
            .reset_index()
        )
        fig, axes = plt.subplots(1, 2, figsize=(15, 5.6), gridspec_kw={"width_ratios": [1.25, 1]})
        h, xe, ye = np.histogram2d(hot["teff_gspphot"], hot["logg_gspphot"], bins=bins)
        axes[0].pcolormesh(xe, ye, np.where(h > 0, h, np.nan).T, cmap="Greys",
                           norm=LogNorm(vmin=1, vmax=max(h.max(), 2)), rasterized=True)
        ages = sorted(iso["logAge"].unique())
        cmap = plt.get_cmap("plasma")
        solar = iso[iso["MH_r"] == 0.0]
        for i, la in enumerate(ages):
            d = solar[solar["logAge"] == la]
            color = cmap(0.1 + 0.8 * i / max(len(ages) - 1, 1))
            ms, sgb = d[d["label"] == 1], d[d["label"] == 2]
            axes[0].plot(ms["teff"], ms["logg"], color=color, lw=1.6,
                         label=rf"{10 ** (la - 9):.1f} Gyr")
            axes[0].plot(sgb["teff"], sgb["logg"], color=color, lw=1.0, ls=":")
        for mh, marker in ((-0.5, "v"), (0.0, "o"), (0.3, "^")):
            pts = ms_floor[ms_floor["MH_r"] == mh]
            axes[0].scatter(pts["teff"], pts["logg"], marker=marker, s=36, facecolor="w",
                            edgecolor="k", zorder=5, label=rf"MS $\log g$ minimum, $[\mathrm{{M/H}}]={mh:+.1f}$")
        axes[0].axhline(EDGE, color="#ec4647", lw=1, ls="--")
        axes[0].set_xlim(8600, TEFF_RANGE[0])  # stars stop at 8000 K (BC_G validity)
        axes[0].set_ylim(4.4, 2.8)
        axes[0].set_xlabel(r"$T_{\mathrm{eff}}$ (K)")
        axes[0].set_ylabel(r"$\log g$ (cgs)")
        axes[0].set_title(r"GSP-Phot hot stars + PARSEC, $[\mathrm{M/H}]=0$ (solid MS, dotted subgiant)")
        axes[0].legend(loc="lower left", fontsize=7, ncol=2, frameon=True)

        axes[1].hist(hot["logg_gspphot"], bins=FINE_BINS, histtype="step", lw=2, color=GSP_COLOR,
                     label=r"GSP-Phot $\log g$")
        axes[1].hist(hot["logg_plx"], bins=FINE_BINS, histtype="step", lw=2, color=PLX_COLOR,
                     label=r"$\log g$ from parallax luminosity")
        shade = {-0.5: "#00b894", 0.0: "#6a4ce2", 0.3: "#ee7fac"}
        for mh, color in shade.items():
            pts = ms_floor[(ms_floor["MH_r"] == mh) & (ms_floor["logAge"] <= 9.15)]
            axes[1].axvspan(pts["logg"].min(), pts["logg"].max(), color=color, alpha=0.25,
                            label=rf"PARSEC MS floor, $[\mathrm{{M/H}}]={mh:+.1f}$, 0.5–1.3 Gyr")
        axes[1].set_xlabel(r"$\log g$ (cgs)")
        axes[1].set_ylabel("stars per 0.02 dex")
        axes[1].set_xlim(3.0, 4.2)
        axes[1].set_title(r"Hot stars, $\varpi/\sigma_\varpi\geq10$")
        axes[1].legend(loc="upper left", fontsize=7, frameon=False)
        fig.tight_layout()
        fig.savefig(out / "logg_edge_parsec.png", dpi=160, bbox_inches="tight")
        plt.close(fig)
        figures.append("logg_edge_parsec.png")
        parsec_summary = {
            "file": PARSEC_FILE,
            "ms_logg_floor": [
                {"mh": float(r.MH_r), "log_age": round(float(r.logAge), 2), "teff": round(float(r.teff), 0),
                 "logg": round(float(r.logg), 3), "m_ini": round(float(r.Mini), 3)}
                for r in ms_floor.itertuples()
            ],
        }

    # Summary numbers.
    def band_stats(d: pd.DataFrame, lo: float, hi: float) -> dict:
        s = d[d["logg_gspphot"].between(lo, hi)]
        return {
            "n": int(len(s)),
            "median_logg_plx": round(float(s["logg_plx"].median()), 3),
            "median_logg_width": round(float(s["logg_width"].median()), 4),
            "median_a0": round(float(s["azero_gspphot"].median()), 3),
            "median_mass": round(float(s["mass_gspphot"].median()), 3),
            "median_age_gyr": round(float(s["age_gspphot"].median()), 3),
            "frac_lib_A": round(float((s["libname_gspphot"] == "A").mean()), 3),
        }

    def step_ratio(d: pd.DataFrame, col: str) -> float:
        """Stars in [3.50, 3.56) over stars in [3.44, 3.50)."""
        above = d[col].between(EDGE, EDGE + 0.06, inclusive="left").sum()
        below = d[col].between(EDGE - 0.06, EDGE, inclusive="left").sum()
        return round(float(above) / float(below), 3) if below else float("nan")

    library_ranges = (
        df.groupby("libname_gspphot")[["teff_gspphot", "logg_gspphot", "mh_gspphot"]]
        .agg(["min", "max"]).round(3)
    )
    summary = {
        "selection": {"teff": TEFF_RANGE, "poe_min": POE_MIN, "n": int(len(hot))},
        "library_ranges": {
            lib: {f"{c}_{s}": float(library_ranges.loc[lib, (c, s)])
                  for c, s in library_ranges.columns}
            for lib in library_ranges.index
        },
        "median_logg_plx_minus_gsp": round(float((hot["logg_plx"] - hot["logg_gspphot"]).median()), 3),
        "step_ratio_gsp": {"all": step_ratio(hot, "logg_gspphot"), "low_a0": step_ratio(low, "logg_gspphot"),
                           "high_a0": step_ratio(high, "logg_gspphot")},
        "step_ratio_plx": {"all": step_ratio(hot, "logg_plx"), "low_a0": step_ratio(low, "logg_plx"),
                           "high_a0": step_ratio(high, "logg_plx")},
        "edge_band": band_stats(hot, *EDGE_BAND),
        "below_edge_3p6_3p7": band_stats(hot, 3.6, 3.7),
        "above_edge_3p3_3p45": band_stats(hot, 3.3, 3.45),
        "frac_in_edge_band_by_teff": {
            f"{t0}": round(float(hot.loc[hot["teff_gspphot"].between(t0, t0 + 250), "logg_gspphot"]
                                 .between(*EDGE_BAND).mean()), 4)
            for t0 in range(int(TEFF_RANGE[0]), int(TEFF_RANGE[1]), 250)
        },
        "parsec": parsec_summary,
        "figures": figures,
    }
    (out / "summary_logg_edge.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
