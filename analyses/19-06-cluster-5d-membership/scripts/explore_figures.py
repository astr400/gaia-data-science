#!/usr/bin/env python3
"""Pleiades + Upper Sco windows versus 5D HDBSCAN; membership N vs min_cluster_size."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import hdbscan
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots

SEED = 0
MIN_SIZES = (20, 40, 80, 120, 200)
FEATURE_COLS = ("l", "b", "parallax", "pmra", "pmdec")

FIELDS = {
    "pleiades": {
        "analysis": "07-open-cluster-cmd",
        "cone": "pleiades_cone.parquet",
        "window": lambda f: (
            (f["parallax"] > 5.5)
            & (f["parallax"] < 9.5)
            & (f["pmra"] > 10)
            & (f["pmra"] < 30)
            & (f["pmdec"] > -55)
            & (f["pmdec"] < -35)
        ),
    },
    "upper_sco": {
        "analysis": "08-03-young-association-cmd",
        "cone": "upper_sco_cone.parquet",
        "window": lambda f: (
            (f["parallax"] > 5.5)
            & (f["parallax"] < 9.0)
            & (f["pmra"] > -30)
            & (f["pmra"] < 5)
            & (f["pmdec"] > -40)
            & (f["pmdec"] < -10)
        ),
    },
}


def largest_cluster(labels: np.ndarray) -> np.ndarray:
    ids = [c for c in set(labels) if c >= 0]
    if not ids:
        return np.zeros(len(labels), dtype=bool)
    best = max(ids, key=lambda c: int((labels == c).sum()))
    return labels == best


def run_field(name: str, spec: dict) -> dict:
    parent = analysis_paths(spec["analysis"])
    cone = add_absolute_g_mag(pd.read_parquet(parent.cache_dir / spec["cone"]))
    cone = cone.dropna(subset=list(FEATURE_COLS)).copy()
    in_window = spec["window"](cone).to_numpy()
    feats = cone[list(FEATURE_COLS)].to_numpy(dtype=float)
    scaled = StandardScaler().fit_transform(feats)

    sweep = []
    mid_member = None
    for mcs in MIN_SIZES:
        labels = hdbscan.HDBSCAN(
            min_cluster_size=mcs,
            min_samples=max(5, mcs // 4),
            metric="euclidean",
        ).fit_predict(scaled)
        member = largest_cluster(labels)
        if mcs == 40:
            mid_member = member
        both = int(np.sum(member & in_window))
        sweep.append(
            {
                "min_cluster_size": mcs,
                "n_member": int(member.sum()),
                "n_noise": int((labels < 0).sum()),
                "n_clusters": int(len({c for c in set(labels) if c >= 0})),
                "n_overlap_window": both,
                "precision_vs_window": float(both / max(member.sum(), 1)),
                "recall_vs_window": float(both / max(in_window.sum(), 1)),
            }
        )

    gmm = GaussianMixture(n_components=2, covariance_type="full", random_state=SEED)
    gmm_lab = gmm.fit_predict(scaled)
    med_plx = float(cone.loc[in_window, "parallax"].median()) if in_window.any() else 7.0
    means_plx = []
    for k in range(2):
        m = gmm_lab == k
        means_plx.append(
            abs(float(cone.loc[m, "parallax"].median()) - med_plx) if m.any() else 1e9
        )
    gmm_member = gmm_lab == int(np.argmin(means_plx))
    if mid_member is None:
        mid_member = np.zeros(len(cone), dtype=bool)

    n_members = [row["n_member"] for row in sweep]
    n_spread = int(max(n_members) - min(n_members))
    return {
        "name": name,
        "cone": cone,
        "in_window": in_window,
        "mid_member": mid_member,
        "gmm_member": gmm_member,
        "sweep": sweep,
        "n_spread": n_spread,
        "n_window": int(in_window.sum()),
        "n_cone": int(len(cone)),
        "mid_overlap": int(np.sum(mid_member & in_window)),
        "gmm_n": int(gmm_member.sum()),
        "gmm_overlap": int(np.sum(gmm_member & in_window)),
    }


def main() -> None:
    paths = analysis_paths("19-06-cluster-5d-membership")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    t0 = time.perf_counter()
    results = {name: run_field(name, spec) for name, spec in FIELDS.items()}
    elapsed = time.perf_counter() - t0

    # Support if either field's membership N swings like a hard cut.
    max_spread = max(r["n_spread"] for r in results.values())
    max_rel = max(
        r["n_spread"] / max(r["n_window"], 1) for r in results.values()
    )
    verdict = "support" if max_spread >= 50 or max_rel >= 0.15 else "cut"

    fig, axes = plt.subplots(2, 3, figsize=(13.5, 8.5), constrained_layout=True)
    for row, name in enumerate(("pleiades", "upper_sco")):
        r = results[name]
        cone, win, mid = r["cone"], r["in_window"], r["mid_member"]
        axes[row, 0].scatter(cone["pmra"], cone["pmdec"], s=3, c="0.75", alpha=0.25, rasterized=True)
        axes[row, 0].scatter(
            cone.loc[win, "pmra"], cone.loc[win, "pmdec"], s=8, c="C0", alpha=0.65,
            label=rf"window ($N={r['n_window']:,}$)",
        )
        axes[row, 0].set_title(f"{name}: didactic window")
        axes[row, 0].set_xlabel(r"$\mu_{\alpha*}$")
        axes[row, 0].set_ylabel(r"$\mu_\delta$")
        axes[row, 0].legend(fontsize=7, frameon=False)

        axes[row, 1].scatter(cone["pmra"], cone["pmdec"], s=3, c="0.75", alpha=0.25, rasterized=True)
        axes[row, 1].scatter(
            cone.loc[mid, "pmra"], cone.loc[mid, "pmdec"], s=8, c="C1", alpha=0.65,
            label=rf"HDBSCAN mcs=40 ($N={int(mid.sum()):,}$)",
        )
        axes[row, 1].set_title(f"{name}: 5D HDBSCAN")
        axes[row, 1].set_xlabel(r"$\mu_{\alpha*}$")
        axes[row, 1].set_ylabel(r"$\mu_\delta$")
        axes[row, 1].legend(fontsize=7, frameon=False)

        axes[row, 2].plot(
            [s["min_cluster_size"] for s in r["sweep"]],
            [s["n_member"] for s in r["sweep"]],
            "o-",
            label="HDBSCAN $N$",
        )
        axes[row, 2].axhline(r["n_window"], color="C0", ls="--", label="window $N$")
        axes[row, 2].axhline(r["gmm_n"], color="C2", ls=":", label="GMM $N$")
        axes[row, 2].set_xlabel("min_cluster_size")
        axes[row, 2].set_ylabel("Membership $N$")
        axes[row, 2].set_title(rf"{name}: $N$ spread = {r['n_spread']}")
        axes[row, 2].legend(fontsize=7, frameon=False)
    fig.savefig(paths.img_dir / "pm_window_vs_hdbscan.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 5), constrained_layout=True)
    for ax, name in zip(axes, ("pleiades", "upper_sco"), strict=True):
        r = results[name]
        cone, mid = r["cone"], r["mid_member"]
        ax.scatter(cone["bp_rp"], cone["absolute_g_mag"], s=3, c="0.8", alpha=0.25, rasterized=True)
        ax.scatter(cone.loc[mid, "bp_rp"], cone.loc[mid, "absolute_g_mag"], s=10, c="C1", alpha=0.7)
        ax.set_xlim(-0.3, 3.5)
        ax.set_ylim(14, -2)
        ax.set_xlabel(r"$BP-RP$")
        ax.set_ylabel(r"$M_G$")
        ax.set_title(rf"{name} HDBSCAN CMD ($N={int(mid.sum()):,}$)")
    fig.savefig(paths.img_dir / "cmd_window_vs_hdbscan.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    summary = {
        "avenue": "3.2–3.4 5D HDBSCAN / mixtures",
        "device": "cpu",
        "elapsed_s": round(elapsed, 3),
        "fields": {
            name: {
                "n_cone": r["n_cone"],
                "n_window": r["n_window"],
                "n_member_spread": r["n_spread"],
                "mid_overlap": r["mid_overlap"],
                "gmm_n_member": r["gmm_n"],
                "gmm_overlap": r["gmm_overlap"],
                "sweep": r["sweep"],
            }
            for name, r in results.items()
        },
        "max_n_spread": max_spread,
        "max_relative_spread": float(max_rel),
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
