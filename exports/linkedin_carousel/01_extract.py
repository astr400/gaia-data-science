#!/usr/bin/env python3
"""Reduce the cached samples to the small arrays the carousel needs.

Run where the Gaia cache lives: ``uv run python 01_extract.py OUT.npz``.
"""

import sys

import numpy as np
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.sample import load_sample

XR, YR = (-0.5, 3.5), (-4.5, 15.0)
FINE, COARSE = (400, 488), (200, 244)


def counts(x, y, bins=COARSE):
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    return np.histogram2d(x[ok], y[ok], bins=bins, range=(XR, YR))[0].astype("int32"), int(ok.sum())


field = add_absolute_g_mag(load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path))
ext = analysis_paths("06-extinction-sightlines").cache_dir
plane = add_absolute_g_mag(pd.read_parquet(ext / "plane_sample.parquet"))
pole = add_absolute_g_mag(pd.read_parquet(ext / "pole_sample.parquet"))
corr = load_sample(analysis_paths("10-01-extinction-corrected-cmd").sample_parquet_path)
var = add_absolute_g_mag(load_sample(analysis_paths("15-01-variability-census").sample_parquet_path))

out = {"xr": XR, "yr": YR}
for name, x, y, bins in [
    ("field", field["bp_rp"], field["absolute_g_mag"], FINE),
    ("plane", plane["bp_rp"], plane["absolute_g_mag"], COARSE),
    ("pole", pole["bp_rp"], pole["absolute_g_mag"], COARSE),
    ("observed", corr["bp_rp"], corr["absolute_g_mag"], COARSE),
    ("corrected", corr["bp_rp_corr"], corr["absolute_g_mag_corr"], COARSE),
]:
    out[f"h_{name}"], n = counts(x, y, bins)
    out[f"n_{name}"] = len(x)
    print(name, "rows", len(x), "finite", n, "in frame", int(out[f"h_{name}"].sum()))
for fam, sub in var.groupby("var_family"):
    out[f"v_{fam}"] = sub[["bp_rp", "absolute_g_mag"]].dropna().to_numpy("float32")
    print(fam, len(sub))
print("|b| plane max", plane["b"].abs().max(), "pole min", pole["b"].abs().min(), "A_G median", float(corr["ag"].astype(float).median()))
np.savez_compressed(sys.argv[1], **out)
