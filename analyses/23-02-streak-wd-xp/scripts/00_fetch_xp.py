#!/usr/bin/env python3
"""Fetch XP mean spectra for the 23-01 Kiel streak and comparison groups.

Groups (all from the 23-01 sample; definitions match 23-01):

- ``streak_wd``   CMD white dwarfs inside the Kiel streak (GSP-Phot ~6500 K, log g ~1.1)
- ``hot_wd``      CMD white dwarfs with BP-RP < 0.7 that GSP-Phot did not put in the streak
- ``cool_wd``     CMD white dwarfs with 0.7 <= BP-RP < 1.0 outside the streak
- ``ms_6500``     main-sequence control: the stars GSP-Phot says the streak resembles
                  (6400-6600 K, log g 4.0-4.4, A0 <= 0.3), 400 drawn at random

Writes ``groups.parquet`` and ``xp_coefficients.parquet`` to the 23-02 cache.
Run on the compute host; DataLink batches are cached and resume on rerun.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from gaia_common.datalink import fetch_mean_spectra_xp
from gaia_common.paths import analysis_paths
from gaia_common.sample import load_sample

ANALYSIS_ID = "23-02-streak-wd-xp"
SOURCE_ID = "23-01-kiel-gspphot-artefacts"

STREAK = {"teff": (6000.0, 7200.0), "logg": (0.8, 1.5)}
WD_MG_MIN, WD_BPRP_MAX = 10.0, 1.0
HOT_WD_BPRP_MAX = 0.7
# Spectral template of "what GSP-Phot thinks the streak is". Not magnitude-matched: no
# 6500 K dwarf fainter than G~17 passes the parallax cut in this sample.
CONTROL = {"teff": (6400.0, 6600.0), "logg": (4.0, 4.4), "a0_max": 0.3, "poe_min": 10.0,
           "g_range": (13.0, 19.0), "n": 400, "seed": 20261221}

KEEP = ["source_id", "ra", "dec", "l", "b", "parallax", "parallax_over_error", "phot_g_mean_mag",
        "bp_rp", "ruwe", "absolute_g_mag", "libname_gspphot", "teff_gspphot", "logg_gspphot",
        "mh_gspphot", "azero_gspphot", "distance_gspphot", "logposterior_gspphot", "loglikelihood_gspphot"]


def build_groups(df: pd.DataFrame) -> pd.DataFrame:
    streak = df["teff_gspphot"].between(*STREAK["teff"]) & df["logg_gspphot"].between(*STREAK["logg"])
    wd = (df["absolute_g_mag"] > WD_MG_MIN) & (df["bp_rp"] < WD_BPRP_MAX)
    control_pool = df[
        df["teff_gspphot"].between(*CONTROL["teff"])
        & df["logg_gspphot"].between(*CONTROL["logg"])
        & (df["azero_gspphot"] <= CONTROL["a0_max"])
        & (df["parallax_over_error"] >= CONTROL["poe_min"])
        & df["phot_g_mean_mag"].between(*CONTROL["g_range"])
    ]
    control = control_pool.sample(n=min(CONTROL["n"], len(control_pool)), random_state=CONTROL["seed"])
    groups = [
        df[streak & wd].assign(group="streak_wd"),
        df[wd & ~streak & (df["bp_rp"] < HOT_WD_BPRP_MAX)].assign(group="hot_wd"),
        df[wd & ~streak & (df["bp_rp"] >= HOT_WD_BPRP_MAX)].assign(group="cool_wd"),
        control.assign(group="ms_6500"),
    ]
    out = pd.concat(groups, ignore_index=True)
    # Interleave groups in proportion to their size (random order within each), so a
    # partial download is balanced across groups rather than all streak first.
    rng = np.random.default_rng(CONTROL["seed"])
    out["_key"] = rng.random(len(out))
    out["_order"] = out.groupby("group")["_key"].rank(pct=True)
    out = out.sort_values("_order", kind="stable").reset_index(drop=True)
    return out[KEEP + ["group"]]


def main() -> None:
    paths = analysis_paths(ANALYSIS_ID, ensure_cache=True)
    df = load_sample(analysis_paths(SOURCE_ID).sample_parquet_path).reset_index(drop=True)
    df["libname_gspphot"] = df["libname_gspphot"].astype(str).str.strip()
    groups = build_groups(df)
    groups.to_parquet(paths.cache_dir / "groups.parquet", index=False)
    print(groups["group"].value_counts().to_string(), flush=True)

    # The archive closes connections after ~9 min; at ~23 s/source (degraded archive,
    # Dec 2026) 50-source batches never finish, so request 10 at a time.
    xp = fetch_mean_spectra_xp(groups["source_id"].tolist(), cache_dir=paths.cache_dir, name="xp",
                               batch_size=10)
    xp.to_parquet(paths.cache_dir / "xp_coefficients.parquet", index=False)
    have = groups["source_id"].isin(xp["source_id"])
    by_group = groups.assign(has_xp=have).groupby("group")["has_xp"].agg(["size", "sum"])
    print(by_group.to_string(), flush=True)

    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "source_sample": SOURCE_ID,
        "groups": {g: {"n": int(r["size"]), "n_with_xp": int(r["sum"])} for g, r in by_group.iterrows()},
        "definitions": {"streak": STREAK, "wd_mg_min": WD_MG_MIN, "wd_bprp_max": WD_BPRP_MAX,
                        "hot_wd_bprp_max": HOT_WD_BPRP_MAX, "control": CONTROL},
        "retrieval": "DataLink MEAN_SPECTRUM_XP, Gaia DR4, DATAMODEL_STANDARD",
        "n_xp": int(len(xp)),
        "credits": (
            "This work has made use of data from the European Space Agency (ESA) mission Gaia "
            "(https://www.cosmos.esa.int/gaia), processed by the Gaia Data Processing and Analysis "
            "Consortium (DPAC)."
        ),
    }
    paths.manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"xp spectra: {len(xp):,} of {len(groups):,}", flush=True)


if __name__ == "__main__":
    main()
