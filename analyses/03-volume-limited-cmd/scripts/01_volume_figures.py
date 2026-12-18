#!/usr/bin/env python3
"""Export volume-limited vs field CMD contrast, including blended hygiene."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import annotate_cmd_ridges, configure_plots, plot_cmd
from gaia_common.sample import load_sample

G_LIM_GRID = np.arange(10.0, 14.01, 0.25)


def _pick_g_lim(parent: pd.DataFrame, target_n: int) -> float:
    best_g, best_err = 12.0, abs(len(parent) - target_n)
    for g in G_LIM_GRID:
        n = int((parent["phot_g_mean_mag"] < g).sum())
        err = abs(n - target_n)
        if err < best_err:
            best_g, best_err = float(g), err
    return best_g


def _mg_hist(frame: pd.DataFrame, bins: np.ndarray) -> np.ndarray:
    mg = pd.to_numeric(frame["absolute_g_mag"], errors="coerce").to_numpy(dtype=float)
    mg = mg[np.isfinite(mg)]
    counts, _ = np.histogram(mg, bins=bins)
    return counts / max(counts.sum(), 1)


def main() -> None:
    paths = analysis_paths("03-volume-limited-cmd")
    poc = analysis_paths("01-poc-hr-diagram")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    if not paths.sample_parquet_path.is_file():
        raise FileNotFoundError(
            f"Missing volume sample at {paths.sample_parquet_path}; "
            "run scripts/build_phase1_analyses.py first."
        )

    sample = add_absolute_g_mag(load_sample(paths.sample_parquet_path))
    poc_sample = add_absolute_g_mag(load_sample(poc.sample_parquet_path))

    blended = sample["blended"]
    if blended.dtype == object or str(blended.dtype) == "string":
        is_blended = blended.astype(str).str.lower().isin({"true", "1", "t", "yes"})
    else:
        is_blended = blended.fillna(False).astype(bool)
    clean = sample.loc[~is_blended].copy()
    n_blended = int(is_blended.sum())

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
    plot_cmd(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        ax=axes[0],
        gridsize=60,
        title=rf"Volume-limited $\varpi>10$ mas ($N={len(sample):,}$)",
        ylim=(-1, 16),
    )
    annotate_cmd_ridges(axes[0])
    plot_cmd(
        poc_sample["bp_rp"],
        poc_sample["absolute_g_mag"],
        ax=axes[1],
        gridsize=80,
        title=rf"Field sample ($N={len(poc_sample):,}$)",
    )
    fig.tight_layout()
    out = fig_dir / "cmd_volume_vs_poc.png"
    fig.savefig(out, dpi=160, bbox_inches="tight")
    plt.close(fig)

    # Blended hygiene: strip the faint red bridge between WD and faint MS.
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), sharex=True, sharey=True)
    plot_cmd(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        ax=axes[0],
        gridsize=60,
        mincnt=2,
        title=rf"All volume ($N={len(sample):,}$)",
        xlim=(-0.5, 3.5),
        ylim=(-1, 16),
    )
    plot_cmd(
        clean["bp_rp"],
        clean["absolute_g_mag"],
        ax=axes[1],
        gridsize=60,
        mincnt=2,
        title=rf"blended = False ($N={len(clean):,}$)",
        xlim=(-0.5, 3.5),
        ylim=(-1, 16),
    )
    fig.suptitle(
        rf"Local volume: blended flag removes $N={n_blended:,}$ crowded sources",
        fontsize=11,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    blend_out = fig_dir / "cmd_volume_blended.png"
    fig.savefig(blend_out, dpi=160, bbox_inches="tight")
    plt.close(fig)

    # Stated M_G estimators: volume vs magnitude vs S/N (not complete LFs).
    g_lim = _pick_g_lim(poc_sample, len(sample))
    mag_lim = poc_sample.loc[poc_sample["phot_g_mean_mag"] < g_lim].reset_index(drop=True)
    sn_lim = poc_sample.loc[
        pd.to_numeric(poc_sample["parallax_over_error"], errors="coerce") >= 50
    ].reset_index(drop=True)
    bins = np.arange(-1.0, 16.01, 0.5)
    centers = 0.5 * (bins[:-1] + bins[1:])
    h_vol = _mg_hist(sample, bins)
    h_mag = _mg_hist(mag_lim, bins)
    h_sn = _mg_hist(sn_lim, bins)
    tv_vol_mag = 0.5 * float(np.abs(h_vol - h_mag).sum())
    # Robustness: TV against the field parent cut at other G limits.
    g_parent = pd.to_numeric(poc_sample["phot_g_mean_mag"], errors="coerce")
    tv_by_g_lim = {
        f"G<{gl:g}": round(
            0.5 * float(np.abs(h_vol - _mg_hist(poc_sample.loc[g_parent < gl], bins)).sum()), 4
        )
        for gl in (12, 13, 14, 15, 16, 17)
    }

    fig, ax = plt.subplots(figsize=(7.5, 4.5), constrained_layout=True)
    ax.step(centers, h_vol, where="mid", label=rf"volume $\varpi>10$ ($N={len(sample):,}$)")
    ax.step(centers, h_mag, where="mid", label=rf"field $G<{g_lim:g}$ ($N={len(mag_lim):,}$)")
    ax.step(centers, h_sn, where="mid", label=rf"field $\varpi/\sigma_\varpi\geq50$ ($N={len(sn_lim):,}$)")
    ax.set_xlabel(r"$M_G$")
    ax.set_ylabel("Fraction per bin")
    ax.set_title(r"$M_G$ histograms of three selections")
    ax.invert_xaxis()
    ax.legend(frameon=False, fontsize=8)
    lf_out = fig_dir / "mg_lf_estimators.png"
    fig.savefig(lf_out, dpi=160, bbox_inches="tight")
    plt.close(fig)

    meta = {
        "figures": ["cmd_volume_vs_poc.png", "cmd_volume_blended.png", "mg_lf_estimators.png"],
        "n_volume": len(sample),
        "n_poc": len(poc_sample),
        "n_blended": n_blended,
        "n_unblended": len(clean),
        "parallax_floor_mas": 10.0,
        "g_lim": g_lim,
        "n_magnitude": len(mag_lim),
        "n_sn": len(sn_lim),
        "blended_diagnostics": {
            "frac_absb_lt10_blended": round(float((sample.loc[is_blended, "b"].abs() < 10).mean()), 4),
            "frac_absb_lt10_unblended": round(float((clean["b"].abs() < 10).mean()), 4),
            "ruwe_median_blended": round(float(sample.loc[is_blended, "ruwe"].median()), 3),
            "ruwe_median_unblended": round(float(clean["ruwe"].median()), 3),
            "parallax_over_error_median_blended": round(
                float(sample.loc[is_blended, "parallax_over_error"].median()), 1
            ),
            "parallax_over_error_median_unblended": round(
                float(clean["parallax_over_error"].median()), 1
            ),
            "n_mg_gt_16_all": int((sample["absolute_g_mag"] > 16).sum()),
            "n_mg_gt_16_unblended": int((clean["absolute_g_mag"] > 16).sum()),
        },
        "tv_volume_vs_magnitude": round(tv_vol_mag, 4),
        "tv_volume_vs_field_by_g_lim": tv_by_g_lim,
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Wrote {out.name}, {blend_out.name}, {lf_out.name} (blended={n_blended})")


if __name__ == "__main__":
    main()
