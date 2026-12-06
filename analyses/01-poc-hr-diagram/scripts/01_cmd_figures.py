#!/usr/bin/env python3
"""Export POC CMD / sky / threshold-EDA figures into writeup/figures/."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.cmd_filters import apply_cmd_exploration_cuts
from gaia_common.paths import analysis_paths
from gaia_common.plotting import annotate_cmd_ridges, configure_plots, plot_cmd
from gaia_common.sample import load_sample


def _save(fig, *dests) -> None:
    for dest in dests:
        dest.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(dest, dpi=160, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    paths = analysis_paths("01-poc-hr-diagram")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    sample = add_absolute_g_mag(load_sample(paths.sample_parquet_path))
    n = len(sample)

    fig, ax = plot_cmd(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        gridsize=140,
        mincnt=3,
        title=rf"Gaia DR4 POC CMD ($N={n:,}$)",
    )
    annotate_cmd_ridges(ax)
    ax.text(
        0.02,
        0.02,
        r"qualitative ridges — not isochrones",
        transform=ax.transAxes,
        fontsize=8,
        color="0.35",
        ha="left",
        va="bottom",
    )
    fig.tight_layout()
    _save(fig, fig_dir / "cmd_density.png", paths.img_dir / "cmd_density.png")

    # Threshold EDA: known ridges persist; selection reveals interesting structure.
    panels = [
        (
            "Baseline (parent POC)",
            sample,
            True,
        ),
        (
            r"Strict $\varpi/\sigma_\varpi\geq 20$",
            apply_cmd_exploration_cuts(
                sample,
                parallax_over_error_min=20.0,
                ruwe_max=None,
                colour_error_max=None,
            ),
            True,
        ),
        (
            r"High RUWE ($>1.4$) — binary/blend proxy",
            sample.loc[
                sample["ruwe"].notna() & (sample["ruwe"].astype(float) > 1.4)
            ].copy()
            if "ruwe" in sample.columns
            else sample.iloc[0:0].copy(),
            False,
        ),
        (
            r"Local volume ($\varpi > 5\,\mathrm{mas}$)",
            apply_cmd_exploration_cuts(
                sample,
                parallax_over_error_min=10.0,
                parallax_min_mas=5.0,
                ruwe_max=1.4,
                colour_error_max=0.05,
            ),
            True,
        ),
    ]

    fig, axes = plt.subplots(2, 2, figsize=(11.0, 10.0))
    for ax, (title, frame, label_ridges) in zip(axes.ravel(), panels):
        plot_cmd(
            frame["bp_rp"],
            frame["absolute_g_mag"],
            ax=ax,
            gridsize=90,
            mincnt=2 if len(frame) < 30_000 else 3,
            title=rf"{title} ($N={len(frame):,}$)",
        )
        if label_ridges and len(frame) > 500:
            annotate_cmd_ridges(ax, arrows=False)
        elif title.startswith("High RUWE"):
            ax.text(
                0.02,
                0.98,
                "stars above MS denser\n→ unresolved binaries / blends",
                transform=ax.transAxes,
                fontsize=8,
                va="top",
                color="0.15",
                bbox={
                    "boxstyle": "round,pad=0.25",
                    "facecolor": "white",
                    "alpha": 0.8,
                    "edgecolor": "0.7",
                },
            )
    fig.suptitle(
        "Threshold EDA: known ridges + selection-driven features",
        fontsize=12,
        y=1.01,
    )
    fig.tight_layout()
    _save(
        fig,
        fig_dir / "cmd_threshold_eda.png",
        paths.img_dir / "cmd_threshold_eda.png",
    )

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].hist2d(sample["ra"], sample["dec"], bins=80, cmap="viridis", cmin=1)
    axes[0].set_xlabel("RA (deg)")
    axes[0].set_ylabel("Dec (deg)")
    axes[0].set_title("Equatorial footprint")
    hb = axes[1].hist2d(sample["l"], sample["b"], bins=80, cmap="viridis", cmin=1)
    axes[1].set_xlabel(r"$\ell$ (deg)")
    axes[1].set_ylabel(r"$b$ (deg)")
    axes[1].set_title("Galactic footprint")
    fig.colorbar(hb[3], ax=axes[1], label="star count per bin")
    fig.tight_layout()
    _save(fig, fig_dir / "sky_footprint.png", paths.img_dir / "sky_footprint.png")

    meta = {
        "n_rows": n,
        "figures": ["cmd_density.png", "cmd_threshold_eda.png", "sky_footprint.png"],
        "threshold_panels": [
            {"title": t, "n": int(len(f))} for t, f, _ in panels
        ],
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Exported {n} stars → {fig_dir}")


if __name__ == "__main__":
    main()
