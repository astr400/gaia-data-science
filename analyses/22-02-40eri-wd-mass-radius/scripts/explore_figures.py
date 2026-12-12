#!/usr/bin/env python3
"""40 Eri B mass–radius / mass–volume pedagogy from Gaia + published orbit."""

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
from gaia_common.query_cache import fetch_adql_cached
from gaia_common.sample import load_sample

# PS05 published visual-binary elements (40 Eri B–C).
P_YR = 247.9
A_ARCSEC = 6.89  # angular semi-major of reduced mass
A_B_OVER_A_C = 0.37
M_BOL_B = 9.6
TEFF_B = 16_900.0  # K
SIRIUS_B = {"M_sun": 1.02, "R_sun": 0.0084, "label": "Sirius B (ref)"}
TSUN = 5772.0
RA0, DEC0 = 63.8177, -7.6525
CONE_ARCMIN = 3.0


def _cone_adql() -> str:
    r = CONE_ARCMIN / 60.0
    return f"""
SELECT source_id, ra, dec, parallax, pmra, pmdec, radial_velocity,
       phot_g_mean_mag, bp_rp, ruwe
FROM gaiadr4.gaia_source
WHERE 1=CONTAINS(
  POINT('ICRS', ra, dec),
  CIRCLE('ICRS', {RA0}, {DEC0}, {r})
)
"""


def _wd_mask(frame: pd.DataFrame) -> pd.Series:
    return (
        (frame["bp_rp"] > -0.5)
        & (frame["bp_rp"] < 1.2)
        & (frame["absolute_g_mag"] > 9.5)
        & (frame["absolute_g_mag"] < 14.5)
    )


