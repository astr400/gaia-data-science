#!/usr/bin/env python3
"""Equal-N parent draws: HEALPix pixels vs source_id window vs |b| strata."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.ml_splits import source_id_to_healpix
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

SEED = 0
TARGET_N = 40_000


def hyades_like(frame: pd.DataFrame) -> pd.Series:
    return (
        (frame["parallax"] > 15)
        & (frame["parallax"] < 30)
        & (frame["pmra"] > 80)
        & (frame["pmra"] < 140)
        & (frame["pmdec"] > -60)
        & (frame["pmdec"] < 0)
    )


def healpix_draw(frame: pd.DataFrame, n: int, rng: np.random.Generator) -> pd.DataFrame:
    pix = source_id_to_healpix(frame["source_id"])
    unique = np.unique(pix)
    rng.shuffle(unique)
    chosen: list[int] = []
    count = 0
    for p in unique:
        m = int((pix == p).sum())
        if count + m > n and chosen:
            break
        chosen.append(int(p))
        count += m
        if count >= n:
            break
    mask = np.isin(pix, np.asarray(chosen, dtype=np.int64))
    out = frame.loc[mask].reset_index(drop=True)
    if len(out) > n:
        out = out.sample(n=n, random_state=int(rng.integers(0, 1_000_000))).reset_index(drop=True)
    return out


def source_id_window(frame: pd.DataFrame, n: int, rng: np.random.Generator) -> pd.DataFrame:
    ordered = frame.sort_values("source_id").reset_index(drop=True)
    start = int(rng.integers(0, max(len(ordered) - n, 1)))
    return ordered.iloc[start : start + n].reset_index(drop=True)


def latitude_stratified(frame: pd.DataFrame, n: int, rng: np.random.Generator) -> pd.DataFrame:
    abs_b = frame["b"].abs()
    edges = [0, 10, 20, 40, 90]
    bands = pd.cut(abs_b, bins=edges, include_lowest=True)
    per = n // (len(edges) - 1)
    parts = []
    for band in bands.cat.categories:
        pool = frame.loc[bands == band]
        take = min(per, len(pool))
        if take == 0:
            continue
        parts.append(pool.sample(n=take, random_state=int(rng.integers(0, 1_000_000))))
    out = pd.concat(parts, ignore_index=True)
    if len(out) > n:
        out = out.sample(n=n, random_state=int(rng.integers(0, 1_000_000))).reset_index(drop=True)
    return out


def metrics(frame: pd.DataFrame) -> dict[str, float]:
    return {
        "n": int(len(frame)),
        "plane_frac_absb_lt10": float((frame["b"].abs() < 10).mean()),
        "bp_rp_median": float(frame["bp_rp"].median()),
        "absolute_g_mag_median": float(frame["absolute_g_mag"].median()),
        "hyades_like_n": int(hyades_like(frame).sum()),
        "ruwe_gt_1p4_frac": float((pd.to_numeric(frame["ruwe"], errors="coerce") > 1.4).mean()),
    }


def main() -> None:
    paths = analysis_paths("19-02-parent-design-variance")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    rng = np.random.default_rng(SEED)

    parent = add_absolute_g_mag(
        load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    )
    parent = parent.dropna(subset=["bp_rp", "absolute_g_mag", "pmra", "pmdec", "parallax", "b"]).copy()
    n = min(TARGET_N, len(parent))

    t0 = time.perf_counter()
    draws = {
        "healpix_pixels": healpix_draw(parent, n, rng),
        "source_id_window": source_id_window(parent, n, rng),
        "latitude_strata": latitude_stratified(parent, n, rng),
    }
    elapsed = time.perf_counter() - t0
    stats = {name: metrics(frame) for name, frame in draws.items()}

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.5), constrained_layout=True)
    for ax, (name, frame) in zip(axes, draws.items(), strict=True):
        plot_cmd(
            frame["bp_rp"],
            frame["absolute_g_mag"],
            ax=ax,
            gridsize=50,
            title=f"{name}\n$N={len(frame):,}$ plane={stats[name]['plane_frac_absb_lt10']:.2f}",
            mincnt=2,
        )
    fig.savefig(paths.img_dir / "cmd_three_designs.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    labels = list(stats)
    plane = [stats[k]["plane_frac_absb_lt10"] for k in labels]
    hyades = [stats[k]["hyades_like_n"] for k in labels]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), constrained_layout=True)
    axes[0].bar(labels, plane, color=["C0", "C1", "C2"])
    axes[0].set_ylabel(r"Fraction $|b|<10^\circ$")
    axes[0].tick_params(axis="x", rotation=20)
    axes[0].set_title("Plane weight by design")
    axes[1].bar(labels, hyades, color=["C0", "C1", "C2"])
    axes[1].set_ylabel("Hyades-like window $N$")
    axes[1].tick_params(axis="x", rotation=20)
    axes[1].set_title("Localised population recovery")
    fig.savefig(paths.img_dir / "design_summary_bars.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    plane_spread = float(max(plane) - min(plane))
    hyades_spread = float(max(hyades) - min(hyades))
    verdict = "support" if plane_spread > 0.05 or hyades_spread >= 1 else "cut"

    summary = {
        "avenue": "selection parent draw design",
        "device": "cpu",
        "elapsed_s": round(elapsed, 3),
        "target_n": n,
        "n_parent": int(len(parent)),
        "designs": stats,
        "plane_frac_spread": plane_spread,
        "hyades_like_n_spread": hyades_spread,
        "verdict": verdict,
        "note": "Draws are equal-N resamples of the HEALPix cluster parent, not independent catalogue fetches.",
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
