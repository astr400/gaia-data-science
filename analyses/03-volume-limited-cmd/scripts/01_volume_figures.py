#!/usr/bin/env python3
"""Export volume-limited vs field CMD contrast, including blended hygiene."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import annotate_cmd_ridges, configure_plots, plot_cmd
from gaia_common.sample import load_sample


def main() -> None:
    paths = analysis_paths("03-volume-limited-cmd")
    poc = analysis_paths("01-poc-hr-diagram")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    if not paths.sample_parquet_path.is_file():
        raise FileNotFoundError(
            f"Missing volume sample at {paths.sample_parquet_path}; "
            "run scripts/build_phase1_analyses.py first."
        )

    sample = add_absolute_g_mag(load_sample(paths.sample_parquet_path))
    poc_sample = add_absolute_g_mag(load_sample(poc.sample_parquet_path))

    blended = sample["blended"]
    if blended.dtype == object or str(blended.dtype) == "string":
        is_blended = blended.astype(str).str.lower().isin({"true", "1", "t", "yes"})
    else:
        is_blended = blended.fillna(False).astype(bool)
    clean = sample.loc[~is_blended].copy()
    n_blended = int(is_blended.sum())

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
    plot_cmd(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        ax=axes[0],
        gridsize=60,
        title=rf"Volume-limited $\varpi>10$ mas ($N={len(sample):,}$)",
        ylim=(-1, 16),
    )
    annotate_cmd_ridges(axes[0])
    plot_cmd(
        poc_sample["bp_rp"],
        poc_sample["absolute_g_mag"],
        ax=axes[1],
        gridsize=80,
        title=rf"Field sample ($N={len(poc_sample):,}$)",
    )
    fig.tight_layout()
    out = fig_dir / "cmd_volume_vs_poc.png"
    fig.savefig(out, dpi=160, bbox_inches="tight")
    plt.close(fig)

    # Blended hygiene: strip the faint red bridge between WD and faint MS.
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), sharex=True, sharey=True)
    plot_cmd(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        ax=axes[0],
        gridsize=60,
        mincnt=2,
        title=rf"All volume ($N={len(sample):,}$)",
        xlim=(-0.5, 3.5),
        ylim=(-1, 16),
    )
    plot_cmd(
        clean["bp_rp"],
        clean["absolute_g_mag"],
        ax=axes[1],
        gridsize=60,
        mincnt=2,
        title=rf"blended = False ($N={len(clean):,}$)",
        xlim=(-0.5, 3.5),
        ylim=(-1, 16),
    )
    fig.suptitle(
        rf"Local volume: blended flag removes $N={n_blended:,}$ crowded sources",
        fontsize=11,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    blend_out = fig_dir / "cmd_volume_blended.png"
    fig.savefig(blend_out, dpi=160, bbox_inches="tight")
    plt.close(fig)

    meta = {
        "figures": ["cmd_volume_vs_poc.png", "cmd_volume_blended.png"],
        "n_volume": len(sample),
        "n_poc": len(poc_sample),
        "n_blended": n_blended,
        "n_unblended": len(clean),
        "parallax_floor_mas": 10.0,
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Wrote {out.name}, {blend_out.name} (blended={n_blended})")


if __name__ == "__main__":
    main()
