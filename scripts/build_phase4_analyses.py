#!/usr/bin/env python3
"""Build Phase-4 samples: extinction-corrected CMD (10-01) and GSP-Phot teaser (11-01).

Both are every row inside a ``random_index`` window of the stated selection.
Figures come from each analysis' ``scripts/01_*.py`` exporter.
"""

from __future__ import annotations

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths, cache_root
from gaia_common.query_cache import fetch_selection, write_simple_manifest

_BASE_COLS = (
    "s.source_id, s.ra, s.dec, s.l, s.b,\n"
    "  s.parallax, s.parallax_error, s.parallax_over_error,\n"
    "  s.phot_g_mean_mag, s.bp_rp, s.ruwe"
)


def build_extcorr() -> None:
    analysis_id = "10-01-extinction-corrected-cmd"
    print(f"=== {analysis_id} ===", flush=True)
    paths = analysis_paths(analysis_id, ensure_cache=True)
    fetched = fetch_selection(
        f"{_BASE_COLS},\n  s.ag, s.ebpminrp",
        """
FROM gaiadr4.gaia_source AS s
WHERE s.parallax_over_error >= 10
  AND s.parallax > 0
  AND s.bp_rp IS NOT NULL
  AND s.phot_g_mean_mag IS NOT NULL
  AND s.phot_bp_mean_flux_over_error > 10
  AND s.phot_rp_mean_flux_over_error > 10
  AND s.ag IS NOT NULL
  AND s.ebpminrp IS NOT NULL
""".strip(),
        name="gaia_source_ag_ebpminrp",
        cache_dir=paths.cache_dir,
        target_n=12_000,
        try_count=False,
        probe_fraction=0.0005,
    )
    frame = add_absolute_g_mag(fetched.frame)
    frame["absolute_g_mag_corr"] = frame["absolute_g_mag"] - frame["ag"].astype(float)
    frame["bp_rp_corr"] = frame["bp_rp"] - frame["ebpminrp"].astype(float)
    frame.to_parquet(paths.sample_parquet_path, index=False)
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.sample_parquet_path,
        frame=frame,
        queries=[fetched.meta("gaia_source_ag_ebpminrp")],
        notes="Baseline quality + published ag/ebpminrp; every row in a random_index window.",
    )
    print(f"  n={len(frame)} total≈{fetched.n_total}", flush=True)


def build_apxp() -> None:
    analysis_id = "11-01-ap-xp-teaser"
    print(f"=== {analysis_id} ===", flush=True)
    paths = analysis_paths(analysis_id, ensure_cache=True)
    fetched = fetch_selection(
        f"{_BASE_COLS},\n"
        "  x.teff_gspphot, x.logg_gspphot, x.mh_gspphot, x.distance_gspphot, x.azero_gspphot",
        """
FROM gaiadr4.gaia_source AS s
JOIN gaiadr4.ap_xp AS x USING (source_id)
WHERE s.parallax_over_error >= 5
  AND s.parallax > 0
  AND s.bp_rp IS NOT NULL
  AND s.phot_g_mean_mag IS NOT NULL
  AND x.teff_gspphot IS NOT NULL
  AND x.logg_gspphot IS NOT NULL
  AND x.mh_gspphot IS NOT NULL
  AND x.distance_gspphot IS NOT NULL
""".strip(),
        name="ap_xp_join",
        cache_dir=paths.cache_dir,
        target_n=5_000,
        try_count=False,
        probe_fraction=0.0005,
    )
    frame = add_absolute_g_mag(fetched.frame)
    frame.to_parquet(paths.sample_parquet_path, index=False)
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.sample_parquet_path,
        frame=frame,
        queries=[fetched.meta("ap_xp_join")],
        notes="ap_xp GSP-Phot labels + distance joined to gaia_source; random_index window.",
        table="gaiadr4.ap_xp⋈gaia_source",
    )
    print(f"  n={len(frame)} total≈{fetched.n_total}", flush=True)


def main() -> None:
    print(f"cache_root={cache_root()}", flush=True)
    build_extcorr()
    build_apxp()
    print("DONE phase4", flush=True)


if __name__ == "__main__":
    main()
