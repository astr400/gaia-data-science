#!/usr/bin/env python3
"""Export multi-class variability census figures from cached sample."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

FAMILY_COLORS = {
    "Cepheid": "C3",
    "RRLyrae": "C1",
    "EclipsingBinary": "C0",
    "YSO": "C2",
    "Flaring": "C4",
}


def main() -> None:
    paths = analysis_paths("15-01-variability-census")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    if not paths.sample_parquet_path.is_file():
        raise FileNotFoundError(
            f"Missing {paths.sample_parquet_path}; run scripts/build_variability_census.py"
        )

    frame = add_absolute_g_mag(load_sample(paths.sample_parquet_path))
    poc = add_absolute_g_mag(
        load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    )

    fig, ax = plt.subplots(figsize=(8.5, 7.0))
    plot_cmd(
        poc["bp_rp"],
        poc["absolute_g_mag"],
        ax=ax,
        gridsize=80,
        mincnt=2,
        title="Field CMD + variability classes",
        xlim=(-0.5, 3.5),
        ylim=(-4.5, 14),
    )
    for fam, color in FAMILY_COLORS.items():
        sub = frame.loc[frame["var_family"] == fam]
        if sub.empty:
            continue
        ax.scatter(
            sub["bp_rp"],
            sub["absolute_g_mag"],
            s=10,
            c=color,
            alpha=0.55,
            label=f"{fam} (N={len(sub):,})",
            zorder=3,
        )
    ax.legend(loc="lower left", fontsize=8, frameon=True)
    fig.tight_layout()
    out1 = fig_dir / "cmd_variability_classes.png"
    fig.savefig(out1, dpi=160)
    plt.close(fig)

    counts = frame["var_family"].value_counts().reindex(list(FAMILY_COLORS), fill_value=0)
    fig, ax = plt.subplots(figsize=(8.0, 4.8))
    ax.bar(
        counts.index.astype(str),
        counts.values,
        color=[FAMILY_COLORS[k] for k in counts.index],
        alpha=0.85,
    )
    ax.set_ylabel("Stars in capped subsample")
    ax.set_title("Variability class counts (fixed-N caps)")
    ax.tick_params(axis="x", rotation=25)
    for i, v in enumerate(counts.values):
        ax.text(i, v + max(counts.values) * 0.02, f"{int(v):,}", ha="center", fontsize=8)
    fig.tight_layout()
    out2 = fig_dir / "variability_class_counts.png"
    fig.savefig(out2, dpi=160)
    plt.close(fig)

    # |b| by class — disk (Cepheid/YSO) vs halo/thick-disk (RR Lyrae) contrast
    fig, ax = plt.subplots(figsize=(8.0, 5.2))
    abs_b_medians: dict[str, float] = {}
    for fam, color in FAMILY_COLORS.items():
        sub = frame.loc[frame["var_family"] == fam, "b"].dropna()
        if sub.empty:
            continue
        abs_b = sub.abs()
        abs_b_medians[fam] = float(abs_b.median())
        ax.hist(
            abs_b,
            bins=36,
            range=(0, 90),
            density=True,
            histtype="step",
            lw=1.8,
            color=color,
            label=f"{fam} (med={abs_b.median():.0f}°)",
            alpha=0.95,
        )
    ax.set_xlabel(r"$|b|$ (deg)")
    ax.set_ylabel("Density")
    ax.set_title(r"Galactic latitude $|b|$ by variability class")
    ax.legend(loc="upper right", fontsize=8, frameon=True)
    fig.tight_layout()
    out_b = fig_dir / "variability_abs_b_by_class.png"
    fig.savefig(out_b, dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.0, 6.0))
    for fam, color, marker in [
        ("Cepheid", "C3", "o"),
        ("RRLyrae", "C1", "s"),
        ("EclipsingBinary", "C0", "^"),
    ]:
        sub = frame.loc[
            (frame["var_family"] == fam)
            & frame["period_day"].notna()
            & (frame["period_day"] > 0)
        ]
        if sub.empty:
            continue
        ax.scatter(
            sub["period_day"],
            sub["absolute_g_mag"],
            s=12,
            c=color,
            alpha=0.5,
            marker=marker,
            label=fam,
        )
    ax.set_xscale("log")
    ax.set_xlabel("Period (day)")
    ax.set_ylabel(r"$M_G$ (mag)")
    ax.invert_yaxis()
    ax.set_title("Period–luminosity sketch by class")
    ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    out3 = fig_dir / "period_luminosity_classes.png"
    fig.savefig(out3, dpi=160)
    plt.close(fig)

    figures = [out1.name, out2.name, out_b.name, out3.name]
    (fig_dir / "export_meta.json").write_text(
        json.dumps(
            {
                "figures": figures,
                "n": int(len(frame)),
                "counts": {k: int(v) for k, v in counts.items()},
                "abs_b_median_deg": {
                    k: round(v, 1) for k, v in abs_b_medians.items()
                },
            },
            indent=2,
        )
        + "\n"
    )
    print(f"Wrote {', '.join(figures)}")


if __name__ == "__main__":
    main()
