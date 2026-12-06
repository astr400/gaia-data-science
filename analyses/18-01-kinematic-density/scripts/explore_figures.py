#!/usr/bin/env python3
"""Hyades-like window versus HDBSCAN on the volume-limited sample."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import hdbscan
import matplotlib.pyplot as plt
import numpy as np
from sklearn.preprocessing import StandardScaler

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

MIN_CLUSTER_SIZE = 40
MIN_SAMPLES = 10


def hyades_window(frame: pd.DataFrame) -> pd.Series:
    """Stated window copied from 08-02. Not refit."""
    return (
        (frame["parallax"] > 15)
        & (frame["parallax"] < 30)
        & (frame["pmra"] > 80)
        & (frame["pmra"] < 140)
        & (frame["pmdec"] > -60)
        & (frame["pmdec"] < 0)
    )


def main() -> None:
    paths = analysis_paths("18-01-kinematic-density")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    paths.cache_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    parent = analysis_paths("03-volume-limited-cmd")
    sample = add_absolute_g_mag(load_sample(parent.sample_parquet_path))
    sample = sample.dropna(subset=["pmra", "pmdec", "parallax"]).copy()
    in_box = hyades_window(sample).to_numpy()

    features = sample[["pmra", "pmdec", "parallax"]].to_numpy(dtype=float)
    t0 = time.perf_counter()
    scaled = StandardScaler().fit_transform(features)
    labels = hdbscan.HDBSCAN(
        min_cluster_size=MIN_CLUSTER_SIZE,
        min_samples=MIN_SAMPLES,
        metric="euclidean",
    ).fit_predict(scaled)
    elapsed = time.perf_counter() - t0

    cluster_ids = sorted(int(c) for c in set(labels) if c >= 0)
    overlap = []
    for cid in cluster_ids:
        member = labels == cid
        both = int(np.sum(member & in_box))
        overlap.append((both, cid, int(member.sum())))
    overlap.sort(reverse=True)
    best_id = overlap[0][1] if overlap and overlap[0][0] > 0 else None
    best = np.zeros(len(sample), dtype=bool) if best_id is None else labels == best_id

    n_box = int(in_box.sum())
    n_both = int(np.sum(best & in_box))
    n_box_only = int(np.sum(in_box & ~best))
    n_hdb_only = int(np.sum(best & ~in_box))
    clusters = []
    for cid in cluster_ids:
        member = labels == cid
        clusters.append(
            {
                "cluster": cid,
                "n": int(member.sum()),
                "n_in_window": int(np.sum(member & in_box)),
                "pmra_median": float(sample.loc[member, "pmra"].median()),
                "pmdec_median": float(sample.loc[member, "pmdec"].median()),
                "parallax_median": float(sample.loc[member, "parallax"].median()),
            }
        )

    redraws_box = (
        best_id is not None
        and n_box > 0
        and n_hdb_only / max(n_both, 1) < 0.15
        and n_box_only / n_box < 0.15
        and all(item["n_in_window"] == 0 or item["cluster"] == best_id for item in clusters)
    )
    # A miss is a real disagreement with the window, so the comparison stays.
    verdict = "cut" if redraws_box else "support"

    summary = {
        "device": "cpu",
        "elapsed_s": round(elapsed, 3),
        "n_parent": int(len(sample)),
        "min_cluster_size": MIN_CLUSTER_SIZE,
        "n_box": n_box,
        "best_cluster": best_id,
        "n_both": n_both,
        "n_box_only": n_box_only,
        "n_hdb_only": n_hdb_only,
        "n_clusters": len(cluster_ids),
        "n_noise": int(np.sum(labels < 0)),
        "clusters": clusters,
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    fig, ax = plt.subplots(figsize=(7.2, 6.2))
    noise = labels < 0
    ax.scatter(
        sample.loc[noise, "pmra"],
        sample.loc[noise, "pmdec"],
        s=4,
        c="0.75",
        alpha=0.3,
        linewidths=0,
        label=f"HDBSCAN noise (N={int(noise.sum()):,})",
        zorder=1,
    )
    for cid, color in zip(cluster_ids, ("C0", "C2", "C4", "C5")):
        member = labels == cid
        ax.scatter(
            sample.loc[member, "pmra"],
            sample.loc[member, "pmdec"],
            s=8,
            c=color,
            alpha=0.45,
            linewidths=0,
            label=f"HDBSCAN {cid} (N={int(member.sum()):,})",
            zorder=2,
        )
    ax.scatter(
        sample.loc[in_box, "pmra"],
        sample.loc[in_box, "pmdec"],
        s=18,
        facecolors="none",
        edgecolors="k",
        linewidths=0.6,
        label=f"Hyades-like window (N={n_box:,})",
        zorder=4,
    )
    ax.add_patch(
        plt.Rectangle(
            (80, -60),
            60,
            60,
            fill=False,
            edgecolor="k",
            lw=1.2,
        )
    )
    ax.set_xlim(-200, 250)
    ax.set_ylim(-200, 150)
    ax.set_xlabel(r"$\mu_{\alpha*}$ (mas yr$^{-1}$)")
    ax.set_ylabel(r"$\mu_{\delta}$ (mas yr$^{-1}$)")
    ax.set_title("Local volume: window vs HDBSCAN")
    ax.legend(loc="upper right", fontsize=8, frameon=True)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "pm_window_vs_hdbscan.png", dpi=160)
    plt.close(fig)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
