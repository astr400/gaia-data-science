#!/usr/bin/env python3
"""TOI-561 thick-disk / low-[M/H] host locus (no MESA ages)."""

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

# TOI-561 approximate ICRS (SIMBAD).
RA0, DEC0 = 148.1854, 6.2161
CONE_ARCSEC = 10.0
GIANT_MG_MAX = 4.0
COMPARISON_HOSTS = (
    ("TOI-561", 148.1854, 6.2161),
    # Additional known metal-poor / thick-disk-ish planet hosts (approx coords).
    ("Kapteyn's", 77.9171, -45.0207),  # not a TOI; kinematics foil
)


def _cone_adql(ra: float, dec: float, radius_arcsec: float) -> str:
    return f"""
SELECT source_id, ra, dec, parallax, pmra, pmdec, radial_velocity,
       phot_g_mean_mag, bp_rp, ruwe, b
FROM gaiadr4.gaia_source
WHERE 1=CONTAINS(
  POINT('ICRS', ra, dec),
  CIRCLE('ICRS', {ra}, {dec}, {radius_arcsec / 3600.0})
)
"""


def main() -> None:
    paths = analysis_paths("22-04-thick-disk-host-locus")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    paths.cache_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    t0 = time.perf_counter()

    host_hit = fetch_adql_cached(
        _cone_adql(RA0, DEC0, CONE_ARCSEC),
        cache_dir=paths.cache_dir,
        name="cone_toi561",
        prefer_sync=True,
    )
    host_hit = host_hit.dropna(subset=["parallax"])
    host_hit = host_hit.loc[host_hit["parallax"] > 0]
    host_sid = None
    host_row = None
    if len(host_hit):
        host_hit = host_hit.sort_values("phot_g_mean_mag")
        host_idx = host_hit.index[0]
        host_sid = int(host_hit.at[host_idx, "source_id"])
        host_row = host_hit.loc[host_idx].copy()
        host_row["source_id"] = host_sid

    spec = add_absolute_g_mag(
        load_sample(analysis_paths("12-01-ap-rvs-gspspec").sample_parquet_path)
    )
    parent = load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    kin_cols = [c for c in ("source_id", "pmra", "pmdec", "parallax", "b", "ruwe") if c in parent.columns]
    frame = spec.merge(parent[kin_cols], on="source_id", how="inner", suffixes=("", "_p"))
    if "parallax" not in frame.columns and "parallax_p" in frame.columns:
        frame["parallax"] = frame["parallax_p"]
    frame = add_absolute_g_mag(frame)
    frame = frame.dropna(subset=["mh_gspspec", "bp_rp", "absolute_g_mag", "pmra", "pmdec", "parallax"])
    frame = frame.loc[pd.to_numeric(frame["parallax"], errors="coerce") > 0].copy()
    frame["pm_tot"] = np.hypot(frame["pmra"], frame["pmdec"])
    frame["v_tan"] = 4.74 * frame["pm_tot"] / frame["parallax"]
    frame["abs_b"] = frame["b"].abs() if "b" in frame.columns else np.nan
    giants = frame.loc[frame["absolute_g_mag"] < GIANT_MG_MAX].copy()

    host_in_spec = None
    if host_row is not None and host_sid is not None:
        sid = host_sid
        match = frame.loc[frame["source_id"] == sid]
        if len(match):
            host_in_spec = match.iloc[0]
        else:
            # Join host kinematics with nearest Spec row by source_id miss → still report photometry.
            host_in_spec = None

    # If not in Spec join, try fetching ap_rvs for this source_id.
    if host_row is not None and host_sid is not None and host_in_spec is None:
        sid = host_sid
        ap = fetch_adql_cached(
            f"""
SELECT s.source_id, s.ra, s.dec, s.parallax, s.pmra, s.pmdec, s.radial_velocity,
       s.phot_g_mean_mag, s.bp_rp, s.b, r.mh_gspspec, r.teff_gspspec, r.logg_gspspec
FROM gaiadr4.gaia_source AS s
JOIN gaiadr4.ap_rvs AS r USING (source_id)
WHERE s.source_id = {sid}
""",
            cache_dir=paths.cache_dir,
            name="toi561_ap_rvs",
            prefer_sync=True,
        )
        if len(ap):
            ap = add_absolute_g_mag(ap)
            ap["pm_tot"] = np.hypot(ap["pmra"], ap["pmdec"])
            ap["v_tan"] = 4.74 * ap["pm_tot"] / ap["parallax"]
            ap["abs_b"] = ap["b"].abs()
            host_in_spec = ap.iloc[0]

    recovered = host_row is not None
    has_mh = host_in_spec is not None and pd.notna(host_in_spec.get("mh_gspspec", np.nan))
    if has_mh:
        mh_host = float(host_in_spec["mh_gspspec"])
        vt_host = float(host_in_spec["v_tan"]) if pd.notna(host_in_spec.get("v_tan", np.nan)) else float("nan")
        med_mh = float(giants["mh_gspspec"].median())
        med_vt = float(giants["v_tan"].median())
        low_mh = mh_host <= med_mh
        high_vt = np.isfinite(vt_host) and vt_host >= med_vt
        soft_thick = low_mh or high_vt
    else:
        mh_host = vt_host = med_mh = med_vt = float("nan")
        low_mh = high_vt = soft_thick = False

    verdict = "support" if recovered and has_mh and soft_thick else "cut"

    # CMD giants + host
    fig, ax = plot_cmd(
        giants["bp_rp"],
        giants["absolute_g_mag"],
        gridsize=70,
        mincnt=2,
        xlim=(-0.3, 3.2),
        ylim=(-4, 6),
        title=rf"GSP-Spec giants + TOI-561 ($N={len(giants):,}$)",
    )
    if host_in_spec is not None and pd.notna(host_in_spec.get("bp_rp", np.nan)):
        ax.scatter(
            float(host_in_spec["bp_rp"]),
            float(host_in_spec["absolute_g_mag"]),
            s=90,
            c="C3",
            edgecolors="k",
            zorder=5,
            label="TOI-561",
        )
        ax.legend(loc="lower left", fontsize=8)
    elif host_row is not None:
        hr = add_absolute_g_mag(pd.DataFrame([host_row]))
        ax.scatter(
            float(hr.iloc[0]["bp_rp"]),
            float(hr.iloc[0]["absolute_g_mag"]),
            s=90,
            c="C3",
            edgecolors="k",
            zorder=5,
            label="TOI-561 (phot only)",
        )
        ax.legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_toi561_on_giants.png", dpi=160)
    plt.close(fig)

    # [M/H] vs v_tan
    fig, ax = plt.subplots(figsize=(7.2, 5.0))
    ax.scatter(
        giants["mh_gspspec"],
        giants["v_tan"].clip(0, 400),
        s=3,
        c="0.7",
        alpha=0.25,
        label="Spec giants",
    )
    if has_mh:
        ax.scatter([mh_host], [vt_host], s=90, c="C3", edgecolors="k", zorder=5, label="TOI-561")
        ax.axvline(med_mh, color="k", ls="--", lw=0.8, label=rf"median [M/H]={med_mh:.2f}")
        ax.axhline(med_vt, color="0.3", ls=":", lw=0.8, label=rf"median $v_t$={med_vt:.0f}")
    ax.set_xlabel(r"[M/H]$_{\rm GSP-Spec}$")
    ax.set_ylabel(r"$v_{\rm tan}$ (km s$^{-1}$)")
    ax.set_title("TOI-561 in Spec chemo-kinematic plane")
    ax.legend(fontsize=7, loc="upper right")
    fig.tight_layout()
    fig.savefig(paths.img_dir / "mh_vs_vtan_toi561.png", dpi=160)
    plt.close(fig)

    # Percentile bars
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    if has_mh:
        mh_pct = float((giants["mh_gspspec"] <= mh_host).mean() * 100)
        vt_pct = float((giants["v_tan"] <= vt_host).mean() * 100) if np.isfinite(vt_host) else float("nan")
        ax.bar(["[M/H] CDF%", "v_tan CDF%"], [mh_pct, vt_pct], color=["C0", "C3"], alpha=0.85)
        ax.axhline(50, color="k", ls="--", lw=0.8)
        ax.set_ylim(0, 100)
        ax.set_ylabel("Percentile among Spec giants")
        ax.set_title("TOI-561 relative placement")
    else:
        mh_pct = vt_pct = float("nan")
        ax.text(0.5, 0.5, "No Spec [M/H] for TOI-561", ha="center", transform=ax.transAxes)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "toi561_percentiles.png", dpi=160)
    plt.close(fig)

    summary = {
        "analysis_id": "22-04-thick-disk-host-locus",
        "verdict": verdict,
        "recovered": recovered,
        "source_id": host_sid if recovered else None,
        "has_mh_gspspec": has_mh,
        "mh_gspspec": mh_host,
        "v_tan_kms": vt_host,
        "median_mh_giants": med_mh,
        "median_vtan_giants": med_vt,
        "mh_percentile": mh_pct if has_mh else None,
        "vtan_percentile": vt_pct if has_mh else None,
        "low_mh_vs_median": low_mh,
        "high_vtan_vs_median": high_vt,
        "n_spec_giants": int(len(giants)),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "figures": [
            "cmd_toi561_on_giants.png",
            "mh_vs_vtan_toi561.png",
            "toi561_percentiles.png",
        ],
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
