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

SEED = 0  # seed for the representative CMD panel
N_SEEDS = 50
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


DESIGNS = {
    "healpix_pixels": healpix_draw,
    "source_id_window": source_id_window,
    "latitude_strata": latitude_stratified,
}
# latitude_strata fixes the plane fraction at 1/4 by construction.
ENGINEERED_PLANE = {"latitude_strata"}


def draw_all(parent: pd.DataFrame, n: int, seed: int) -> dict[str, pd.DataFrame]:
    """One seed: the three designs drawn in a fixed order from one generator."""
    rng = np.random.default_rng(seed)
    return {name: fn(parent, n, rng) for name, fn in DESIGNS.items()}


def _parent_provenance() -> dict[str, object]:
    manifest = analysis_paths("01-poc-hr-diagram").manifest_path
    if not manifest.is_file():
        return {}
    meta = json.loads(manifest.read_text())
    return {
        "parent_manifest": "01-poc-hr-diagram/manifest.json",
        "parent_sha256": meta.get("sha256"),
        "parent_n_rows": meta.get("n_rows"),
        "parent_sample_fraction": meta.get("sample_fraction"),
    }


def _strip_panel(
    ax,
    per_seed: dict[str, dict[str, list[float]]],
    key: str,
    reference: float,
    ylabel: str,
    title: str,
    rng: np.random.Generator,
    engineered: set[str],
    legend_loc: str = "upper right",
) -> None:
    ink, muted = "#2a4d8f", "#9aa0a6"
    labels = list(per_seed)
    for i, name in enumerate(labels):
        vals = np.asarray(per_seed[name][key])
        colour = muted if name in engineered else ink
        jitter = rng.uniform(-0.18, 0.18, size=len(vals))
        ax.scatter(i + jitter, vals, s=14, color=colour, alpha=0.75, linewidths=0, zorder=3)
        ax.hlines(np.median(vals), i - 0.3, i + 0.3, color="#202124", lw=2, zorder=4)
        if name in engineered:
            ax.annotate(
                "fixed by\nconstruction",
                (i, vals.max()),
                xytext=(0, 8),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
                color="#5f6368",
            )
    ax.axhline(reference, color="#5f6368", lw=1, ls="--", zorder=2, label="full parent")
    ax.plot([], [], color="#202124", lw=2, label="median of seeds")
    ax.legend(loc=legend_loc, fontsize=8, frameon=True, framealpha=0.9)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels([lbl.replace("_", "\n") for lbl in labels])
    ax.set_xlim(-0.6, len(labels) - 0.4)
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=11)


