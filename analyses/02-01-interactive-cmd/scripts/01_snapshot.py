#!/usr/bin/env python3
"""Export a static CMD snapshot for the 02-01-interactive-cmd writeup."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.cmd_filters import apply_cmd_exploration_cuts
from gaia_common.paths import analysis_paths
from gaia_common.plotting import annotate_cmd_ridges, configure_plots, plot_cmd
from gaia_common.sample import load_sample


def main() -> None:
    paths = analysis_paths("02-01-interactive-cmd")
    poc = analysis_paths("01-poc-hr-diagram")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    raw = add_absolute_g_mag(load_sample(poc.sample_parquet_path))
    snap = apply_cmd_exploration_cuts(
        raw,
        parallax_over_error_min=10.0,
        ruwe_max=1.4,
        parallax_min_mas=0.0,
        g_mag_max=20.0,
        colour_error_max=0.05,
    )
    fig, ax = plot_cmd(
        snap["bp_rp"],
        snap["absolute_g_mag"],
        gridsize=120,
        mincnt=3,
        title=rf"CMD snapshot (poe≥10, RUWE≤1.4, $N={len(snap):,}$)",
    )
    annotate_cmd_ridges(ax)
    fig.tight_layout()
    for dest in (
        paths.img_dir / "cmd_interactive_snapshot.png",
        paths.img_dir / "cmd_interactive_snapshot.png",
    ):
        fig.savefig(dest, dpi=160)
    plt.close(fig)
    print(f"snapshot N={len(snap)} → {paths.img_dir}")


if __name__ == "__main__":
    main()
