#!/usr/bin/env python3
"""Export pulsator CMD / P–L figures from cached Phase-3 sample."""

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
    paths = analysis_paths("09-01-pulsators-cmd")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    if not paths.sample_parquet_path.is_file():
        raise FileNotFoundError(
            f"Missing {paths.sample_parquet_path}; run scripts/build_phase3_analyses.py"
        )

    frame = add_absolute_g_mag(load_sample(paths.sample_parquet_path))
    poc = add_absolute_g_mag(load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path))

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
    plot_cmd(
        poc["bp_rp"],
        poc["absolute_g_mag"],
        ax=axes[0],
        gridsize=80,
        mincnt=2,
        title="POC field CMD",
        xlim=(-0.5, 3.5),
        ylim=(-4, 14),
    )
    for fam, color in [("Cepheid", "C3"), ("RRLyrae", "C1")]:
        sub = frame.loc[frame["var_family"] == fam]
        axes[0].scatter(
            sub["bp_rp"],
            sub["absolute_g_mag"],
            s=10,
            c=color,
            alpha=0.55,
            label=f"{fam} (N={len(sub):,})",
        )
    axes[0].legend(loc="lower left", fontsize=8)
    for fam, color, marker in [("Cepheid", "C3", "o"), ("RRLyrae", "C1", "s")]:
        sub = frame.loc[frame["var_family"] == fam]
        axes[1].scatter(
            sub["period_day"],
            sub["absolute_g_mag"],
            s=12,
            c=color,
            alpha=0.55,
            marker=marker,
            label=fam,
        )
    axes[1].set_xscale("log")
    axes[1].set_xlabel(r"Period (day)")
    axes[1].set_ylabel(r"$M_G$ (mag)")
    axes[1].invert_yaxis()
    axes[1].set_title("Period–luminosity sketch")
    axes[1].legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    out = fig_dir / "cmd_pulsators_pl.png"
    fig.savefig(out, dpi=160)
    plt.close(fig)

    meta = {
        "figures": ["cmd_pulsators_pl.png"],
        "n": len(frame),
        "n_cep": int((frame["var_family"] == "Cepheid").sum()),
        "n_rr": int((frame["var_family"] == "RRLyrae").sum()),
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
