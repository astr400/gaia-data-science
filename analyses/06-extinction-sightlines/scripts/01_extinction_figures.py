#!/usr/bin/env python3
"""Export plane vs high-latitude CMD / colour figures for the extinction chapter."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd


def main() -> None:
    paths = analysis_paths("06-extinction-sightlines")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    plane_path = paths.cache_dir / "plane_sample.parquet"
    pole_path = paths.cache_dir / "pole_sample.parquet"
    if not plane_path.is_file() or not pole_path.is_file():
        raise FileNotFoundError(
            f"Missing plane/pole caches under {paths.cache_dir}; "
            "run scripts/build_phase1_analyses.py first."
        )

    plane = add_absolute_g_mag(pd.read_parquet(plane_path))
    pole = add_absolute_g_mag(pd.read_parquet(pole_path))

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), sharex=True, sharey=True)
    plot_cmd(
        plane["bp_rp"],
        plane["absolute_g_mag"],
        ax=axes[0],
        gridsize=60,
        title=rf"Plane $|b|<10$ (N={len(plane):,})",
    )
    plot_cmd(
        pole["bp_rp"],
        pole["absolute_g_mag"],
        ax=axes[1],
        gridsize=60,
        title=rf"High lat. $|b|>50$ (N={len(pole):,})",
    )
    fig.tight_layout()
    cmd_out = fig_dir / "cmd_plane_vs_pole.png"
    fig.savefig(cmd_out, dpi=160, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.hist(
        plane["bp_rp"],
        bins=60,
        range=(-0.5, 4),
        histtype="step",
        density=True,
        label="plane",
        lw=1.8,
    )
    ax.hist(
        pole["bp_rp"],
        bins=60,
        range=(-0.5, 4),
        histtype="step",
        density=True,
        label=r"$|b|>50$",
        lw=1.8,
    )
    ax.set_xlabel(r"$\mathrm{BP}-\mathrm{RP}$ (mag)")
    ax.set_ylabel(r"density (mag$^{-1}$)")
    ax.set_title(r"Colour distributions (normalised)")
    ax.legend()
    fig.tight_layout()
    hist_out = fig_dir / "colour_hist_plane_vs_pole.png"
    fig.savefig(hist_out, dpi=160, bbox_inches="tight")
    plt.close(fig)

    meta = {
        "figures": ["cmd_plane_vs_pole.png", "colour_hist_plane_vs_pole.png"],
        "n_plane": len(plane),
        "n_pole": len(pole),
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Wrote {cmd_out.name}, {hist_out.name}")


if __name__ == "__main__":
    main()
