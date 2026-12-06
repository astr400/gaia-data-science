#!/usr/bin/env python3
"""Export observed vs extinction-corrected CMD figures."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample


def main() -> None:
    paths = analysis_paths("10-01-extinction-corrected-cmd")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    if not paths.sample_parquet_path.is_file():
        raise FileNotFoundError(f"Missing {paths.sample_parquet_path}")

    sample = load_sample(paths.sample_parquet_path)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), sharey=True)
    plot_cmd(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        ax=axes[0],
        gridsize=60,
        mincnt=2,
        title=rf"Observed ($N={len(sample):,}$)",
        xlim=(-0.5, 3.5),
        ylim=(-2, 14),
    )
    plot_cmd(
        sample["bp_rp_corr"],
        sample["absolute_g_mag_corr"],
        ax=axes[1],
        gridsize=60,
        mincnt=2,
        title=r"Extinction-corrected",
        xlim=(-0.5, 3.5),
        ylim=(-2, 14),
    )
    axes[1].set_xlabel(r"$(\mathrm{BP}-\mathrm{RP})_0$ (mag)")
    axes[1].set_ylabel(r"$M_{G,0}$ (mag)")
    fig.tight_layout()
    cmd_out = fig_dir / "cmd_obs_vs_corrected.png"
    fig.savefig(cmd_out, dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].hist(sample["ag"].astype(float), bins=50, range=(0, 4), histtype="step", lw=1.8)
    axes[0].set_xlabel(r"$A_G$ (mag)")
    axes[0].set_ylabel("star count")
    axes[0].set_title(r"Published $A_G$")
    axes[1].hist(
        sample["ebpminrp"].astype(float),
        bins=50,
        range=(0, 2),
        histtype="step",
        lw=1.8,
        color="C1",
    )
    axes[1].set_xlabel(r"$E(\mathrm{BP}-\mathrm{RP})$ (mag)")
    axes[1].set_ylabel("star count")
    axes[1].set_title(r"Published $E(\mathrm{BP}-\mathrm{RP})$")
    fig.tight_layout()
    hist_out = fig_dir / "extinction_params_hist.png"
    fig.savefig(hist_out, dpi=160)
    plt.close(fig)

    ag = sample["ag"].astype(float)
    meta = {
        "figures": ["cmd_obs_vs_corrected.png", "extinction_params_hist.png"],
        "n": len(sample),
        "ag_median": round(float(ag.median()), 3),
        "ag_p90": round(float(ag.quantile(0.9)), 3),
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Wrote {cmd_out.name}, {hist_out.name}")


if __name__ == "__main__":
    main()
