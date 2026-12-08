#!/usr/bin/env python3
"""Build Phase-4 samples: extinction-corrected CMD (10-01) and GSP-Phot teaser (11-01).

10-01 is the field-parent subset with published ``ag``/``ebpminrp``; 11-01 is
every row inside a random HEALPix pixel sample of the ``ap_xp`` join.
Figures come from each analysis' ``scripts/01_*.py`` exporter.
"""

from __future__ import annotations

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths, cache_root
from gaia_common.query_cache import (
    ONE_PERCENT_SKY_FRACTION,
    fetch_selection,
    write_simple_manifest,
)
from gaia_common.sample import load_sample

_BASE_COLS = (
    "s.source_id, s.ra, s.dec, s.l, s.b,\n"
    "  s.parallax, s.parallax_error, s.parallax_over_error,\n"
    "  s.phot_g_mean_mag, s.bp_rp, s.ruwe"
)


def build_extcorr() -> None:
    analysis_id = "10-01-extinction-corrected-cmd"
    print(f"=== {analysis_id} ===", flush=True)
    paths = analysis_paths(analysis_id, ensure_cache=True)
    poc = analysis_paths("01-poc-hr-diagram")
    parent = load_sample(poc.sample_parquet_path)
    has_ext = parent["ag"].notna() & parent["ebpminrp"].notna()
    frame = add_absolute_g_mag(parent.loc[has_ext].reset_index(drop=True))
    frame["absolute_g_mag_corr"] = frame["absolute_g_mag"] - frame["ag"].astype(float)
    frame["bp_rp_corr"] = frame["bp_rp"] - frame["ebpminrp"].astype(float)
    frame.to_parquet(paths.sample_parquet_path, index=False)
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.sample_parquet_path,
        frame=frame,
        queries=[
            {
                "name": "field_parent_with_ag",
                "source": "01-poc-hr-diagram",
                "sampling_mode": "derived",
                "n_parent": int(len(parent)),
                "n_rows": int(len(frame)),
                "filter": "ag IS NOT NULL AND ebpminrp IS NOT NULL",
            }
        ],
        notes=(
            "Field parent rows that carry published gaia_source.ag and ebpminrp "
            "(catalogue extinction labels; not a verified azero_gspphot join)."
        ),
    )
    print(f"  n={len(frame)} of parent {len(parent)}", flush=True)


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
        sky_fraction=ONE_PERCENT_SKY_FRACTION,
        try_count=False,
        max_pixels_per_query=50,
    )
    frame = add_absolute_g_mag(fetched.frame)
    frame.to_parquet(paths.sample_parquet_path, index=False)
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.sample_parquet_path,
        frame=frame,
        queries=[fetched.meta("ap_xp_join")],
        notes=(
            "ap_xp GSP-Phot labels + distance joined to gaia_source; "
            f"shared {fetched.sample_fraction:.2%} level-{fetched.healpix_level} "
            f"sky cluster (K={fetched.n_pixels})."
        ),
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
