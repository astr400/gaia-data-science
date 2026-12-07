#!/usr/bin/env python3
"""Volume-limited versus magnitude-limited M_G distributions (no completeness claim)."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

G_LIM_GRID = np.arange(10.0, 14.01, 0.25)


def pick_g_lim(parent: pd.DataFrame, target_n: int) -> float:
    """Brightest G limit whose retained N is closest to the volume sample size."""
    best_g, best_err = 12.0, abs(len(parent) - target_n)
    for g in G_LIM_GRID:
        n = int((parent["phot_g_mean_mag"] < g).sum())
        err = abs(n - target_n)
        if err < best_err:
            best_g, best_err = float(g), err
    return best_g


def mg_hist(frame: pd.DataFrame, bins: np.ndarray) -> np.ndarray:
    mg = pd.to_numeric(frame["absolute_g_mag"], errors="coerce").to_numpy(dtype=float)
    mg = mg[np.isfinite(mg)]
    counts, _ = np.histogram(mg, bins=bins)
    return counts / max(counts.sum(), 1)


def main() -> None:
    paths = analysis_paths("19-03-volume-vs-mag-lf")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    volume = add_absolute_g_mag(
        load_sample(analysis_paths("03-volume-limited-cmd").sample_parquet_path)
    )
    parent = add_absolute_g_mag(
        load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    )

    t0 = time.perf_counter()
    g_lim = pick_g_lim(parent, len(volume))
    mag_lim = parent.loc[parent["phot_g_mean_mag"] < g_lim].reset_index(drop=True)
    sn_lim = parent.loc[
        pd.to_numeric(parent["parallax_over_error"], errors="coerce") >= 50
    ].reset_index(drop=True)
    elapsed = time.perf_counter() - t0

    bins = np.arange(-1.0, 16.01, 0.5)
    centers = 0.5 * (bins[:-1] + bins[1:])
    h_vol = mg_hist(volume, bins)
    h_mag = mg_hist(mag_lim, bins)
    h_sn = mg_hist(sn_lim, bins)
    # Total-variation distance between volume and magnitude LFs.
    tv_vol_mag = 0.5 * float(np.abs(h_vol - h_mag).sum())
    tv_vol_sn = 0.5 * float(np.abs(h_vol - h_sn).sum())
    verdict = "support" if tv_vol_mag > 0.08 else "cut"

    fig, ax = plt.subplots(figsize=(7.5, 4.5), constrained_layout=True)
    ax.step(centers, h_vol, where="mid", label=rf"volume $\varpi>10$ ($N={len(volume):,}$)")
    ax.step(centers, h_mag, where="mid", label=rf"$G<{g_lim:.2f}$ ($N={len(mag_lim):,}$)")
    ax.step(centers, h_sn, where="mid", label=rf"$\varpi/\sigma_\varpi\geq50$ ($N={len(sn_lim):,}$)")
    ax.set_xlabel(r"$M_G$")
    ax.set_ylabel("Fraction per bin")
    ax.set_title("Stated estimators — not complete luminosity functions")
    ax.invert_xaxis()
    ax.legend(frameon=False, fontsize=8)
    fig.savefig(paths.img_dir / "mg_lf_estimators.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 5), constrained_layout=True)
    plot_cmd(
        volume["bp_rp"],
        volume["absolute_g_mag"],
        ax=axes[0],
        gridsize=55,
        title=rf"Volume-limited ($N={len(volume):,}$)",
        ylim=(-1, 16),
    )
    plot_cmd(
        mag_lim["bp_rp"],
        mag_lim["absolute_g_mag"],
        ax=axes[1],
        gridsize=55,
        title=rf"Magnitude-limited $G<{g_lim:.2f}$ ($N={len(mag_lim):,}$)",
    )
    fig.savefig(paths.img_dir / "cmd_volume_vs_mag.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    summary = {
        "avenue": "selection volume vs magnitude LF",
        "device": "cpu",
        "elapsed_s": round(elapsed, 3),
        "n_volume": int(len(volume)),
        "n_magnitude": int(len(mag_lim)),
        "n_sn": int(len(sn_lim)),
        "g_lim": g_lim,
        "parallax_over_error_floor": 50,
        "tv_volume_vs_magnitude": tv_vol_mag,
        "tv_volume_vs_sn": tv_vol_sn,
        "verdict": verdict,
        "claim_refused": "Neither estimator is a complete luminosity function.",
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
