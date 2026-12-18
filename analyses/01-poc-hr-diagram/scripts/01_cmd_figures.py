#!/usr/bin/env python3
"""Export field CMD / sky / threshold-EDA figures for the handbook."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.cmd_filters import apply_cmd_exploration_cuts
from gaia_common.paths import analysis_paths
from gaia_common.plotting import annotate_cmd_ridges, configure_plots, plot_cmd
from gaia_common.sample import SOURCE_IDS_PER_PIXEL, load_sample


def _save(fig, *dests) -> None:
    for dest in dests:
        dest.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(dest, dpi=160, bbox_inches="tight")
    plt.close(fig)


def _pixel_jackknife(sample: pd.DataFrame) -> dict[str, float]:
    """Delete-a-pixel jackknife SE for plane fraction and high-RUWE fraction."""
    sid = sample["source_id"].astype("int64")
    pix = (sid // SOURCE_IDS_PER_PIXEL).to_numpy()
    abs_b = sample["b"].abs().to_numpy(dtype=float)
    ruwe = pd.to_numeric(sample["ruwe"], errors="coerce").to_numpy(dtype=float)
    plane = abs_b < 10.0
    high_ruwe = np.isfinite(ruwe) & (ruwe > 1.4)

    uniq, inverse = np.unique(pix, return_inverse=True)
    n_pix = len(uniq)
    n = len(sample)
    g_plane = float(plane.mean())
    g_ruwe = float(high_ruwe.mean())

    # Per-pixel totals for leave-one-out means without re-scanning rows.
    n_k = np.bincount(inverse, minlength=n_pix).astype(float)
    plane_k = np.bincount(inverse, weights=plane.astype(float), minlength=n_pix)
    ruwe_k = np.bincount(inverse, weights=high_ruwe.astype(float), minlength=n_pix)

    leave_n = n - n_k
    theta_plane = (plane.sum() - plane_k) / leave_n
    theta_ruwe = (high_ruwe.sum() - ruwe_k) / leave_n
    # Standard delete-one jackknife variance with unequal cluster sizes.
    se_plane = float(
        np.sqrt(((n_pix - 1) / n_pix) * np.sum((theta_plane - theta_plane.mean()) ** 2))
    )
    se_ruwe = float(
        np.sqrt(((n_pix - 1) / n_pix) * np.sum((theta_ruwe - theta_ruwe.mean()) ** 2))
    )
    # Design effect vs simple random sampling of the same N; n_eff = N / deff.
    se_srs_plane = float(np.sqrt(g_plane * (1 - g_plane) / n))
    se_srs_ruwe = float(np.sqrt(g_ruwe * (1 - g_ruwe) / n))
    deff_plane = (se_plane / se_srs_plane) ** 2
    deff_ruwe = (se_ruwe / se_srs_ruwe) ** 2
    return {
        "deff_frac_abs_b_lt_10": deff_plane,
        "n_eff_frac_abs_b_lt_10": n / deff_plane,
        "deff_frac_ruwe_gt_1_4": deff_ruwe,
        "n_eff_frac_ruwe_gt_1_4": n / deff_ruwe,
        "n_pixels_observed": int(n_pix),
        "frac_abs_b_lt_10": g_plane,
        "se_frac_abs_b_lt_10": se_plane,
        "frac_ruwe_gt_1_4": g_ruwe,
        "se_frac_ruwe_gt_1_4": se_ruwe,
    }


def main() -> None:
    paths = analysis_paths("01-poc-hr-diagram")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    sample = add_absolute_g_mag(load_sample(paths.sample_parquet_path))
    n = len(sample)
    design = _pixel_jackknife(sample)

    fig, ax = plot_cmd(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        gridsize=140,
        mincnt=3,
        title=rf"Gaia DR4 field CMD ($N={n:,}$)",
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
            "Baseline (field parent)",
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
    fig.colorbar(hb[3], ax=axes[1], label="star count per bin", pad=0.02, fraction=0.046)
    fig.tight_layout()
    _save(fig, fig_dir / "sky_footprint.png", paths.img_dir / "sky_footprint.png")

    meta = {
        "n_rows": n,
        "figures": ["cmd_density.png", "cmd_threshold_eda.png", "sky_footprint.png"],
        "threshold_panels": [
            {"title": t, "n": int(len(f))} for t, f, _ in panels
        ],
        "design_variance_jackknife": design,
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(
        f"Exported {n} stars → {fig_dir}; "
        f"|b|<10° = {design['frac_abs_b_lt_10']:.4f}±{design['se_frac_abs_b_lt_10']:.4f}; "
        f"RUWE>1.4 = {design['frac_ruwe_gt_1_4']:.4f}±{design['se_frac_ruwe_gt_1_4']:.4f}"
    )


if __name__ == "__main__":
    main()
