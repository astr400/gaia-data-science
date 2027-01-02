#!/usr/bin/env python3
"""1% field ridges vs 1,400-pixel prefix: peak width and block-to-block scatter."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import gaussian_filter1d

from gaia_common.clustering import CMD_POPULATION_BOXES, cmd_ridge_track
from gaia_common.cmd import add_absolute_g_mag
from gaia_common.ml_splits import healpix_block_folds, source_id_to_healpix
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
N_ASSIGNMENTS = 40
SMOOTH_MG = 0.10  # Gaussian width of the peak estimate (mag)
SENSITIVITY_MG = (0.05, 0.20)
SEARCH_HALF_MG = 0.6
COLOUR_HALF = 0.0375  # half of one ridge color bin
STEP_MG = 0.005


def _ridge_at(ridge, colours: np.ndarray) -> np.ndarray:
    return np.interp(colours, ridge.colour, ridge.absolute_g_mag, left=np.nan, right=np.nan)


def _peak_mg(frame, centres: np.ndarray, width: float) -> np.ndarray:
    """Continuous modal M_G at each color probe, searched around ``centres``."""
    x = frame["bp_rp"].to_numpy(dtype=float)
    y = frame["absolute_g_mag"].to_numpy(dtype=float)
    out = []
    for colour, centre in zip(COLOUR_PROBE, centres):
        reach = SEARCH_HALF_MG + 3.0 * width
        edges = np.arange(centre - reach, centre + reach, STEP_MG)
        hist, _ = np.histogram(y[np.abs(x - colour) < COLOUR_HALF], bins=edges)
        density = gaussian_filter1d(hist.astype(float), width / STEP_MG)
        mids = 0.5 * (edges[:-1] + edges[1:])
        inside = np.abs(mids - centre) <= SEARCH_HALF_MG
        k = int(np.argmax(density[inside]))
        if k in (0, int(inside.sum()) - 1):
            raise RuntimeError(f"ridge peak on search-window edge at color {colour}")
        out.append(mids[inside][k])
    return np.array(out)


def _block_scatter(frame, centres: np.ndarray, width: float) -> dict:
    """Spread of the ridge across five disjoint HEALPix folds, many assignments."""
    rows = []
    for seed in range(N_ASSIGNMENTS):
        folds = healpix_block_folds(frame["source_id"], n_folds=N_FOLDS, seed=seed)
        peaks = [_peak_mg(frame.loc[folds == k], centres, width) for k in range(N_FOLDS)]
        rows.append(np.std(peaks, axis=0))
    rows = np.array(rows)
    return {
        "n_folds": N_FOLDS,
        "n_assignments": N_ASSIGNMENTS,
        "smooth_mg": width,
        "rms_by_colour": {f"{c:.1f}": float(r) for c, r in zip(COLOUR_PROBE, rows.mean(0))},
        "mean_rms": float(rows.mean()),
    }


def _peak_width(frame, colour_lo: float, colour_hi: float) -> float:
    """FWHM of M_G histogram in a color slice (proxy for ridge sharpness)."""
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

    centres = _ridge_at(ms_full, COLOUR_PROBE)
    scatter_full = _block_scatter(parent, centres, SMOOTH_MG)
    scatter_pref = _block_scatter(prefix, centres, SMOOTH_MG)
    sensitivity = {
        f"{w:.2f}": _block_scatter(parent, centres, w)["mean_rms"]
        / _block_scatter(prefix, centres, w)["mean_rms"]
        for w in SENSITIVITY_MG
    }

    width_full = _peak_width(parent, 1.0, 1.4)
    width_pref = _peak_width(prefix, 1.0, 1.4)

    # Support if 1% mean block scatter is lower OR peak is narrower than prefix.
    rms_ratio = scatter_full["mean_rms"] / scatter_pref["mean_rms"]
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
    colours = list(scatter_full["rms_by_colour"].keys())
    ax.plot(
        [float(c) for c in colours],
        [scatter_full["rms_by_colour"][c] for c in colours],
        "o-",
        label=f"1% field parent, mean={scatter_full['mean_rms']:.3f}",
    )
    ax.plot(
        [float(c) for c in colours],
        [scatter_pref["rms_by_colour"][c] for c in colours],
        "s--",
        label=f"1,400-pixel prefix, mean={scatter_pref['mean_rms']:.3f}",
    )
    ax.set_xlabel(r"$BP-RP$")
    ax.set_ylabel(r"Scatter of ridge $M_G$ across five sky folds (mag)")
    ax.set_title("Main-sequence ridge scatter (40 fold assignments)")
    ax.set_ylim(bottom=0)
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
        "block_scatter_1pct": scatter_full,
        "block_scatter_prefix": scatter_pref,
        "rms_ratio_1pct_over_prefix": float(rms_ratio) if np.isfinite(rms_ratio) else None,
        "rms_ratio_by_other_smoothing_mg": sensitivity,
        "rms_ratio_expected_sqrt_n": float(np.sqrt(len(prefix) / len(parent))),
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"verdict": verdict, "rms_ratio": rms_ratio, "width_ratio": width_ratio}, indent=2))


if __name__ == "__main__":
    main()
