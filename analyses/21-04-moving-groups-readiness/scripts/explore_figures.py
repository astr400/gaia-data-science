#!/usr/bin/env python3
"""Moving-group readiness: Hyades-like window vs densest-PM + HDBSCAN foil."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import hdbscan
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

FEATURE_COLS = ("pmra", "pmdec", "parallax")


def largest_cluster(labels: np.ndarray) -> np.ndarray:
    ids = [c for c in set(labels) if c >= 0]
    if not ids:
        return np.zeros(len(labels), dtype=bool)
    best = max(ids, key=lambda c: int((labels == c).sum()))
    return labels == best


def angular_diameter_deg(frame: pd.DataFrame) -> float:
    """Rough on-sky diameter via mean unit-vector length (RA-wrap safe)."""
    if len(frame) < 2:
        return float("nan")
    ra = np.deg2rad(frame["ra"].to_numpy(dtype=float))
    dec = np.deg2rad(frame["dec"].to_numpy(dtype=float))
    x = np.cos(dec) * np.cos(ra)
    y = np.cos(dec) * np.sin(ra)
    z = np.sin(dec)
    r = np.linalg.norm([x.mean(), y.mean(), z.mean()])
    r = float(np.clip(r, 0.0, 1.0))
    # Mean resultant length → concentration; convert to characteristic angle.
    return float(np.rad2deg(np.arccos(r)))


def ms_scatter(frame: pd.DataFrame, colour_lo: float = 0.7, colour_hi: float = 1.5) -> float:
    m = (frame["bp_rp"] >= colour_lo) & (frame["bp_rp"] < colour_hi)
    y = frame.loc[m, "absolute_g_mag"]
    if len(y) < 20:
        return float("nan")
    return float(y.std())


def main() -> None:
    paths = analysis_paths("21-04-moving-groups-readiness")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    t0 = time.perf_counter()

    sample = add_absolute_g_mag(
        load_sample(analysis_paths("03-volume-limited-cmd").sample_parquet_path)
    )
    sample = sample.dropna(
        subset=["pmra", "pmdec", "parallax", "bp_rp", "absolute_g_mag", "ra", "dec"]
    ).copy()

    # Baseline: Hyades-like window (08-02).
    window = (
        (sample["parallax"] > 15)
        & (sample["parallax"] < 30)
        & (sample["pmra"] > 80)
        & (sample["pmra"] < 140)
        & (sample["pmdec"] > -60)
        & (sample["pmdec"] < 0)
    )
    n_window = int(window.sum())
    win = sample.loc[window]

    # Second view: HDBSCAN inside a broad Hyades PM neighbourhood (not all-sky local).
    neigh = sample.loc[
        (sample["parallax"] > 12)
        & (sample["parallax"] < 35)
        & (sample["pmra"] > 50)
        & (sample["pmra"] < 160)
        & (sample["pmdec"] > -80)
        & (sample["pmdec"] < 20)
    ].copy()
    scaled = StandardScaler().fit_transform(neigh[list(FEATURE_COLS)].to_numpy(dtype=float))
    labels = hdbscan.HDBSCAN(min_cluster_size=60, min_samples=15, metric="euclidean").fit_predict(
        scaled
    )
    member_near = largest_cluster(labels)
    member = pd.Series(False, index=sample.index)
    member.loc[neigh.index[member_near]] = True
    member = member.to_numpy()
    n_hdb = int(member.sum())
    overlap = int((window & member).sum())
    clump = sample.loc[member]

    span_win = angular_diameter_deg(win)
    span_hdb = angular_diameter_deg(clump)
    rand = sample.sample(n=min(max(n_window, 30), len(sample)), random_state=0)
    span_rand = angular_diameter_deg(rand)
    scat_win = ms_scatter(win)
    scat_rand = ms_scatter(rand)
    scat_hdb = ms_scatter(clump)

    # Coherent if kinematic window is more concentrated on sky than random *or*
    # has a tighter CMD sequence, and HDBSCAN in the PM neighbourhood overlaps it.
    sky_ok = np.isfinite(span_win) and np.isfinite(span_rand) and span_win < 0.85 * span_rand
    cmd_ok = np.isfinite(scat_win) and np.isfinite(scat_rand) and scat_win < 0.9 * scat_rand
    coherent = (
        n_window >= 100
        and (sky_ok or cmd_ok)
        and overlap >= 30
        and 50 <= n_hdb <= 8_000
    )
    verdict = "support" if coherent else "cut"

    fig, ax = plt.subplots(figsize=(7.2, 6.0))
    hb = ax.hexbin(
        sample["pmra"], sample["pmdec"], gridsize=80, cmap="viridis", mincnt=2, bins="log"
    )
    fig.colorbar(hb, ax=ax, label=r"$\log_{10} N$")
    ax.scatter(
        sample.loc[window, "pmra"],
        sample.loc[window, "pmdec"],
        s=14,
        c="C1",
        alpha=0.7,
        label=f"window N={n_window}",
    )
    ax.scatter(
        sample.loc[member, "pmra"],
        sample.loc[member, "pmdec"],
        s=10,
        c="C3",
        alpha=0.55,
        label=f"HDBSCAN N={n_hdb}",
    )
    ax.set_xlim(-200, 200)
    ax.set_ylim(-200, 200)
    ax.set_xlabel(r"$\mu_{\alpha*}$")
    ax.set_ylabel(r"$\mu_\delta$")
    ax.set_title("Local volume PM plane")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "pm_window_vs_hdbscan.png", dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.0))
    axes[0].scatter(sample["ra"], sample["dec"], s=2, c="0.75", alpha=0.15)
    axes[0].scatter(win["ra"], win["dec"], s=12, c="C1", alpha=0.7, label="window")
    axes[0].scatter(
        sample.loc[member, "ra"],
        sample.loc[member, "dec"],
        s=10,
        c="C3",
        alpha=0.55,
        label="HDBSCAN",
    )
    axes[0].set_xlabel("RA")
    axes[0].set_ylabel("Dec")
    axes[0].set_title(rf"Sky (window ang.diam.={span_win:.1f}°)")
    axes[0].legend(fontsize=7)
    plot_cmd(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        ax=axes[1],
        gridsize=55,
        mincnt=2,
        title="CMD",
    )
    axes[1].scatter(win["bp_rp"], win["absolute_g_mag"], s=12, c="C1", alpha=0.65, label="window", zorder=3)
    axes[1].scatter(
        sample.loc[member, "bp_rp"],
        sample.loc[member, "absolute_g_mag"],
        s=10,
        c="C3",
        alpha=0.5,
        label="HDBSCAN",
        zorder=3,
    )
    axes[1].legend(fontsize=8, loc="lower left")
    fig.tight_layout()
    fig.savefig(paths.img_dir / "clump_sky_cmd.png", dpi=160)
    plt.close(fig)

    summary = {
        "avenue": "Moving groups handbook readiness",
        "device": "cpu",
        "elapsed_s": {"total": round(time.perf_counter() - t0, 3)},
        "n": int(len(sample)),
        "n_window": n_window,
        "n_hdbscan": n_hdb,
        "n_overlap": overlap,
        "angular_diameter_window_deg": span_win,
        "angular_diameter_hdbscan_deg": span_hdb,
        "angular_diameter_random_deg": span_rand,
        "ms_scatter_window": scat_win,
        "ms_scatter_hdbscan": scat_hdb,
        "ms_scatter_random": scat_rand,
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(
        json.dumps(
            {
                "verdict": verdict,
                "n_window": n_window,
                "n_hdb": n_hdb,
                "overlap": overlap,
                "ang": [span_win, span_hdb, span_rand],
                "ms_scat": [scat_win, scat_hdb, scat_rand],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
