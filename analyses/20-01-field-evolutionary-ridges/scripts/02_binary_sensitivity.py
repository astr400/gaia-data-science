#!/usr/bin/env python3
"""How far do the ridge-based binary counts move with a continuous ridge?"""

from __future__ import annotations

import dataclasses
import json

import numpy as np
from scipy.ndimage import gaussian_filter1d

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

WIDTHS = (0.05, 0.10, 0.20)
SEARCH_HALF_MG = 0.6
STEP_MG = 0.005


def smooth_ridge(ridge, x, y, width):
    """Replace each bin's quantized mode by a smoothed-density peak near it."""
    half_bin = 0.5 * (3.2 - 0.2) / 40
    mags, edge_colours = [], []
    for colour, centre in zip(ridge.colour, ridge.absolute_g_mag):
        reach = SEARCH_HALF_MG + 3.0 * width
        edges = np.arange(centre - reach, centre + reach, STEP_MG)
        in_bin = (x >= colour - half_bin) & (x < colour + half_bin)
        hist, _ = np.histogram(y[in_bin], bins=edges)
        density = gaussian_filter1d(hist.astype(float), width / STEP_MG)
        mids = 0.5 * (edges[:-1] + edges[1:])
        inside = np.abs(mids - centre) <= SEARCH_HALF_MG
        k = int(np.argmax(density[inside]))
        if k in (0, int(inside.sum()) - 1):
            edge_colours.append(round(float(colour), 3))
        mags.append(mids[inside][k])
    return dataclasses.replace(ridge, absolute_g_mag=np.array(mags)), edge_colours


def counts_04(frame, ridge):
    x, y = frame["bp_rp"], frame["absolute_g_mag"]
    known = assign_known_sequences(x, y, ruwe=frame["ruwe"], ms_ridge=ridge)
    delta = interpolate_ridge_mg(ridge, x) - y.to_numpy(dtype=float)
    labelled = known == "binary/blend proxy"
    return {
        "band_0p30": int(flag_binary_sequence_candidate(x, y, ridge).sum()),
        "labelled_box": int(labelled.sum()),
        "labelled_box_from_0p25_band": int((labelled & (np.abs(delta - 0.75) <= 0.25)).sum()),
        "main_sequence": int((known == "main sequence").sum()),
        "other": int((known == "other").sum()),
    }


def counts_05(frame, ridge):
    delta = interpolate_ridge_mg(ridge, frame["bp_rp"]) - frame["absolute_g_mag"].to_numpy(dtype=float)
    ok = np.isfinite(delta)
    phot = delta[ok] >= 0.75
    ast = frame["ruwe"].to_numpy(dtype=float)[ok] > 1.4
    return {
        "n_common": int(ok.sum()),
        "phot": int(phot.sum()),
        "ruwe_hi": int(ast.sum()),
        "both": int((phot & ast).sum()),
        "both_expected_by_chance": int(round(phot.sum() * ast.sum() / ok.sum())),
    }


def main() -> None:
    paths = analysis_paths("20-01-field-evolutionary-ridges")
    raw = add_absolute_g_mag(load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path))
    frames = {
        "04": apply_cmd_exploration_cuts(
            raw, parallax_over_error_min=10.0, ruwe_max=1.4,
            parallax_min_mas=0.0, g_mag_max=20.0, colour_error_max=0.05,
        ),
        "05": raw.dropna(subset=["ruwe", "bp_rp", "absolute_g_mag"]),
    }
    out = {}
    for name, count in (("04", counts_04), ("05", counts_05)):
        frame = frames[name]
        x = frame["bp_rp"].to_numpy(dtype=float)
        y = frame["absolute_g_mag"].to_numpy(dtype=float)
        base = cmd_ridge_track(x, y, prefer="faint")
        out[name] = {"published_ridge": count(frame, base)}
        for width in WIDTHS:
            ridge, edge = smooth_ridge(base, x, y, width)
            shift = ridge.absolute_g_mag - base.absolute_g_mag
            out[name][f"smooth_{width:.2f}"] = count(frame, ridge) | {
                "median_abs_ridge_shift": round(float(np.median(np.abs(shift))), 3),
                "max_abs_ridge_shift": round(float(np.abs(shift).max()), 3),
                "bins_on_window_edge": edge,
            }
    (paths.img_dir / "binary_sensitivity.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
