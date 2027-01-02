"""White dwarf selection shared by the high-velocity scripts (cached data only)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from gaia_common.paths import cache_root

NEED = ["source_id", "parallax", "parallax_over_error", "pmra", "pmdec", "phot_g_mean_mag", "bp_rp"]
OPTIONAL = ["ruwe", "ipd_frac_multi_peak"]
VT_MIN = 200.0


def load_white_dwarfs(extra: tuple[str, ...] = ()) -> pd.DataFrame:
    """Quality-cut white dwarfs from every cached table, one row per source."""
    frames = []
    for path in sorted(cache_root().rglob("*.parquet")):
        names = set(pq.read_schema(path).names)
        if not set(NEED) <= names:
            continue
        df = pd.read_parquet(path, columns=NEED + [c for c in (*OPTIONAL, *extra) if c in names])
        df = df[df["source_id"].notna()].astype({"source_id": "int64"})
        for col in df.columns.drop("source_id"):
            df[col] = pd.to_numeric(df[col], errors="coerce").astype(float)
        df = df[(df["parallax"] > 0) & (df["bp_rp"] < 2.5)]
        mg = df["phot_g_mean_mag"] + 5 * np.log10(df["parallax"]) - 10
        keep = (mg > 9.63 + 3.25 * df["bp_rp"]) & (mg < 18)
        frames.append(df[keep].assign(mg=mg[keep]))
    wd = pd.concat(frames).groupby("source_id").first()
    wd = wd[(wd["parallax_over_error"] >= 10) & (wd["ruwe"] < 1.4)
            & (wd["ipd_frac_multi_peak"].fillna(0) <= 2) & wd["pmra"].notna()].copy()
    wd["vt"] = 4.74047 * np.hypot(wd["pmra"], wd["pmdec"]) / wd["parallax"]
    return wd
