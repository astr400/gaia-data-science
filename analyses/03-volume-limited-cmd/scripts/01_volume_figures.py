#!/usr/bin/env python3
"""Export volume-limited vs POC CMD contrast for the volume chapter."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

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

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
    plot_cmd(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        ax=axes[0],
        gridsize=60,
        title=rf"Volume-limited $\varpi>10$ mas (N={len(sample):,})",
        ylim=(-1, 16),
    )
    annotate_cmd_ridges(axes[0])
    plot_cmd(
        poc_sample["bp_rp"],
        poc_sample["absolute_g_mag"],
        ax=axes[1],
        gridsize=80,
        title=f"Field sample (N={len(poc_sample):,})",
    )
    fig.tight_layout()
    out = fig_dir / "cmd_volume_vs_poc.png"
    fig.savefig(out, dpi=160, bbox_inches="tight")
    plt.close(fig)

    meta = {
        "figures": ["cmd_volume_vs_poc.png"],
        "n_volume": len(sample),
        "n_poc": len(poc_sample),
        "parallax_floor_mas": 10.0,
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
