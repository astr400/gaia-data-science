#!/usr/bin/env python3
"""1% field ridges vs 1,400-pixel prefix: peak width and block jackknife."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from gaia_common.clustering import CMD_POPULATION_BOXES, cmd_ridge_track
from gaia_common.cmd import add_absolute_g_mag
from gaia_common.ml_splits import source_id_to_healpix
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import (
    PIXEL_SEED,
    PUBLISHED_PREFIX_N_PIXELS,
    load_sample,
    pixel_order,
)

COLOUR_PROBE = np.array([0.8, 1.2, 1.6, 2.0])
N_FOLDS = 5


def _ridge_at(ridge, colours: np.ndarray) -> np.ndarray:
    if len(ridge.colour) < 2:
        return np.full(colours.shape, np.nan)
    return np.interp(colours, ridge.colour, ridge.absolute_g_mag, left=np.nan, right=np.nan)


def _block_ridge_rms(frame, prefer: str, folds: np.ndarray) -> dict:
    vals = []
    for k in range(N_FOLDS):
        sub = frame.loc[folds == k]
        if len(sub) < 2_000:
            continue
        ridge = cmd_ridge_track(sub["bp_rp"], sub["absolute_g_mag"], prefer=prefer)
        vals.append(_ridge_at(ridge, COLOUR_PROBE))
    stack = np.vstack(vals) if vals else np.full((0, len(COLOUR_PROBE)), np.nan)
    rms = np.nanstd(stack, axis=0) if len(stack) else np.full(len(COLOUR_PROBE), np.nan)
    return {
        "n_folds_used": int(len(vals)),
        "rms_by_colour": {f"{c:.1f}": float(r) for c, r in zip(COLOUR_PROBE, rms)},
        "mean_rms": float(np.nanmean(rms)),
    }


def _peak_width(frame, colour_lo: float, colour_hi: float) -> float:
    """FWHM of M_G histogram in a colour slice (proxy for ridge sharpness)."""
    m = (
        (frame["bp_rp"] >= colour_lo)
        & (frame["bp_rp"] < colour_hi)
        & np.isfinite(frame["absolute_g_mag"])
    )
    y = frame.loc[m, "absolute_g_mag"].to_numpy(dtype=float)
    if len(y) < 200:
        return float("nan")
    bins = np.linspace(float(np.nanpercentile(y, 1)), float(np.nanpercentile(y, 99)), 60)
    hist, edges = np.histogram(y, bins=bins)
    if hist.max() <= 0:
        return float("nan")
    half = 0.5 * hist.max()
    above = np.flatnonzero(hist >= half)
    if len(above) == 0:
        return float("nan")
    return float(edges[above[-1] + 1] - edges[above[0]])


def main() -> None:
    paths = analysis_paths("20-01-field-evolutionary-ridges")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    t0 = time.perf_counter()

    parent = add_absolute_g_mag(
        load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    )
    parent = parent.dropna(subset=["bp_rp", "absolute_g_mag", "source_id"]).copy()
    pix = source_id_to_healpix(parent["source_id"])
    prefix_set = set(pixel_order(PIXEL_SEED)[:PUBLISHED_PREFIX_N_PIXELS].tolist())
    prefix = parent.loc[np.isin(pix, list(prefix_set))].copy()

    ms_full = cmd_ridge_track(parent["bp_rp"], parent["absolute_g_mag"], prefer="faint")
    ms_pref = cmd_ridge_track(prefix["bp_rp"], prefix["absolute_g_mag"], prefer="faint")
    giant_full = cmd_ridge_track(
        parent["bp_rp"], parent["absolute_g_mag"], prefer="bright",
        colour_min=0.8, colour_max=2.8, mg_min=-2.0, mg_max=4.0, min_count=10,
    )

    from gaia_common.ml_splits import healpix_block_folds

    folds_p = healpix_block_folds(parent["source_id"], n_folds=N_FOLDS, seed=0)
    folds_x = healpix_block_folds(prefix["source_id"], n_folds=N_FOLDS, seed=0)
    jack_full = _block_ridge_rms(parent, "faint", folds_p)
    jack_pref = _block_ridge_rms(prefix, "faint", folds_x)

    width_full = _peak_width(parent, 1.0, 1.4)
    width_pref = _peak_width(prefix, 1.0, 1.4)

    # Support if 1% mean block rms is lower OR peak is narrower than prefix.
    rms_ratio = jack_full["mean_rms"] / jack_pref["mean_rms"] if jack_pref["mean_rms"] > 0 else np.nan
    width_ratio = width_full / width_pref if width_pref > 0 else np.nan
    tighter = (np.isfinite(rms_ratio) and rms_ratio < 0.9) or (
        np.isfinite(width_ratio) and width_ratio < 0.9
    )
    verdict = "support" if tighter else "cut"

    fig, ax = plot_cmd(
        parent["bp_rp"],
        parent["absolute_g_mag"],
        gridsize=90,
        mincnt=3,
        xlim=(-0.5, 3.5),
        ylim=(-4, 14),
        title=rf"1% field CMD + ridges ($N={len(parent):,}$)",
    )
    ax.plot(ms_full.colour, ms_full.absolute_g_mag, "w-", lw=2.0, label="MS ridge (1%)")
    ax.plot(ms_pref.colour, ms_pref.absolute_g_mag, "C1--", lw=1.6, label="MS ridge (prefix)")
    if len(giant_full.colour):
        ax.plot(giant_full.colour, giant_full.absolute_g_mag, "C0-", lw=1.6, label="Giant/RC ridge")
    for name, box in CMD_POPULATION_BOXES.items():
        if name == "WD":
            continue
        ax.plot(
            [box["bp_rp_min"], box["bp_rp_max"], box["bp_rp_max"], box["bp_rp_min"], box["bp_rp_min"]],
            [box["mg_min"], box["mg_min"], box["mg_max"], box["mg_max"], box["mg_min"]],
            ":",
            color="0.85",
            lw=0.8,
            alpha=0.7,
        )
    ax.legend(loc="lower left", fontsize=7, frameon=True)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_ridges_1pct.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    colours = list(jack_full["rms_by_colour"].keys())
    ax.plot(
        [float(c) for c in colours],
        [jack_full["rms_by_colour"][c] for c in colours],
        "o-",
        label=f"1% mean rms={jack_full['mean_rms']:.3f}",
    )
    ax.plot(
        [float(c) for c in colours],
        [jack_pref["rms_by_colour"][c] for c in colours],
        "s--",
        label=f"prefix mean rms={jack_pref['mean_rms']:.3f}",
    )
    ax.set_xlabel(r"$BP-RP$ probe")
    ax.set_ylabel(r"Block jackknife rms of ridge $M_G$")
    ax.set_title("MS ridge stability across HEALPix blocks")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "ridge_block_jackknife.png", dpi=160)
    plt.close(fig)

    elapsed = time.perf_counter() - t0
    summary = {
        "avenue": "W13 / Part 2.1 field ridges",
        "device": "cpu",
        "elapsed_s": {"total": round(elapsed, 3)},
        "n": int(len(parent)),
        "n_prefix": int(len(prefix)),
        "peak_width_mg_1pct": width_full,
        "peak_width_mg_prefix": width_pref,
        "width_ratio_1pct_over_prefix": float(width_ratio) if np.isfinite(width_ratio) else None,
        "jackknife_1pct": jack_full,
        "jackknife_prefix": jack_pref,
        "rms_ratio_1pct_over_prefix": float(rms_ratio) if np.isfinite(rms_ratio) else None,
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"verdict": verdict, "rms_ratio": rms_ratio, "width_ratio": width_ratio}, indent=2))


if __name__ == "__main__":
    main()
