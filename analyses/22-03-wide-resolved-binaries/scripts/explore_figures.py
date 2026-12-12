#!/usr/bin/env python3
"""Wide CPM pairs in 100 pc vs RUWE / NSS unresolved channels."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

RUWE_CUT = 1.4
# Angular separation window (arcsec) and relative astrometric tolerances.
SEP_MIN_AS = 1.0
SEP_MAX_AS = 60.0
DPLX_MAX = 0.5  # mas
DPM_MAX = 2.0  # mas/yr
CANDIDATE_TYPES = ("Orbital", "AstroSpectroSB1", "SB1")
SIG_MIN = 5.0


def _find_cpm_pairs(frame: pd.DataFrame) -> pd.DataFrame:
    """Brute KDTree on tangent plane for a local volume sample."""
    # Approximate local projection: Δα cos δ, Δδ in arcsec.
    ra = np.deg2rad(frame["ra"].to_numpy())
    dec = np.deg2rad(frame["dec"].to_numpy())
    # Use a rough mean-dec projection per star for neighbour search in degrees,
    # then convert matches to arcsec.
    x = np.rad2deg(ra) * np.cos(dec)
    y = np.rad2deg(dec)
    xy = np.column_stack([x, y])
    tree = cKDTree(xy)
    # Query radius in degrees corresponding to SEP_MAX_AS.
    r_deg = SEP_MAX_AS / 3600.0
    pairs = tree.query_pairs(r=r_deg, output_type="ndarray")
    if len(pairs) == 0:
        return pd.DataFrame()

    i0 = pairs[:, 0]
    i1 = pairs[:, 1]
    # True angular separation (approx).
    dra = (frame["ra"].to_numpy()[i1] - frame["ra"].to_numpy()[i0]) * np.cos(
        0.5 * (dec[i0] + dec[i1])
    )
    ddec = frame["dec"].to_numpy()[i1] - frame["dec"].to_numpy()[i0]
    sep_as = np.hypot(dra, ddec) * 3600.0
    dplx = np.abs(frame["parallax"].to_numpy()[i1] - frame["parallax"].to_numpy()[i0])
    dpm = np.hypot(
        frame["pmra"].to_numpy()[i1] - frame["pmra"].to_numpy()[i0],
        frame["pmdec"].to_numpy()[i1] - frame["pmdec"].to_numpy()[i0],
    )
    keep = (sep_as >= SEP_MIN_AS) & (sep_as <= SEP_MAX_AS) & (dplx <= DPLX_MAX) & (dpm <= DPM_MAX)
    i0, i1 = i0[keep], i1[keep]
    sep_as, dplx, dpm = sep_as[keep], dplx[keep], dpm[keep]
    if len(i0) == 0:
        return pd.DataFrame()

    # Primary = brighter G.
    g = frame["phot_g_mean_mag"].to_numpy()
    prim = np.where(g[i0] <= g[i1], i0, i1)
    sec = np.where(g[i0] <= g[i1], i1, i0)
    out = pd.DataFrame(
        {
            "source_id_1": frame["source_id"].to_numpy()[prim],
            "source_id_2": frame["source_id"].to_numpy()[sec],
            "sep_arcsec": sep_as,
            "dplx_mas": dplx,
            "dpm_mas_yr": dpm,
            "ruwe_1": pd.to_numeric(frame["ruwe"], errors="coerce").to_numpy()[prim],
            "ruwe_2": pd.to_numeric(frame["ruwe"], errors="coerce").to_numpy()[sec],
            "bp_rp_1": frame["bp_rp"].to_numpy()[prim],
            "absolute_g_mag_1": frame["absolute_g_mag"].to_numpy()[prim],
            "bp_rp_2": frame["bp_rp"].to_numpy()[sec],
            "absolute_g_mag_2": frame["absolute_g_mag"].to_numpy()[sec],
        }
    )
    return out


def main() -> None:
    paths = analysis_paths("22-03-wide-resolved-binaries")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    t0 = time.perf_counter()

    vol = add_absolute_g_mag(
        load_sample(analysis_paths("03-volume-limited-cmd").sample_parquet_path)
    )
    vol = vol.dropna(subset=["ra", "dec", "parallax", "pmra", "pmdec", "phot_g_mean_mag", "bp_rp"])
    vol = vol.loc[vol["parallax"] > 0].copy()

    pairs = _find_cpm_pairs(vol)
    n_cpm = int(len(pairs))
    ruwe1 = pd.to_numeric(pairs["ruwe_1"], errors="coerce") if n_cpm else pd.Series(dtype=float)
    frac_cpm_hi = float((ruwe1 > RUWE_CUT).mean()) if n_cpm else float("nan")

    parent_ruwe = pd.to_numeric(vol["ruwe"], errors="coerce")
    frac_vol_hi = float((parent_ruwe > RUWE_CUT).mean())

    nss = pd.read_parquet(
        analysis_paths("16-01-nss-solution-census").cache_dir / "nss_all_types.parquet"
    )
    nss_vol = nss.loc[nss["source_id"].isin(vol["source_id"])].copy()
    pool = nss_vol.loc[nss_vol["solution_type"].isin(CANDIDATE_TYPES)].copy()
    if "significance" in pool.columns:
        pool = pool.loc[pd.to_numeric(pool["significance"], errors="coerce") >= SIG_MIN]
    n_nss = int(len(pool))
    nss_ruwe = pd.to_numeric(pool["ruwe"], errors="coerce") if n_nss else pd.Series(dtype=float)
    # Unresolved-channel rate: fraction of NSS candidates with RUWE>1.4 among those with finite RUWE,
    # else use overall finite fraction of hi-RUWE in volume NSS join.
    finite = np.isfinite(nss_ruwe)
    frac_nss_hi = float((nss_ruwe[finite] > RUWE_CUT).mean()) if finite.any() else float("nan")
    if not np.isfinite(frac_nss_hi):
        frac_nss_hi = float((pd.to_numeric(nss_vol["ruwe"], errors="coerce") > RUWE_CUT).mean())

    diverge = (
        n_cpm >= 200
        and np.isfinite(frac_cpm_hi)
        and (
            (np.isfinite(frac_nss_hi) and frac_cpm_hi <= 0.5 * frac_nss_hi)
            or (frac_cpm_hi <= 0.75 * frac_vol_hi)
        )
    )
    verdict = "support" if diverge else "cut"

    # Separation histogram
    fig, ax = plt.subplots(figsize=(7.0, 4.4))
    if n_cpm:
        ax.hist(pairs["sep_arcsec"], bins=30, color="C0", alpha=0.85)
    ax.set_xlabel("Angular separation (arcsec)")
    ax.set_ylabel("CPM pairs")
    ax.set_title(rf"Volume CPM pairs ($N={n_cpm:,}$)")
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cpm_separation_hist.png", dpi=160)
    plt.close(fig)

    # Channel RUWE rates
    fig, ax = plt.subplots(figsize=(7.0, 4.4))
    labels = ["volume", "CPM primary", "NSS∩volume cand"]
    vals = [frac_vol_hi, frac_cpm_hi, frac_nss_hi]
    ax.bar(range(3), vals, color=["0.6", "C0", "C3"], alpha=0.85)
    ax.set_xticks(range(3))
    ax.set_xticklabels(labels, rotation=15, ha="right")
    ax.set_ylabel(rf"Fraction RUWE$>{RUWE_CUT}$")
    ax.set_title("Resolved CPM vs unresolved RUWE channel")
    for i, v in enumerate(vals):
        if np.isfinite(v):
            ax.text(i, v, f"{v:.3f}", ha="center", va="bottom", fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "channel_ruwe_rates.png", dpi=160)
    plt.close(fig)

    # CMD with CPM primaries
    fig, ax = plot_cmd(
        vol["bp_rp"],
        vol["absolute_g_mag"],
        gridsize=70,
        mincnt=2,
        xlim=(-0.5, 3.5),
        ylim=(-1, 16),
        title="CPM primaries on 100 pc CMD",
    )
    if n_cpm:
        ax.scatter(
            pairs["bp_rp_1"],
            pairs["absolute_g_mag_1"],
            s=8,
            c="C3",
            alpha=0.45,
            label=f"CPM primary (N={n_cpm:,})",
            zorder=3,
        )
        ax.legend(loc="lower left", fontsize=7)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_cpm_primaries.png", dpi=160)
    plt.close(fig)

    summary = {
        "analysis_id": "22-03-wide-resolved-binaries",
        "verdict": verdict,
        "n_volume": int(len(vol)),
        "n_cpm_pairs": n_cpm,
        "sep_min_as": SEP_MIN_AS,
        "sep_max_as": SEP_MAX_AS,
        "dplx_max_mas": DPLX_MAX,
        "dpm_max_mas_yr": DPM_MAX,
        "frac_ruwe_gt_1p4_volume": frac_vol_hi,
        "frac_ruwe_gt_1p4_cpm_primary": frac_cpm_hi,
        "n_nss_volume_candidates": n_nss,
        "frac_ruwe_gt_1p4_nss_cand": frac_nss_hi,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "figures": [
            "cpm_separation_hist.png",
            "channel_ruwe_rates.png",
            "cmd_cpm_primaries.png",
        ],
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
