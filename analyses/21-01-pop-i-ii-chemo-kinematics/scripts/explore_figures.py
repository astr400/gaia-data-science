#!/usr/bin/env python3
"""Pop I/II-like split: GSP-Spec [M/H] vs kinematics on the 1% parent join."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

MH_SPLIT = -0.5
MH_HALO = -1.0  # stronger Pop II–like cut for kinematic contrast
# Giants / evolved: absolute magnitude brighter than the mid-MS.
GIANT_MG_MAX = 4.0


def main() -> None:
    paths = analysis_paths("21-01-pop-i-ii-chemo-kinematics")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    t0 = time.perf_counter()

    spec = add_absolute_g_mag(
        load_sample(analysis_paths("12-01-ap-rvs-gspspec").sample_parquet_path)
    )
    parent = load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    kin_cols = ["source_id", "pmra", "pmdec", "parallax", "radial_velocity", "ruwe"]
    kin_cols = [c for c in kin_cols if c in parent.columns]
    frame = spec.merge(parent[kin_cols], on="source_id", how="inner", suffixes=("", "_p"))
    if "parallax" not in frame.columns and "parallax_p" in frame.columns:
        frame["parallax"] = frame["parallax_p"]
    frame = add_absolute_g_mag(frame)
    frame = frame.dropna(subset=["mh_gspspec", "bp_rp", "absolute_g_mag", "pmra", "pmdec", "parallax"])
    # Prefer Spec parallax if both exist from merge mess
    plx = pd.to_numeric(frame["parallax"], errors="coerce")
    frame = frame.loc[plx > 0].copy()
    frame["pm_tot"] = np.hypot(frame["pmra"], frame["pmdec"])
    frame["v_tan"] = 4.74 * frame["pm_tot"] / frame["parallax"]  # km/s
    frame["abs_b"] = frame["b"].abs()

    giants = frame.loc[frame["absolute_g_mag"] < GIANT_MG_MAX].copy()
    poor = giants["mh_gspspec"] < MH_SPLIT
    rich = giants["mh_gspspec"] >= MH_SPLIT
    halo = giants["mh_gspspec"] < MH_HALO
    disk = giants["mh_gspspec"] >= MH_SPLIT
    n_poor, n_rich = int(poor.sum()), int(rich.sum())
    n_halo, n_disk = int(halo.sum()), int(disk.sum())

    def _stats(mask: pd.Series) -> tuple[float, float, float]:
        if int(mask.sum()) == 0:
            return float("nan"), float("nan"), float("nan")
        vt = giants.loc[mask, "v_tan"]
        return float(vt.median()), float(vt.quantile(0.75) - vt.quantile(0.25)), float(giants.loc[mask, "abs_b"].median())

    med_v_poor, iqr_v_poor, med_b_poor = _stats(poor)
    med_v_rich, iqr_v_rich, med_b_rich = _stats(rich)
    med_v_halo, iqr_v_halo, med_b_halo = _stats(halo)
    med_v_disk, iqr_v_disk, med_b_disk = _stats(disk)

    # Prefer halo ([M/H]<-1) vs disk ([M/H]≥-0.5): hotter IQR or higher |b|.
    hotter = np.isfinite(iqr_v_halo) and iqr_v_halo > iqr_v_disk * 1.2
    higher_b = np.isfinite(med_b_halo) and med_b_halo > med_b_disk + 3.0
    med_hotter = np.isfinite(med_v_halo) and med_v_halo > med_v_disk * 1.1
    verdict = (
        "support"
        if (hotter or higher_b or med_hotter) and n_halo >= 100 and n_disk >= 200
        else "cut"
    )

    fig, ax = plot_cmd(
        giants["bp_rp"],
        giants["absolute_g_mag"],
        gridsize=70,
        mincnt=2,
        xlim=(-0.3, 3.2),
        ylim=(-4, 6),
        title=rf"GSP-Spec giants CMD ($N={len(giants):,}$)",
    )
    ax.scatter(
        giants.loc[poor, "bp_rp"],
        giants.loc[poor, "absolute_g_mag"],
        s=6,
        c="C0",
        alpha=0.35,
        label=rf"[M/H]$<{MH_SPLIT}$ (N={n_poor:,})",
        zorder=3,
    )
    ax.scatter(
        giants.loc[rich, "bp_rp"].sample(n=min(8000, n_rich), random_state=0),
        giants.loc[rich, "absolute_g_mag"].sample(n=min(8000, n_rich), random_state=0),
        s=4,
        c="C3",
        alpha=0.25,
        label=rf"[M/H]$\geq{MH_SPLIT}$ (N={n_rich:,})",
        zorder=2,
    )
    ax.legend(loc="lower left", fontsize=7)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_mh_split.png", dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4))
    for mask, label, color in (
        (halo, rf"[M/H]$<{MH_HALO}$", "C0"),
        (disk, rf"[M/H]$\geq{MH_SPLIT}$", "C3"),
    ):
        axes[0].hist(
            giants.loc[mask, "v_tan"].clip(0, 600),
            bins=40,
            density=True,
            alpha=0.55,
            label=label,
            color=color,
        )
        axes[1].hist(
            giants.loc[mask, "abs_b"],
            bins=36,
            range=(0, 90),
            density=True,
            alpha=0.55,
            label=label,
            color=color,
        )
    axes[0].set_xlabel(r"$v_{\mathrm{tan}}$ (km\,s$^{-1}$)")
    axes[0].set_ylabel("density")
    axes[0].set_title(rf"IQR $v_{{\mathrm{{tan}}}}$ halo/disk={iqr_v_halo:.0f}/{iqr_v_disk:.0f}")
    axes[0].legend(fontsize=8)
    axes[1].set_xlabel(r"$|b|$ (deg)")
    axes[1].set_title(rf"med $|b|$ halo/disk={med_b_halo:.1f}/{med_b_disk:.1f}")
    axes[1].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "kinematics_mh_split.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    ax.scatter(
        giants.loc[rich, "mh_gspspec"].sample(n=min(12000, n_rich), random_state=0),
        giants.loc[rich, "v_tan"].sample(n=min(12000, n_rich), random_state=0).clip(0, 500),
        s=3,
        c="C3",
        alpha=0.2,
        label="metal-rich",
        rasterized=True,
    )
    ax.scatter(
        giants.loc[poor, "mh_gspspec"],
        giants.loc[poor, "v_tan"].clip(0, 500),
        s=6,
        c="C0",
        alpha=0.35,
        label="metal-poor",
        rasterized=True,
    )
    ax.axvline(MH_SPLIT, color="k", ls="--", lw=1)
    ax.set_xlabel(r"[M/H]$_{\mathrm{GSP-Spec}}$")
    ax.set_ylabel(r"$v_{\mathrm{tan}}$ (km\,s$^{-1}$)")
    ax.set_title("Chemo-kinematic plane (giants)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "mh_vs_vtan.png", dpi=160)
    plt.close(fig)

    summary = {
        "avenue": "Pop I/II chemo-kinematics",
        "device": "cpu",
        "elapsed_s": {"total": round(time.perf_counter() - t0, 3)},
        "n": int(len(frame)),
        "n_giants": int(len(giants)),
        "n_metal_poor": n_poor,
        "n_metal_rich": n_rich,
        "n_halo": n_halo,
        "n_disk": n_disk,
        "mh_split": MH_SPLIT,
        "mh_halo": MH_HALO,
        "median_vtan_poor": med_v_poor,
        "median_vtan_rich": med_v_rich,
        "iqr_vtan_halo": iqr_v_halo,
        "iqr_vtan_disk": iqr_v_disk,
        "median_abs_b_halo": med_b_halo,
        "median_abs_b_disk": med_b_disk,
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(
        json.dumps(
            {
                "verdict": verdict,
                "n_halo": n_halo,
                "n_disk": n_disk,
                "iqr_v": [iqr_v_halo, iqr_v_disk],
                "abs_b": [med_b_halo, med_b_disk],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
