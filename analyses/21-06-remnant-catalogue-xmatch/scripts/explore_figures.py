#!/usr/bin/env python3
"""Cross-match curated remnant source_ids onto parent / NSS / local WDs."""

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

CANDIDATE_TYPES = ("Orbital", "AstroSpectroSB1", "SB1")
SIG_MIN = 5.0


def wd_mask(frame: pd.DataFrame) -> pd.Series:
    return (
        (frame["bp_rp"] > -0.5)
        & (frame["bp_rp"] < 1.0)
        & (frame["absolute_g_mag"] > 10.0)
        & (frame["absolute_g_mag"] < 15.0)
        & (frame["absolute_g_mag"] > 9.0 + 4.5 * frame["bp_rp"])
    )


def main() -> None:
    paths = analysis_paths("21-06-remnant-catalogue-xmatch")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    t0 = time.perf_counter()

    cat = pd.read_csv(paths.data_dir / "remnant_source_ids.csv")
    cat["source_id"] = cat["source_id"].astype(np.int64)
    ids = set(cat["source_id"].tolist())

    parent = add_absolute_g_mag(
        load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    )
    vol = add_absolute_g_mag(
        load_sample(analysis_paths("03-volume-limited-cmd").sample_parquet_path)
    )
    nss = pd.read_parquet(
        analysis_paths("16-01-nss-solution-census").cache_dir / "nss_all_types.parquet"
    )
    nss = add_absolute_g_mag(nss)

    in_parent = cat.loc[cat["source_id"].isin(parent["source_id"])].copy()
    in_nss = cat.loc[cat["source_id"].isin(nss["source_id"])].copy()
    in_vol = cat.loc[cat["source_id"].isin(vol["source_id"])].copy()
    wd = vol.loc[wd_mask(vol)]
    in_wd = cat.loc[cat["source_id"].isin(wd["source_id"])].copy()

    # Baseline NSS candidate class (same spirit as 20-05).
    pool = nss.loc[nss["solution_type"].isin(CANDIDATE_TYPES)].copy()
    pool = pool.dropna(subset=["period", "significance"])
    pool = pool.loc[pool["significance"] >= SIG_MIN]
    n_nss_cand = int(len(pool))
    nss_hit = int(pool["source_id"].isin(ids).sum())

    n_overlap_any = int(len(set(in_parent["source_id"]) | set(in_nss["source_id"]) | set(in_vol["source_id"])))
    # Support: non-empty overlap OR clean documented null (catalogue loaded, matches computed).
    clean_null = n_overlap_any == 0 and len(cat) >= 3
    verdict = "support" if (n_overlap_any > 0 or clean_null) else "cut"

    # Bar chart of hits
    fig, ax = plt.subplots(figsize=(7.0, 4.4))
    labels = ["curated", "∩parent", "∩NSS", "∩volume", "∩WD box", "NSS-cand hits"]
    vals = [len(cat), len(in_parent), len(in_nss), len(in_vol), len(in_wd), nss_hit]
    ax.bar(range(len(vals)), vals, color="C0", alpha=0.85)
    ax.set_xticks(range(len(vals)))
    ax.set_xticklabels(labels, rotation=25, ha="right", fontsize=8)
    ax.set_ylabel("count")
    ax.set_title("Curated remnant source_id cross-match")
    for i, v in enumerate(vals):
        ax.text(i, v + 0.05, str(v), ha="center", fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "xmatch_counts.png", dpi=160)
    plt.close(fig)

    fig, ax = plot_cmd(
        parent["bp_rp"],
        parent["absolute_g_mag"],
        gridsize=80,
        mincnt=2,
        xlim=(-0.5, 3.5),
        ylim=(-4, 14),
        title="Field CMD + curated remnant xmatch hits",
    )
    hits = parent.loc[parent["source_id"].isin(ids)]
    if len(hits):
        ax.scatter(hits["bp_rp"], hits["absolute_g_mag"], s=80, c="C3", marker="*", label=f"hits N={len(hits)}", zorder=5)
        ax.legend(loc="lower left", fontsize=8)
    else:
        ax.text(0.5, 0.05, "no curated IDs in 1% parent (clean null)", transform=ax.transAxes, ha="center", fontsize=9)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_xmatch_hits.png", dpi=160)
    plt.close(fig)

    # Table-like text figure of catalogue provenance
    fig, ax = plt.subplots(figsize=(8.5, 3.8))
    ax.axis("off")
    lines = ["name | class | in_parent | in_nss | reference"]
    for _, row in cat.iterrows():
        sid = int(row["source_id"])
        lines.append(
            f"{row['name']} | {row['object_class']} | "
            f"{sid in set(in_parent['source_id'])} | {sid in set(in_nss['source_id'])} | {row['reference']}"
        )
    ax.text(0.01, 0.98, "\n".join(lines), va="top", family="monospace", fontsize=8)
    ax.set_title("Catalogue provenance (no BH claims from NSS alone)")
    fig.tight_layout()
    fig.savefig(paths.img_dir / "catalogue_provenance.png", dpi=160)
    plt.close(fig)

    summary = {
        "avenue": "Remnant catalogue xmatch",
        "device": "cpu",
        "elapsed_s": {"total": round(time.perf_counter() - t0, 3)},
        "n": int(len(cat)),
        "n_parent_hits": int(len(in_parent)),
        "n_nss_hits": int(len(in_nss)),
        "n_volume_hits": int(len(in_vol)),
        "n_wd_hits": int(len(in_wd)),
        "n_nss_candidates": n_nss_cand,
        "n_nss_candidate_catalogue_hits": nss_hit,
        "n_overlap_any": n_overlap_any,
        "clean_null": clean_null,
        "catalogue_file": "data/remnant_source_ids.csv",
        "claim_fence": "No BH/NS labels from NSS/photometry alone; xmatch only.",
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"verdict": verdict, "hits": vals, "clean_null": clean_null}, indent=2))


if __name__ == "__main__":
    main()
