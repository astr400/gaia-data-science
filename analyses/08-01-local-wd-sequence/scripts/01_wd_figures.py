#!/usr/bin/env python3
"""Export local white-dwarf sequence figures for Part III Chapter 3."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample


def main() -> None:
    paths = analysis_paths("08-01-local-wd-sequence")
    vol = analysis_paths("03-volume-limited-cmd")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    paths.cache_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    sample = add_absolute_g_mag(load_sample(vol.sample_parquet_path))
    wd_mask = (
        (sample["bp_rp"] > -0.5)
        & (sample["bp_rp"] < 1.0)
        & (sample["absolute_g_mag"] > 10.0)
        & (sample["absolute_g_mag"] < 15.0)
        & (sample["absolute_g_mag"] > 9.0 + 4.5 * sample["bp_rp"])
    )
    wd = sample.loc[wd_mask].copy()
    wd.to_parquet(paths.sample_parquet_path, index=False)

    fig, ax = plot_cmd(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        gridsize=70,
        mincnt=2,
        xlim=(-0.6, 3.5),
        ylim=(-1, 16),
        title=rf"Local volume CMD with WD box ($N={len(sample):,}$)",
    )
    ax.scatter(
        wd["bp_rp"],
        wd["absolute_g_mag"],
        s=12,
        c="C1",
        alpha=0.7,
        label=f"WD box (N={len(wd):,})",
    )
    ax.legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    highlight = fig_dir / "cmd_local_wd_highlight.png"
    fig.savefig(highlight, dpi=160, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plot_cmd(
        wd["bp_rp"],
        wd["absolute_g_mag"],
        gridsize=40,
        mincnt=1,
        xlim=(-0.5, 1.2),
        ylim=(9.5, 15.5),
        title=rf"Local WD sequence zoom ($N={len(wd):,}$)",
    )
    fig.tight_layout()
    zoom = fig_dir / "cmd_wd_zoom.png"
    fig.savefig(zoom, dpi=160, bbox_inches="tight")
    plt.close(fig)

    meta = {
        "figures": ["cmd_local_wd_highlight.png", "cmd_wd_zoom.png"],
        "n_parent": len(sample),
        "n_wd": len(wd),
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Wrote {highlight.name}, {zoom.name} (WD N={len(wd)})")


if __name__ == "__main__":
    main()
