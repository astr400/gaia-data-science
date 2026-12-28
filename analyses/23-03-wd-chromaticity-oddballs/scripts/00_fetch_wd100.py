#!/usr/bin/env python3
"""Fetch the 100 pc white-dwarf volume, the Hollands+26 reference stars, and their XP spectra.

Stages (each cached under ``{GAIA_DS_CACHE_ROOT}/23-03-wd-chromaticity-oddballs/``;
a rerun resumes):

1. ``volume`` - complete selection from ``gaiadr4.gaia_source``: parallax > 10 mas,
   parallax/error >= 10, and either
   - ``blue``: BP-RP < 1.5, M_G > 10; or
   - ``red``: 1.5 <= BP-RP < 2.5, M_G > 10 + 3 (BP-RP - 1), M_G < 18. This keeps Na- and
     C2-dominated white dwarfs, which are red in BP-RP (the green star WD J1330+6435 has
     BP-RP = 1.55; WD J2356-2054 has 1.94), and leaves out M dwarfs.
   Each slice is run per level-0 HEALPix pixel (source_id range); pixels the archive
   aborts are split into their 4 children. -> ``volume.parquet``
2. ``refs`` - cone-match the 238 stars of Hollands, Gaensicke, Tremblay & Koester (2026,
   arXiv:2610.18966) Tables 3-6 (``hollands26_chromaticity.csv``: published CIE x, y and
   CCT) to DR4. WD J names are Gaia positions at epoch 2000.0, so DR4 positions are moved
   to 2000.0 before matching. -> ``refs_matched.parquet``
3. ``xp`` - XP mean-spectrum coefficients (DataLink) for volume stars that pass the
   astrometric cut (``XP_CUT``) plus every matched reference star. -> ``xp_coefficients.parquet``

Run on the compute host:  uv run python scripts/00_fetch_wd100.py [volume|refs|xp|all]
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from gaia_common.datalink import fetch_mean_spectra_xp
from gaia_common.paths import analysis_paths
from gaia_common.tap import run_adql

ANALYSIS_ID = "23-03-wd-chromaticity-oddballs"
HERE = Path(__file__).resolve().parent
REFS_CSV = HERE / "hollands26_chromaticity.csv"

VOLUME = {"parallax_min": 10.0, "poe_min": 10.0, "bprp_max": 1.5, "mg_min": 10.0}
COLUMNS = """source_id, ra, dec, ref_epoch, l, b, parallax, parallax_error, parallax_over_error,
  pmra, pmdec, phot_g_mean_mag, phot_bp_mean_mag, phot_rp_mean_mag,
  phot_g_mean_flux, phot_bp_mean_flux, phot_rp_mean_flux, phot_bp_n_obs, phot_rp_n_obs,
  bp_rp, ruwe, ipd_frac_multi_peak, ipd_frac_odd_win, blended, phot_variable_flag,
  classprob_dsc_combmod_star, teff, logg, distance_gspphot"""
WHERE = f"""parallax > {VOLUME['parallax_min']} AND parallax_over_error >= {VOLUME['poe_min']}
  AND bp_rp < {VOLUME['bprp_max']}
  AND parallax > POWER(10, ({VOLUME['mg_min']} + 10 - phot_g_mean_mag) / 5)"""
# M_G cuts are written without LOG10: the archive evaluates LOG10 before the parallax cut,
# so zero or negative parallaxes would raise an error.
RED = {"bprp": (1.5, 2.5), "mg_at_bprp1": 10.0, "slope": 3.0, "mg_max": 18.0}
WHERE_RED = f"""parallax > {VOLUME['parallax_min']} AND parallax_over_error >= {VOLUME['poe_min']}
  AND bp_rp >= {RED['bprp'][0]} AND bp_rp < {RED['bprp'][1]}
  AND parallax > POWER(10, ({RED['mg_at_bprp1']} + {RED['slope']} * (bp_rp - 1) + 10 - phot_g_mean_mag) / 5)
  AND parallax < POWER(10, ({RED['mg_max']} + 10 - phot_g_mean_mag) / 5)"""
SLICES = {"blue": ("volume_chunks", WHERE), "red": ("volume_chunks_red", WHERE_RED)}
ROW_LIMIT = 50000  # archive default row cap; a chunk this size would be silently truncated
LEVEL0_SPAN = 2**59  # source_id range of one level-0 HEALPix pixel (2^35 * 4^12)

REF_EPOCH_NAMES = 2000.0  # WD J names: Gaia positions propagated to epoch 2000 (checked: median 0.05")
REF_CONE_ARCSEC = 90.0  # ~5"/yr over 2000->2017.5 for high-PM 20 pc stars
REF_MATCH_ARCSEC = 1.0

# XP fetch cut, set after inspecting the volume CMD (2026-12-22). Most of the 70k blue-slice
# rows are a faint (G ~ 19.5-21) spurious-parallax plume at M_G 17-26 with high RUWE and
# multi-peak IPD. RUWE < 1.4, ipd_frac_multi_peak <= 2, M_G < 18 removes it and keeps 164 of
# the 172 reference stars in the slice. The DR3 C* correction (Riello+21) is off in DR4
# (clean bright white dwarfs sit at C*/sigma ~ +3), so C* is a review flag, not a cut.
XP_CUT = {"ruwe_max": 1.4, "ipd_frac_multi_peak_max": 2, "mg_max": 18.0}

CREDIT = ("This work has made use of data from the European Space Agency (ESA) mission Gaia "
          "(https://www.cosmos.esa.int/gaia), processed by the Gaia Data Processing and Analysis "
          "Consortium (DPAC).")


def corrected_excess(df: pd.DataFrame) -> pd.Series:
    """Riello et al. (2021) C* = C - f(BP-RP); DR4 has no excess-factor column."""
    c = (df["phot_bp_mean_flux"] + df["phot_rp_mean_flux"]) / df["phot_g_mean_flux"]
    x = df["bp_rp"]
    f = np.where(
        x < 0.5, 1.154360 + 0.033772 * x + 0.032277 * x**2,
        np.where(x < 4.0, 1.162004 + 0.011464 * x + 0.049255 * x**2 - 0.005879 * x**3,
                 1.057572 + 0.140537 * x),
    )
    return c - f


def excess_sigma(g: pd.Series) -> pd.Series:
    return 0.0059898 + 8.817481e-12 * g**7.618399


def _has_cached_descendant(chunks: Path, level: int, pix: int) -> bool:
    for deeper in range(level + 1, 5):
        lo, hi = pix * 4 ** (deeper - level), (pix + 1) * 4 ** (deeper - level)
        for f in chunks.glob(f"level{deeper}_*.parquet"):
            if lo <= int(f.stem.split("_")[1]) < hi:
                return True
    return False


def _fetch_pixel(chunks: Path, where: str, level: int, pix: int) -> list[pd.DataFrame]:
    """One HEALPix pixel (nested, via the source_id range); split into 4 children if the
    archive aborts the query or the row cap is reached."""
    path = chunks / f"level{level}_{pix:05d}.parquet"
    if path.is_file():
        return [pd.read_parquet(path)]
    if _has_cached_descendant(chunks, level, pix):  # split on an earlier run: don't re-ask
        return [p for child in range(4 * pix, 4 * pix + 4) for p in _fetch_pixel(chunks, where, level + 1, child)]
    span = LEVEL0_SPAN // 4**level
    query = (f"SELECT {COLUMNS} FROM gaiadr4.gaia_source WHERE {where}\n"
             f"  AND source_id >= {pix * span} AND source_id < {(pix + 1) * span}")
    try:
        part = run_adql(query, verbose=False, retries=2)
        if len(part) >= ROW_LIMIT:
            raise RuntimeError("row cap")
    except Exception as exc:  # noqa: BLE001 - too heavy for one job: go one level deeper
        if level >= 4:
            raise
        print(f"  level-{level} pixel {pix}: {str(exc)[:60]} -> splitting", flush=True)
        return [p for child in range(4 * pix, 4 * pix + 4) for p in _fetch_pixel(chunks, where, level + 1, child)]
    part.to_parquet(path, index=False)
    print(f"  {chunks.name} level-{level} pixel {pix}: {len(part):,}", flush=True)
    return [part]


def stage_volume(cache: Path) -> pd.DataFrame:
    frames = []
    for name, (dirname, where) in SLICES.items():
        chunks = cache / dirname
        chunks.mkdir(parents=True, exist_ok=True)
        parts = [p for pix in range(12) for p in _fetch_pixel(chunks, where, 0, pix)]
        frames.append(pd.concat(parts, ignore_index=True).assign(volume_slice=name))
    df = pd.concat(frames, ignore_index=True)
    df["absolute_g_mag"] = df["phot_g_mean_mag"] + 5 * np.log10(df["parallax"]) - 10
    df["c_star"] = corrected_excess(df)
    df["c_star_sigma"] = df["c_star"] / excess_sigma(df["phot_g_mean_mag"])
    df["xp_cut"] = ((df["ruwe"] < XP_CUT["ruwe_max"])
                    & (df["ipd_frac_multi_peak"] <= XP_CUT["ipd_frac_multi_peak_max"])
                    & (df["absolute_g_mag"] < XP_CUT["mg_max"]))
    df.to_parquet(cache / "volume.parquet", index=False)
    print(df.groupby("volume_slice")["xp_cut"].agg(["size", "sum"]).to_string(), flush=True)
    print(f"volume: {len(df):,} rows, {int(df['xp_cut'].sum()):,} pass the XP cut", flush=True)
    return df


def _cone(ref: pd.Series) -> pd.DataFrame:
    query = (f"SELECT {COLUMNS} FROM gaiadr4.gaia_source WHERE 1 = CONTAINS("
             f"POINT('ICRS', ra, dec), CIRCLE('ICRS', {ref.ra_deg}, {ref.dec_deg}, "
             f"{REF_CONE_ARCSEC / 3600}))")
    out = run_adql(query, verbose=False)
    return out.assign(ref_name=ref["name"])


def stage_refs(cache: Path) -> pd.DataFrame:
    refs = pd.read_csv(REFS_CSV)
    cones_path = cache / "refs_cones.parquet"
    if cones_path.is_file():
        cones = pd.read_parquet(cones_path)
    else:
        with ThreadPoolExecutor(max_workers=6) as pool:
            cones = pd.concat(pool.map(_cone, (r for _, r in refs.iterrows())), ignore_index=True)
        cones.to_parquet(cones_path, index=False)
    num = [c for c in cones.columns if c not in {"ref_name", "phot_variable_flag", "blended", "source_id"}]
    cones["source_id"] = cones["source_id"].astype("int64")
    cones[num] = cones[num].apply(pd.to_numeric, errors="coerce")
    # Move DR4 positions to the epoch of the WD J names, then take the nearest source.
    dt = REF_EPOCH_NAMES - cones["ref_epoch"]
    pmra = cones["pmra"].fillna(0.0)
    pmdec = cones["pmdec"].fillna(0.0)
    dec_e = cones["dec"] + pmdec * dt / 3.6e6
    ra_e = cones["ra"] + pmra * dt / 3.6e6 / np.cos(np.radians(cones["dec"]))
    pos = refs.drop_duplicates("name").set_index("name").loc[cones["ref_name"], ["ra_deg", "dec_deg"]].to_numpy()
    cones["sep_arcsec"] = 3600 * np.hypot((ra_e - pos[:, 0]) * np.cos(np.radians(pos[:, 1])), dec_e - pos[:, 1])
    best = cones.sort_values("sep_arcsec").drop_duplicates("ref_name")
    best = best[best["sep_arcsec"] <= REF_MATCH_ARCSEC].copy()
    # Nullable int: the left join leaves unmatched rows empty, and float64 would round
    # 19-digit source_ids.
    best["source_id"] = best["source_id"].astype("Int64")
    matched = refs.merge(best, left_on="name", right_on="ref_name", how="left")
    matched["absolute_g_mag"] = matched["phot_g_mean_mag"] + 5 * np.log10(matched["parallax"]) - 10
    matched.to_parquet(cache / "refs_matched.parquet", index=False)
    n_ok = int(matched["source_id"].notna().sum())
    print(f"refs: {n_ok}/{len(refs)} matched within {REF_MATCH_ARCSEC}\"", flush=True)
    print(matched.assign(ok=matched["source_id"].notna()).groupby("set")["ok"].agg(["size", "sum"]).to_string(), flush=True)
    return matched


def stage_xp(cache: Path, volume: pd.DataFrame, refs: pd.DataFrame) -> pd.DataFrame:
    # Order matters while the archive is slow (~23 s per source, Dec 2026): reference stars
    # first (calibration + the green star), then volume stars brightest first, so a partial
    # cache is already usable.
    ref_ids = refs["source_id"].dropna().astype("int64").drop_duplicates().tolist()
    vol = volume.loc[volume["xp_cut"]].sort_values("phot_g_mean_mag")
    seen = set(ref_ids)
    ids = ref_ids + [s for s in vol["source_id"].astype("int64") if s not in seen]
    print(f"xp: requesting {len(ids):,} sources ({len(ref_ids)} reference first)", flush=True)
    xp = fetch_mean_spectra_xp(ids, cache_dir=cache, name="wd100", batch_size=10)
    xp.to_parquet(cache / "xp_coefficients.parquet", index=False)
    print(f"xp: {len(xp):,} of {len(ids):,} have XP mean spectra", flush=True)
    return xp


def main() -> None:
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    paths = analysis_paths(ANALYSIS_ID, ensure_cache=True)
    cache = paths.cache_dir
    if stage not in {"volume", "refs", "xp", "all"}:
        raise SystemExit(f"unknown stage {stage!r}; use volume | refs | xp | all")
    if stage in {"volume", "all"}:
        stage_volume(cache)
    if stage in {"refs", "all"}:
        stage_refs(cache)
    if stage not in {"xp", "all"}:
        return
    volume = pd.read_parquet(cache / "volume.parquet")
    refs = pd.read_parquet(cache / "refs_matched.parquet")
    xp = stage_xp(cache, volume, refs)
    have = set(xp["source_id"])
    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "volume": {"where_blue": " ".join(WHERE.split()), "where_red": " ".join(WHERE_RED.split()),
                   "n": int(len(volume)),
                   "n_by_slice": {k: int(n) for k, n in volume["volume_slice"].value_counts().items()},
                   "n_xp_cut": int(volume["xp_cut"].sum()),
                   "n_xp_cut_with_xp": int(volume.loc[volume["xp_cut"], "source_id"].isin(have).sum())},
        "xp_cut": XP_CUT,
        "refs": {"source": "Hollands, Gaensicke, Tremblay & Koester 2026, arXiv:2610.18966, Tables 3-6",
                 "n": int(len(refs)), "n_matched": int(refs["source_id"].notna().sum()),
                 "n_with_xp": int(refs["source_id"].isin(have).sum()),
                 "match": {"epoch": REF_EPOCH_NAMES, "radius_arcsec": REF_MATCH_ARCSEC}},
        "retrieval": "TAP gaiadr4.gaia_source (12 level-0 chunks); DataLink MEAN_SPECTRUM_XP, Gaia DR4, DATAMODEL_STANDARD",
        "n_xp": int(len(xp)),
        "credits": CREDIT,
    }
    paths.manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
