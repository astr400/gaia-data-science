#!/usr/bin/env python3
"""Stacked C2 search in branch B stars: reading R4 in ``plan.md``."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

from gaia_common.paths import analysis_paths

# (window, blue sideband, red sideband), nm
WINDOWS = {"C2_470": ((458, 474), (440, 450), (490, 500)), "C2_516": ((505, 520), (490, 500), (530, 545)),
           "control_620": ((612, 628), (595, 605), (635, 645)), "control_690": ((682, 698), (665, 675), (705, 715))}
N_BOOT = 2000


def depths(wave: np.ndarray, flux: np.ndarray) -> dict[str, np.ndarray]:
    def band(lo, hi):
        return np.nanmean(flux[:, (wave >= lo) & (wave <= hi)], axis=1)

    out = {}
    for name, (win, blue, red) in WINDOWS.items():
        x, xb, xr = np.mean(win), np.mean(blue), np.mean(red)
        cont = band(*blue) + (band(*red) - band(*blue)) * (x - xb) / (xr - xb)
        out[name] = np.where(cont > 0, 1 - band(*win) / cont, np.nan)
    return out


def main() -> None:
    spec = importlib.util.spec_from_file_location("comp02", Path(__file__).with_name("02_composition.py"))
    comp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(comp)
    paths = analysis_paths("23-04-wd-cooling-branches")
    df, wave, flux = comp.load()
    features = pd.read_parquet(analysis_paths("23-03-wd-chromaticity-oddballs").cache_dir / "features.parquet",
                               columns=["source_id", "deficit_tag"])
    tag = df[["source_id"]].merge(features, on="source_id", how="left")["deficit_tag"].fillna("")
    sel = ((df["branch"] == "B") & df["hygiene_pass"] & (df["snr_tier"] == "A")
           & ~df["sptype"].fillna("").str.startswith("DQ") & ~tag.str.startswith("C2").to_numpy()).to_numpy()
    rng = np.random.default_rng(20270102)
    out = {"n_stack": int(sel.sum()), "windows": {}}
    for name, values in depths(wave, flux[sel]).items():
        v = values[np.isfinite(values)]
        boot = np.median(rng.choice(v, (N_BOOT, len(v))), axis=1)
        out["windows"][name] = {"median_depth": float(np.median(v)), "sigma": float(boot.std()),
                                "z": float(np.median(v) / boot.std()), "p95_upper": float(np.quantile(boot, 0.95))}
    w = out["windows"]
    control = max(w["control_620"]["median_depth"], w["control_690"]["median_depth"])
    hits = [n for n in ("C2_470", "C2_516") if w[n]["z"] >= 5 and w[n]["median_depth"] > control]
    out["verdict"] = "support (needs comparison stack)" if hits else "not detected"
    out["windows_passing"] = hits
    (paths.img_dir / "carbon_stack.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
