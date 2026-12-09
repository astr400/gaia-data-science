#!/usr/bin/env python3
"""Handbook-ready 5D membership bridge (Pleiades + Upper Sco); reuse 19-06 logic."""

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
    cone = cone.dropna(subset=list(FEATURE_COLS) + ["bp_rp", "absolute_g_mag"]).copy()
    in_window = spec["window"](cone).to_numpy()
    scaled = StandardScaler().fit_transform(cone[list(FEATURE_COLS)].to_numpy(dtype=float))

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
                "n_overlap_window": both,
                "precision_vs_window": float(both / max(member.sum(), 1)),
                "recall_vs_window": float(both / max(in_window.sum(), 1)),
            }
        )
    if mid_member is None:
        mid_member = np.zeros(len(cone), dtype=bool)
    n_members = [row["n_member"] for row in sweep]
    return {
        "name": name,
        "cone": cone,
        "in_window": in_window,
        "mid_member": mid_member,
        "sweep": sweep,
        "n_spread": int(max(n_members) - min(n_members)),
        "n_window": int(in_window.sum()),
    }


def main() -> None:
    paths = analysis_paths("21-03-5d-membership-bridge")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    t0 = time.perf_counter()

    fields = {name: run_field(name, spec) for name, spec in FIELDS.items()}
    max_spread = max(f["n_spread"] for f in fields.values())
    verdict = "support" if max_spread >= 200 else "cut"

    fig, axes = plt.subplots(1, 2, figsize=(11.0, 5.0))
    for ax, (name, res) in zip(axes, fields.items()):
        mcs = [r["min_cluster_size"] for r in res["sweep"]]
        ns = [r["n_member"] for r in res["sweep"]]
        ax.plot(mcs, ns, "o-", label="HDBSCAN N")
        ax.axhline(res["n_window"], color="k", ls="--", label=f"window N={res['n_window']}")
        ax.set_xlabel("min_cluster_size")
        ax.set_ylabel("membership N")
        ax.set_title(rf"{name} (spread={res['n_spread']})")
        ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "n_vs_min_cluster_size.png", dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.2))
    for ax, (name, res) in zip(axes, fields.items()):
        cone = res["cone"]
        win = res["in_window"]
        mid = res["mid_member"]
        ax.scatter(cone["bp_rp"], cone["absolute_g_mag"], s=3, c="0.8", alpha=0.25, label="cone")
        ax.scatter(cone.loc[win, "bp_rp"], cone.loc[win, "absolute_g_mag"], s=10, c="C0", alpha=0.5, label="window")
        ax.scatter(cone.loc[mid, "bp_rp"], cone.loc[mid, "absolute_g_mag"], s=12, c="C3", alpha=0.55, label="HDBSCAN mcs=40")
        ax.set_xlim(-0.3, 3.5)
        ax.set_ylim(-2, 12)
        ax.invert_yaxis()
        ax.set_xlabel(r"$BP-RP$")
        ax.set_ylabel(r"$M_G$")
        ax.set_title(name)
        ax.legend(fontsize=7, loc="lower left")
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_window_vs_hdbscan.png", dpi=160)
    plt.close(fig)

    summary = {
        "avenue": "5D membership handbook bridge",
        "device": "cpu",
        "elapsed_s": {"total": round(time.perf_counter() - t0, 3)},
        "n": int(sum(f["n_window"] for f in fields.values())),
        "fields": {
            name: {
                "n_window": res["n_window"],
                "n_spread": res["n_spread"],
                "sweep": res["sweep"],
            }
            for name, res in fields.items()
        },
        "max_n_spread": max_spread,
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"verdict": verdict, "spreads": {n: f["n_spread"] for n, f in fields.items()}}, indent=2))


if __name__ == "__main__":
    main()