def main() -> None:
    paths = analysis_paths("22-02-40eri-wd-mass-radius")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    paths.cache_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    t0 = time.perf_counter()

    cone = fetch_adql_cached(
        _cone_adql(),
        cache_dir=paths.cache_dir,
        name="cone_40eri",
        prefer_sync=True,
    )
    cone = add_absolute_g_mag(cone)

    def _row_by_g(mask: pd.Series) -> tuple[pd.Series, int] | tuple[None, None]:
        """Return a column-dtype-safe row (avoid float64 source_id upcast)."""
        sub = cone.loc[mask].sort_values("phot_g_mean_mag")
        if sub.empty:
            return None, None
        idx = sub.index[0]
        # Pull source_id from the column (int64), not from iloc Series (float-upcast).
        sid = int(cone.at[idx, "source_id"])
        row = cone.loc[idx].copy()
        row["source_id"] = sid
        return row, sid

    # A: brightest star in the cone.
    primary, sid_a = _row_by_g(cone["phot_g_mean_mag"].notna())
    # B: hot/blue WD — often lacks usable Gaia parallax; identify by G and colour.
    b_row, sid_b = _row_by_g(
        (cone["phot_g_mean_mag"] > 8.5)
        & (cone["phot_g_mean_mag"] < 11.0)
        & (cone["bp_rp"] < 0.5)
    )
    # C: red M dwarf companion.
    c_row, sid_c = _row_by_g(
        (cone["phot_g_mean_mag"] > 8.5)
        & (cone["phot_g_mean_mag"] < 12.0)
        & (cone["bp_rp"] > 2.0)
    )

    has_a = primary is not None
    has_b = b_row is not None
    has_c = c_row is not None

    plx_parts = []
    if has_a and pd.notna(primary["parallax"]) and float(primary["parallax"]) > 0:
        plx_parts.append(float(primary["parallax"]))
    if has_c and pd.notna(c_row["parallax"]) and float(c_row["parallax"]) > 0:
        plx_parts.append(float(c_row["parallax"]))
    plx = float(np.mean(plx_parts)) if plx_parts else float("nan")
    dist_pc = 1000.0 / plx if np.isfinite(plx) and plx > 0 else float("nan")

    # Fill absolute mag for B using system parallax if missing.
    if has_b and (not np.isfinite(float(b_row["absolute_g_mag"]) if pd.notna(b_row["absolute_g_mag"]) else np.nan)) and np.isfinite(plx):
        b_row["parallax"] = plx
        b_row["absolute_g_mag"] = float(b_row["phot_g_mean_mag"]) + 5.0 * np.log10(plx) - 10.0

    # a (AU) = a('') / π(') = a('') / (π_mas / 1000)
    a_au = A_ARCSEC * 1000.0 / plx if np.isfinite(plx) and plx > 0 else float("nan")
    m_tot = (a_au**3) / (P_YR**2) if np.isfinite(a_au) else float("nan")
    q = A_B_OVER_A_C
    m_b = m_tot / (1.0 + q) if np.isfinite(m_tot) else float("nan")
    m_c = q * m_b if np.isfinite(m_b) else float("nan")

    lum_b = 10 ** (-0.4 * (M_BOL_B - 4.74))
    r_b = np.sqrt(lum_b) / (TEFF_B / TSUN) ** 2
    vol_b = (4.0 / 3.0) * np.pi * r_b**3
    mv_b = m_b * vol_b if np.isfinite(m_b) else float("nan")
    mv_sirius = SIRIUS_B["M_sun"] * ((4.0 / 3.0) * np.pi * SIRIUS_B["R_sun"] ** 3)
    ratio = mv_b / mv_sirius if np.isfinite(mv_b) and mv_sirius else float("nan")

    vol = add_absolute_g_mag(
        load_sample(analysis_paths("03-volume-limited-cmd").sample_parquet_path)
    )
    wd_vol = vol.loc[_wd_mask(vol.dropna(subset=["bp_rp", "absolute_g_mag"]))]

    identified = has_a and has_b and np.isfinite(plx)
    # Sensible WD mass scale for support.
    mass_ok = np.isfinite(m_b) and 0.2 <= m_b <= 1.4
    verdict = "support" if identified and mass_ok and np.isfinite(r_b) and r_b > 0 else "cut"

    fig, ax = plot_cmd(
        vol["bp_rp"],
        vol["absolute_g_mag"],
        gridsize=70,
        mincnt=2,
        xlim=(-0.5, 3.5),
        ylim=(-1, 16),
        title="40 Eri components on 100 pc CMD",
    )
    for lab, row, color in (
        ("A", primary, "C3"),
        ("B (WD)", b_row, "C0"),
        ("C", c_row, "C2"),
    ):
        if row is None:
            continue
        bp = float(row["bp_rp"]) if pd.notna(row["bp_rp"]) else float("nan")
        mg = float(row["absolute_g_mag"]) if pd.notna(row.get("absolute_g_mag", np.nan)) else float("nan")
        if not (np.isfinite(bp) and np.isfinite(mg)):
            continue
        ax.scatter(
            bp,
            mg,
            s=80,
            c=color,
            edgecolors="k",
            linewidths=0.6,
            zorder=5,
            label=f"{lab}: G={float(row['phot_g_mean_mag']):.2f}",
        )
    ax.legend(loc="lower left", fontsize=7)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_40eri_components.png", dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10.0, 4.2))
    axes[0].bar(
        ["40 Eri B", "Sirius B"],
        [m_b if np.isfinite(m_b) else 0.0, SIRIUS_B["M_sun"]],
        color=["C0", "0.6"],
        alpha=0.85,
    )
    axes[0].set_ylabel(r"$M/M_\odot$")
    axes[0].set_title("Dynamical / reference mass")
    axes[1].bar(
        ["40 Eri B", "Sirius B"],
        [r_b, SIRIUS_B["R_sun"]],
        color=["C0", "0.6"],
        alpha=0.85,
    )
    axes[1].set_ylabel(r"$R/R_\odot$")
    axes[1].set_title(r"Radius from $L$, $T_{\rm eff}$")
    fig.tight_layout()
    fig.savefig(paths.img_dir / "mass_radius_40eri.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    ax.bar(
        ["40 Eri B", "Sirius B"],
        [mv_b if np.isfinite(mv_b) else 0.0, mv_sirius],
        color=["C0", "0.6"],
        alpha=0.85,
    )
    ax.set_ylabel(r"$M\times V$ ($M_\odot\,R_\odot^3$)")
    ax.set_title("Mass–volume product (PS05 question)")
    if np.isfinite(ratio):
        ax.text(
            0.5,
            0.92,
            rf"$MV_B / MV_{{\rm Sirius\,B}} = {ratio:.2f}$",
            transform=ax.transAxes,
            ha="center",
        )
    fig.tight_layout()
    fig.savefig(paths.img_dir / "mass_volume_product.png", dpi=160)
    plt.close(fig)

    summary = {
        "analysis_id": "22-02-40eri-wd-mass-radius",
        "verdict": verdict,
        "n_cone": int(len(cone)),
        "has_A": has_a,
        "has_B": has_b,
        "has_C": has_c,
        "source_id_A": sid_a,
        "source_id_B": sid_b,
        "source_id_C": sid_c,
        "parallax_mas_system": plx,
        "distance_pc": dist_pc,
        "a_au": a_au,
        "M_tot_sun": m_tot,
        "M_B_sun": m_b,
        "M_C_sun": m_c,
        "L_B_sun": lum_b,
        "R_B_sun": r_b,
        "MV_B": mv_b,
        "MV_Sirius_B": mv_sirius,
        "MV_ratio_B_over_SiriusB": ratio,
        "n_volume_wd": int(len(wd_vol)),
        "note": "40 Eri B often lacks Gaia parallax; system π from A/C; a_AU=a''/(π_mas/1000)",
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "figures": [
            "cmd_40eri_components.png",
            "mass_radius_40eri.png",
            "mass_volume_product.png",
        ],
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
