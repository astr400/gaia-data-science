#!/usr/bin/env python3
"""Three binary cuts applied to the same stars (``plan.md``, D1-D2)."""

from __future__ import annotations

import json
import runpy

import numpy as np

from gaia_common.clustering import (
    assign_known_sequences,
    cmd_ridge_track,
    flag_binary_sequence_candidate,
    interpolate_ridge_mg,
)
from gaia_common.cmd import add_absolute_g_mag
from gaia_common.cmd_filters import apply_cmd_exploration_cuts
from gaia_common.paths import analysis_paths
from gaia_common.sample import load_sample

EVOLVED = ("RGB / giants", "red clump", "WD")


def counts(frame, ridge) -> dict:
    x, y = frame["bp_rp"], frame["absolute_g_mag"]
    known = assign_known_sequences(x, y, ruwe=frame["ruwe"], ms_ridge=ridge)
    delta = interpolate_ridge_mg(ridge, x) - y.to_numpy(dtype=float)
    one_sided = delta >= 0.75
    evolved = np.isin(known, EVOLVED)
    out = {
        "n_with_ridge": int(np.isfinite(delta).sum()),
        "label": int((known == "binary/blend proxy").sum()),
        "band": int(flag_binary_sequence_candidate(x, y, ridge).sum()),
        "one_sided": int(one_sided.sum()),
        "one_sided_without_evolved": int((one_sided & ~evolved).sum()),
        "one_sided_brighter_than_band": int((delta > 1.05).sum()),
    }
    three = [out["label"], out["band"], out["one_sided"]]
    out["ratio"] = max(three) / min(three)
    three[2] = out["one_sided_without_evolved"]
    out["ratio_without_evolved"] = max(three) / min(three)
    return out


def main() -> None:
    paths = analysis_paths("20-01-field-evolutionary-ridges")
    smooth_ridge = runpy.run_path(str(paths.scripts_dir / "02_binary_sensitivity.py"))["smooth_ridge"]
    raw = add_absolute_g_mag(load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path))
    samples = {
        "quality_cut": apply_cmd_exploration_cuts(
            raw, parallax_over_error_min=10.0, ruwe_max=1.4,
            parallax_min_mas=0.0, g_mag_max=20.0, colour_error_max=0.05,
        ),
        "unfiltered": raw.dropna(subset=["ruwe", "bp_rp", "absolute_g_mag"]),
    }
    out = {}
    for name, frame in samples.items():
        x = frame["bp_rp"].to_numpy(dtype=float)
        y = frame["absolute_g_mag"].to_numpy(dtype=float)
        base = cmd_ridge_track(x, y, prefer="faint")
        smooth, edge = smooth_ridge(base, x, y, 0.10)
        assert not edge
        out[name] = {"n": int(len(frame)), "published_ridge": counts(frame, base),
                     "smoothed_ridge": counts(frame, smooth)}
    main_run = out["quality_cut"]["published_ridge"]
    out["D1"] = "support" if main_run["ratio"] >= 1.5 else "cut"
    out["D2"] = "support" if main_run["ratio_without_evolved"] >= 1.5 else "cut"
    (paths.img_dir / "binary_same_sample.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
