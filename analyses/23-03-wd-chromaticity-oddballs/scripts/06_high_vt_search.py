#!/usr/bin/env python3
"""White dwarfs with v_tan > 200 km/s in the cached samples -> high_vt_wd_candidates.csv.

No archive queries. Reads whatever Parquet tables the cache holds, so a different
cache gives a different candidate list.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import astropy.units as u
import numpy as np
import pandas as pd
from astropy.coordinates import SkyCoord
from high_vt_common import VT_MIN, load_white_dwarfs

from gaia_common.paths import analysis_paths

EXTRA = ("ra", "dec", "l", "b", "radial_velocity", "radial_velocity_error",
         "phot_bp_mean_mag", "phot_bp_mean_flux", "phot_rp_mean_flux",
         "phot_g_mean_flux", "phot_bp_n_obs")
SOLAR_UVW = np.array([11.1, 12.24, 7.25])[:, None]  # km/s


def lsr_tangential_speed(frame: pd.DataFrame) -> np.ndarray:
    """v_tan after adding back the Sun's peculiar motion, projected on the sky."""
    c = SkyCoord(frame["ra"].to_numpy() * u.deg, frame["dec"].to_numpy() * u.deg,
                 distance=frame["d"].to_numpy() * u.pc,
                 pm_ra_cosdec=frame["pmra"].to_numpy() * u.mas / u.yr,
                 pm_dec=frame["pmdec"].to_numpy() * u.mas / u.yr,
                 radial_velocity=0 * u.km / u.s).galactic
    pos = c.cartesian.xyz.value
    unit = pos / np.linalg.norm(pos, axis=0)
    vel = c.velocity.d_xyz.to_value(u.km / u.s) + SOLAR_UVW
    vel -= unit * (vel * unit).sum(0)
    return np.linalg.norm(vel, axis=0)


def main() -> None:
    cache = analysis_paths("23-03-wd-chromaticity-oddballs").cache_dir
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=cache)
    out = parser.parse_args().out

    wd = load_white_dwarfs(EXTRA)
    fast = wd[wd["vt"] > VT_MIN].copy()
    fast["d"] = 1000 / fast["parallax"]
    fast["vt_lsr"] = lsr_tangential_speed(fast)
    volume = pd.read_parquet(cache / "volume.parquet", columns=["source_id", "c_star_sigma"])
    fast["c_star_sigma"] = volume.drop_duplicates("source_id").set_index("source_id")["c_star_sigma"].reindex(fast.index)
    xp = pd.read_parquet(cache / "xp_coefficients.parquet", columns=["source_id"])["source_id"]
    fast["has_xp"] = fast.index.isin(xp)
    fast.sort_values("vt", ascending=False).to_csv(out / "high_vt_wd_candidates.csv")
    print(f"{len(wd):,} white dwarfs, {len(fast)} with v_tan > {VT_MIN:.0f} km/s")


if __name__ == "__main__":
    main()
