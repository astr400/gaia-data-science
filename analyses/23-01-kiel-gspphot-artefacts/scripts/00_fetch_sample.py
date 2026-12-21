#!/usr/bin/env python3
"""Fetch the GSP-Phot diagnostic sample for 23-01 (run on the compute host).

Same selection and 1% level-8 HEALPix footprint as ``11-01-ap-xp-teaser``, plus
the columns needed to audit the Kiel diagram: best library, 16/84% posterior
bounds, MCMC diagnostics, and the GSP-Phot absolute magnitude / extinction.
Batches are cached per request, so a rerun resumes where it stopped.
"""

from __future__ import annotations

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths, cache_root
from gaia_common.query_cache import (
    ONE_PERCENT_SKY_FRACTION,
    fetch_selection,
    write_simple_manifest,
)

ANALYSIS_ID = "23-01-kiel-gspphot-artefacts"

SELECT = """s.source_id, s.ra, s.dec, s.l, s.b,
  s.parallax, s.parallax_error, s.parallax_over_error,
  s.phot_g_mean_mag, s.bp_rp, s.ruwe,
  x.libname_gspphot,
  x.teff_gspphot, x.teff_gspphot_lower, x.teff_gspphot_upper,
  x.logg_gspphot, x.logg_gspphot_lower, x.logg_gspphot_upper,
  x.mh_gspphot, x.mh_gspphot_lower, x.mh_gspphot_upper,
  x.distance_gspphot, x.azero_gspphot, x.ag_gspphot, x.ebpminrp_gspphot,
  x.absmag_g_gspphot, x.mass_gspphot, x.age_gspphot, x.radius_gspphot,
  x.mcmcaccept_gspphot, x.logposterior_gspphot, x.loglikelihood_gspphot,
  x.logpost_spread_gspphot"""

# Identical to the 11-01 selection so the two samples can be compared row for row.
FROM_WHERE = """FROM gaiadr4.gaia_source AS s
JOIN gaiadr4.ap_xp AS x USING (source_id)
WHERE s.parallax_over_error >= 5
  AND s.parallax > 0
  AND s.bp_rp IS NOT NULL
  AND s.phot_g_mean_mag IS NOT NULL
  AND x.teff_gspphot IS NOT NULL
  AND x.logg_gspphot IS NOT NULL
  AND x.mh_gspphot IS NOT NULL
  AND x.distance_gspphot IS NOT NULL"""


def main() -> None:
    print(f"cache_root={cache_root()}", flush=True)
    paths = analysis_paths(ANALYSIS_ID, ensure_cache=True)
    fetched = fetch_selection(
        SELECT,
        FROM_WHERE,
        name="kiel_diag",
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
        queries=[fetched.meta("kiel_diag")],
        notes=(
            "ap_xp GSP-Phot labels + library, posterior bounds and MCMC diagnostics "
            "joined to gaia_source; same selection as 11-01; shared "
            f"{fetched.sample_fraction:.2%} level-{fetched.healpix_level} sky cluster "
            f"(K={fetched.n_pixels})."
        ),
        table="gaiadr4.ap_xp⋈gaia_source",
    )
    print(f"n={len(frame):,} total≈{fetched.n_total}", flush=True)


if __name__ == "__main__":
    main()
