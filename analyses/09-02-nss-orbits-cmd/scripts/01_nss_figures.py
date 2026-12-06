#!/usr/bin/env python3
"""Export NSS-orbit vs RUWE CMD figures from cached Phase-3 sample."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample


def main() -> None:
    paths = analysis_paths("09-02-nss-orbits-cmd")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    if not paths.sample_parquet_path.is_file():
        raise FileNotFoundError(
            f"Missing {paths.sample_parquet_path}; run scripts/build_phase3_analyses.py"
        )

    nss = add_absolute_g_mag(load_sample(paths.sample_parquet_path))
    poc = add_absolute_g_mag(load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path))
    high_ruwe = poc.loc[poc["ruwe"].notna() & (poc["ruwe"] > 1.4)]

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), sharex=True, sharey=True)
    plot_cmd(
        poc["bp_rp"],
        poc["absolute_g_mag"],
        ax=axes[0],
        gridsize=70,
        mincnt=2,
        title=rf"High RUWE proxy ($N={len(high_ruwe):,}$)",
        xlim=(-0.5, 3.5),
        ylim=(-2, 14),
    )
    axes[0].scatter(
        high_ruwe["bp_rp"], high_ruwe["absolute_g_mag"], s=4, c="tomato", alpha=0.25, label="RUWE>1.4"
    )
    axes[0].legend(loc="lower left", fontsize=8)
    plot_cmd(
        poc["bp_rp"],
        poc["absolute_g_mag"],
        ax=axes[1],
        gridsize=70,
        mincnt=2,
        title=rf"NSS two-body orbits ($N={len(nss):,}$)",
        xlim=(-0.5, 3.5),
        ylim=(-2, 14),
    )
    axes[1].scatter(nss["bp_rp"], nss["absolute_g_mag"], s=8, c="C0", alpha=0.45, label="NSS orbit")
    axes[1].legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    cmd_out = fig_dir / "cmd_nss_vs_ruwe.png"
    fig.savefig(cmd_out, dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.hist(
        np.log10(nss["period"].astype(float).clip(lower=1e-3)),
        bins=40,
        histtype="step",
        lw=1.8,
        label="NSS period",
    )
    ax.set_xlabel(r"$\log_{10}(P/\mathrm{day})$")
    ax.set_ylabel("star count")
    ax.set_title("NSS orbital period distribution")
    ax.legend()
    fig.tight_layout()
    hist_out = fig_dir / "nss_period_hist.png"
    fig.savefig(hist_out, dpi=160)
    plt.close(fig)

    meta = {
        "figures": ["cmd_nss_vs_ruwe.png", "nss_period_hist.png"],
        "n_nss": len(nss),
        "n_high_ruwe": len(high_ruwe),
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Wrote {cmd_out.name}, {hist_out.name}")


if __name__ == "__main__":
    main()
