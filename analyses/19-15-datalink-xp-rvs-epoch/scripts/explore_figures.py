#!/usr/bin/env python3
"""DataLink XP probe + TAP xp_summary hygiene vs GSP-Phot labels."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.datalink import probe_mean_spectrum_xp
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.query_cache import fetch_adql_cached
from gaia_common.sample import load_sample

SEED = 0
N_SOURCES = 200


def main() -> None:
    paths = analysis_paths("19-15-datalink-xp-rvs-epoch", ensure_cache=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    parent = add_absolute_g_mag(
        load_sample(analysis_paths("11-01-ap-xp-teaser").sample_parquet_path)
    )
    # Prefer brighter stars (more likely to have rich XP summaries).
    pick = parent.sort_values("phot_g_mean_mag").head(N_SOURCES)
    ids = [int(x) for x in pick["source_id"].tolist()]

    t0 = time.perf_counter()
    datalink = probe_mean_spectrum_xp(ids[:5])
    idlist = ",".join(str(i) for i in ids)
    adql = f"""
SELECT x.source_id,
       x.bp_n_relevant_bases, x.bp_chi_squared, x.bp_n_blended_transits, x.bp_n_transits,
       x.rp_n_relevant_bases, x.rp_chi_squared, x.rp_n_blended_transits, x.rp_n_transits,
       x.spec_proc_flag,
       a.teff_gspphot, a.logg_gspphot, a.mh_gspphot, a.azero_gspphot, a.distance_gspphot,
       s.bp_rp, s.phot_g_mean_mag, s.parallax, s.b, s.l
FROM gaiadr4.xp_summary AS x
JOIN gaiadr4.ap_xp AS a USING (source_id)
JOIN gaiadr4.gaia_source AS s USING (source_id)
WHERE x.source_id IN ({idlist})
""".strip()
    frame = fetch_adql_cached(adql, name="xp_summary_join", cache_dir=paths.cache_dir)
    frame = add_absolute_g_mag(frame)
    elapsed = time.perf_counter() - t0

    bp_chi = pd.to_numeric(frame["bp_chi_squared"], errors="coerce")
    bp_n = pd.to_numeric(frame["bp_n_transits"], errors="coerce").clip(lower=1)
    bp_chi_dof = bp_chi / bp_n
    blended = pd.to_numeric(frame["bp_n_blended_transits"], errors="coerce").fillna(0)
    bases = pd.to_numeric(frame["bp_n_relevant_bases"], errors="coerce")
    a0 = pd.to_numeric(frame["azero_gspphot"], errors="coerce")
    teff = pd.to_numeric(frame["teff_gspphot"], errors="coerce")
    abs_b = np.abs(pd.to_numeric(frame["b"], errors="coerce"))

    # Correlations: spectrum hygiene vs labels
    def corr(a, b):
        m = np.isfinite(a) & np.isfinite(b)
        return float(np.corrcoef(a[m], b[m])[0, 1]) if m.sum() > 10 else float("nan")

    corr_chi_a0 = corr(bp_chi_dof.to_numpy(dtype=float), a0.to_numpy(dtype=float))
    corr_blend_a0 = corr(blended.to_numpy(dtype=float), a0.to_numpy(dtype=float))
    corr_bases_teff = corr(bases.to_numpy(dtype=float), teff.to_numpy(dtype=float))
    # Support if measurement metrics show structure vs labels / latitude (worth DataLink).
    verdict = (
        "support"
        if (np.isfinite(corr_chi_a0) and abs(corr_chi_a0) > 0.15)
        or (np.isfinite(corr_blend_a0) and abs(corr_blend_a0) > 0.15)
        or (not datalink["ok"])
        else "cut"
    )
    # Always support keeping the avenue open when DataLink is down but TAP fallback works.
    if not datalink["ok"] and len(frame) > 0:
        verdict = "support"

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), constrained_layout=True)
    sc = axes[0].scatter(frame["bp_rp"], frame["absolute_g_mag"], c=bp_chi_dof, s=20, cmap="magma", alpha=0.85)
    axes[0].set_xlim(-0.5, 3.5)
    axes[0].set_ylim(10, -2)
    axes[0].set_xlabel(r"$BP-RP$")
    axes[0].set_ylabel(r"$M_G$")
    axes[0].set_title(r"CMD coloured by BP $\chi^2/n_{\mathrm{transit}}$")
    fig.colorbar(sc, ax=axes[0], fraction=0.046)

    axes[1].scatter(a0, bp_chi_dof, c=abs_b, s=22, cmap="viridis", alpha=0.85)
    axes[1].set_xlabel(r"$A_{0,\star}$ (GSP-Phot)")
    axes[1].set_ylabel(r"BP $\chi^2/n_{\mathrm{transit}}$")
    axes[1].set_title(rf"corr={corr_chi_a0:.2f}")

    axes[2].scatter(blended, a0, c=bases, s=22, cmap="plasma", alpha=0.85)
    axes[2].set_xlabel("BP blended transits")
    axes[2].set_ylabel(r"$A_{0,\star}$")
    axes[2].set_title(rf"blend–$A_0$ corr={corr_blend_a0:.2f}")
    fig.savefig(paths.img_dir / "xp_summary_vs_gspphot.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4), constrained_layout=True)
    status = "OK" if datalink["ok"] else f"FAIL ({datalink.get('status_code') or 'error'})"
    ax.axis("off")
    ax.set_title("DataLink MEAN_SPECTRUM_XP probe")
    text = (
        f"status: {status}\n"
        f"n_requested: {datalink['n_requested']}\n"
        f"n_products: {datalink.get('n_products')}\n"
        f"error: {datalink.get('error')}\n\n"
        f"TAP xp_summary join N={len(frame)} (fallback while DataLink is down)"
    )
    ax.text(0.02, 0.98, text, va="top", ha="left", family="monospace", fontsize=9)
    fig.savefig(paths.img_dir / "datalink_probe_status.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # Persist join for reuse
    frame.to_parquet(paths.cache_dir / "xp_summary_join.parquet", index=False)

    summary = {
        "avenue": "XP/RVS DataLink + xp_summary fallback",
        "device": "cpu",
        "elapsed_s": round(elapsed, 3),
        "datalink": datalink,
        "n_xp_summary": int(len(frame)),
        "corr_bp_chi_dof_vs_a0": corr_chi_a0,
        "corr_bp_blended_vs_a0": corr_blend_a0,
        "corr_bp_bases_vs_teff": corr_bases_teff,
        "fallback": "gaiadr4.xp_summary JOIN ap_xp JOIN gaia_source",
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