def main() -> None:
    paths = analysis_paths("19-02-parent-design-variance")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    parent = add_absolute_g_mag(
        load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    )
    parent = parent.dropna(subset=["bp_rp", "absolute_g_mag", "pmra", "pmdec", "parallax", "b"]).copy()
    n = min(TARGET_N, len(parent))
    parent_stats = metrics(parent)

    t0 = time.perf_counter()
    per_seed: dict[str, dict[str, list[float]]] = {
        name: {"plane_frac_absb_lt10": [], "ruwe_gt_1p4_frac": [], "hyades_like_n": [], "n": []}
        for name in DESIGNS
    }
    example: dict[str, pd.DataFrame] = {}
    for seed in range(N_SEEDS):
        draws = draw_all(parent, n, seed)
        if seed == SEED:
            example = draws
        for name, frame in draws.items():
            m = metrics(frame)
            for key in per_seed[name]:
                per_seed[name][key].append(m[key])
    elapsed = time.perf_counter() - t0
    example_stats = {name: metrics(frame) for name, frame in example.items()}

    # Representative CMDs (seed SEED): morphology barely moves between designs.
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.5), constrained_layout=True)
    for ax, (name, frame) in zip(axes, example.items(), strict=True):
        plot_cmd(
            frame["bp_rp"],
            frame["absolute_g_mag"],
            ax=ax,
            gridsize=50,
            title=(
                f"{name} (seed {SEED})\n$N={len(frame):,}$  "
                f"plane={example_stats[name]['plane_frac_absb_lt10']:.2f}"
            ),
            mincnt=2,
        )
    fig.savefig(paths.img_dir / "cmd_three_designs.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # Across-seed distributions: a plane-locked tracer vs a near-isotropic flag.
    jitter_rng = np.random.default_rng(12345)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), constrained_layout=True)
    _strip_panel(
        axes[0],
        per_seed,
        "plane_frac_absb_lt10",
        parent_stats["plane_frac_absb_lt10"],
        r"Fraction with $|b|<10^\circ$",
        r"(a) Plane fraction",
        jitter_rng,
        ENGINEERED_PLANE,
    )
    axes[0].set_ylim(-0.03, 1.08)
    _strip_panel(
        axes[1],
        per_seed,
        "ruwe_gt_1p4_frac",
        parent_stats["ruwe_gt_1p4_frac"],
        r"Fraction with RUWE $>1.4$",
        r"(b) RUWE $>1.4$ fraction",
        jitter_rng,
        set(),
        legend_loc="lower right",
    )
    axes[1].set_ylim(0, None)
    fig.suptitle(
        f"Equal-$N={n:,}$ resamples of the field parent, {N_SEEDS} seeds per design",
        fontsize=11,
    )
    fig.savefig(paths.img_dir / "design_summary_bars.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    def _summ(vals: list[float]) -> dict[str, float]:
        arr = np.asarray(vals, dtype=float)
        return {
            "mean": float(arr.mean()),
            "sd": float(arr.std(ddof=1)),
            "min": float(arr.min()),
            "max": float(arr.max()),
            "median": float(np.median(arr)),
        }

    p_plane = parent_stats["plane_frac_absb_lt10"]
    p_ruwe = parent_stats["ruwe_gt_1p4_frac"]
    srs_sd = {
        "plane_frac_absb_lt10": float(np.sqrt(p_plane * (1 - p_plane) / n)),
        "ruwe_gt_1p4_frac": float(np.sqrt(p_ruwe * (1 - p_ruwe) / n)),
    }
    designs_summary: dict[str, dict[str, object]] = {}
    for name, vals in per_seed.items():
        entry: dict[str, object] = {
            "n_mean": float(np.mean(vals["n"])),
            "plane_frac_absb_lt10": _summ(vals["plane_frac_absb_lt10"]),
            "ruwe_gt_1p4_frac": _summ(vals["ruwe_gt_1p4_frac"]),
            "hyades_like_n": _summ(vals["hyades_like_n"]),
            "hyades_like_n_counts": np.bincount(np.asarray(vals["hyades_like_n"], dtype=int)).tolist(),
        }
        for key, sd0 in srs_sd.items():
            sd = entry[key]["sd"]  # type: ignore[index]
            engineered = name in ENGINEERED_PLANE and key == "plane_frac_absb_lt10"
            entry[f"deff_{key}"] = None if engineered else float((sd / sd0) ** 2)
        designs_summary[name] = entry

    # Verdict: does a free (non-engineered) design inflate plane-fraction
    # variance well beyond simple random sampling of the same N?
    deff_plane_free = [
        designs_summary[k]["deff_plane_frac_absb_lt10"]
        for k in DESIGNS
        if k not in ENGINEERED_PLANE
    ]
    verdict = "support" if max(deff_plane_free) > 4 else "cut"  # type: ignore[type-var]

    hy_parent = int(hyades_like(parent).sum())
    summary = {
        "avenue": "selection parent draw design",
        "device": "cpu",
        "elapsed_s": round(elapsed, 3),
        "target_n": n,
        "n_seeds": N_SEEDS,
        "example_seed": SEED,
        "n_parent": int(len(parent)),
        **_parent_provenance(),
        "parent_metrics": parent_stats,
        "srs_sd_at_target_n": srs_sd,
        "designs": designs_summary,
        "example_seed_designs": example_stats,
        "hyades_like_expected_per_draw": hy_parent * n / len(parent),
        "verdict_rule": "support if any non-engineered design has plane-fraction deff > 4 vs SRS at target_n",
        "verdict": verdict,
        "note": (
            "Draws are equal-N resamples of the HEALPix cluster parent, not independent "
            "catalogue fetches. latitude_strata fixes the plane fraction at 0.25 by construction. "
            "Hyades-like counts are Poisson with mean ~1 per draw and are not a design diagnostic."
        ),
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: summary[k] for k in ("n_parent", "n_seeds", "verdict")}, indent=2))
    for name, entry in designs_summary.items():
        print(
            name,
            "plane", {k: round(v, 4) for k, v in entry["plane_frac_absb_lt10"].items()},  # type: ignore[union-attr]
            "ruwe", {k: round(v, 4) for k, v in entry["ruwe_gt_1p4_frac"].items()},  # type: ignore[union-attr]
            "deff", entry["deff_plane_frac_absb_lt10"], entry["deff_ruwe_gt_1p4_frac"],
        )


if __name__ == "__main__":
    main()
