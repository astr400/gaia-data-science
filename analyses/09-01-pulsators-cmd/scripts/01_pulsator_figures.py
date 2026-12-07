#!/usr/bin/env python3
"""Export pulsator CMD / P–L / Wesenheit figures from cached Phase-3 sample."""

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

# Gaia G, BP−RP Wesenheit coefficient (Ripepi et al. 2019–style convention).
WESENHEIT_R = 1.90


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
    poc = add_absolute_g_mag(
        load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    )

    g = frame["phot_g_mean_mag"].astype(float)
    bp_rp = frame["bp_rp"].astype(float)
    # Absolute Wesenheit: same distance modulus as M_G, reddening-free colour combo.
    frame = frame.copy()
    frame["w_g_bprp"] = (
        g
        - WESENHEIT_R * bp_rp
        + 5.0 * np.log10(frame["parallax"].astype(float))
        - 10.0
    )

    fig, axes = plt.subplots(1, 3, figsize=(16.5, 6.0), constrained_layout=True)
    plot_cmd(
        poc["bp_rp"],
        poc["absolute_g_mag"],
        ax=axes[0],
        gridsize=80,
        mincnt=2,
        title="Gaia DR4 field CMD",
        xlim=(-0.5, 3.5),
        ylim=(-4.5, 14),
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
    axes[0].legend(loc="lower left", fontsize=8, framealpha=0.9)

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
    axes[1].set_title(r"$M_G$ vs period")
    axes[1].legend(loc="upper right", fontsize=8, framealpha=0.9)

    for fam, color, marker in [("Cepheid", "C3", "o"), ("RRLyrae", "C1", "s")]:
        sub = frame.loc[frame["var_family"] == fam]
        axes[2].scatter(
            sub["period_day"],
            sub["w_g_bprp"],
            s=12,
            c=color,
            alpha=0.55,
            marker=marker,
            label=fam,
        )
    axes[2].set_xscale("log")
    axes[2].set_xlabel(r"Period (day)")
    axes[2].set_ylabel(rf"$W_{{G,\mathrm{{BP}}-\mathrm{{RP}}}}=M_G-{WESENHEIT_R}(\mathrm{{BP}}-\mathrm{{RP}})$")
    axes[2].invert_yaxis()
    axes[2].set_title("Absolute Wesenheit vs period")
    axes[2].legend(loc="upper right", fontsize=8, framealpha=0.9)

    out = fig_dir / "cmd_pulsators_pl.png"
    fig.savefig(out, dpi=160, bbox_inches="tight")
    plt.close(fig)

    cep = frame.loc[frame["var_family"] == "Cepheid"]
    meta = {
        "figures": ["cmd_pulsators_pl.png"],
        "n": len(frame),
        "n_cep": int((frame["var_family"] == "Cepheid").sum()),
        "n_rr": int((frame["var_family"] == "RRLyrae").sum()),
        "wesenheit_r": WESENHEIT_R,
        "cep_mg_scatter": float(cep["absolute_g_mag"].std()) if len(cep) else None,
        "cep_w_scatter": float(cep["w_g_bprp"].std()) if len(cep) else None,
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
