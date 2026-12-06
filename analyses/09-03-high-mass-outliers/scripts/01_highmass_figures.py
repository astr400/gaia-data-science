#!/usr/bin/env python3
"""Export luminous / high-mass outlier CMD from cached Phase-3 sample."""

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
    paths = analysis_paths("09-03-high-mass-outliers")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    poc = analysis_paths("01-poc-hr-diagram")
    sample = add_absolute_g_mag(load_sample(poc.sample_parquet_path))
    luminous = sample.loc[
        (sample["absolute_g_mag"] < 0.0)
        & (sample["bp_rp"] < 1.5)
        & (sample["parallax_over_error"] >= 10)
    ].copy()
    paths.cache_dir.mkdir(parents=True, exist_ok=True)
    luminous.to_parquet(paths.sample_parquet_path, index=False)

    fig, ax = plot_cmd(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        gridsize=90,
        mincnt=2,
        xlim=(-0.6, 3.5),
        ylim=(-6, 12),
        title=f"Luminous outliers on POC CMD (N={len(luminous):,})",
    )
    ax.scatter(
        luminous["bp_rp"],
        luminous["absolute_g_mag"],
        s=14,
        c="C3",
        alpha=0.7,
        label=r"$M_G<0$, $BP-RP<1.5$",
    )
    ax.legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    out = fig_dir / "cmd_high_mass_outliers.png"
    fig.savefig(out, dpi=160)
    plt.close(fig)

    meta = {"figures": ["cmd_high_mass_outliers.png"], "n_outliers": len(luminous)}
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Wrote {out} (N={len(luminous)})")


if __name__ == "__main__":
    main()
