#!/usr/bin/env python3
"""Luminous CMD envelope: plane concentration, variability, RUWE/NSS."""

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

MG_MAX = 0.0
RUWE_CUT = 1.4


def main() -> None:
    paths = analysis_paths("20-04-luminous-envelope")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    t0 = time.perf_counter()

    parent = add_absolute_g_mag(
        load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    )
    luminous = parent.loc[
        (parent["absolute_g_mag"] < MG_MAX) & np.isfinite(parent["bp_rp"])
    ].copy()
    n_lum = len(luminous)

    # Plane concentration vs rest of parent.
    abs_b_lum = luminous["b"].abs()
    abs_b_all = parent["b"].abs()
    frac_plane_lum = float((abs_b_lum < 10).mean()) if n_lum else float("nan")
    frac_plane_all = float((abs_b_all < 10).mean())
    plane_ratio = frac_plane_lum / frac_plane_all if frac_plane_all > 0 else float("nan")

    # Variability overlay.
    var = add_absolute_g_mag(
        load_sample(analysis_paths("15-01-variability-census").sample_parquet_path)
    )
    var_lum = var.loc[var["absolute_g_mag"] < MG_MAX].copy()
    var_ids = set(var["source_id"].tolist())
    luminous["in_variability"] = luminous["source_id"].isin(var_ids)
    frac_var = float(luminous["in_variability"].mean()) if n_lum else float("nan")

    # RUWE / NSS.
    ruwe = pd.to_numeric(luminous["ruwe"], errors="coerce")
    frac_ruwe = float((ruwe > RUWE_CUT).mean()) if n_lum else float("nan")
    nss_path = analysis_paths("16-01-nss-solution-census").cache_dir / "nss_all_types.parquet"
    nss = pd.read_parquet(nss_path) if nss_path.is_file() else pd.DataFrame()
    nss_ids = set(nss["source_id"].tolist()) if len(nss) else set()
    luminous["in_nss"] = luminous["source_id"].isin(nss_ids)
    frac_nss = float(luminous["in_nss"].mean()) if n_lum else float("nan")
    parent_nss_frac = float(parent["source_id"].isin(nss_ids).mean())
    nss_enrich = frac_nss / parent_nss_frac if parent_nss_frac > 0 else float("nan")

    # Support if luminous end is not photometry-only: plane concentration and/or
    # variability / RUWE / NSS enrichment (handbook high-mass was retired for
    # weak mass language, not for empty luminous CMD).
    binary_or_var = (
        (np.isfinite(frac_var) and frac_var >= 0.02)
        or (np.isfinite(nss_enrich) and nss_enrich >= 1.5)
        or (np.isfinite(frac_ruwe) and frac_ruwe >= 0.15)
    )
    plane_ok = np.isfinite(plane_ratio) and plane_ratio >= 1.25
    structured = n_lum >= 200 and binary_or_var and (plane_ok or (nss_enrich >= 2.0))
    verdict = "support" if structured else "cut"

    fig, ax = plot_cmd(
        parent["bp_rp"],
        parent["absolute_g_mag"],
        gridsize=80,
        mincnt=2,
        xlim=(-0.5, 3.5),
        ylim=(-6, 12),
        title=rf"Field CMD + luminous envelope $M_G<{MG_MAX:g}$ ($N={n_lum:,}$)",
    )
    ax.scatter(
        luminous["bp_rp"],
        luminous["absolute_g_mag"],
        s=10,
        c="C3",
        alpha=0.55,
        label="luminous",
        zorder=3,
    )
    if len(var_lum):
        ax.scatter(
            var_lum["bp_rp"],
            var_lum["absolute_g_mag"],
            s=18,
            c="C0",
            alpha=0.7,
            marker="x",
            label=f"variability∩luminous (N={len(var_lum):,})",
            zorder=4,
        )
    ax.legend(loc="lower left", fontsize=7)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_luminous_envelope.png", dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4))
    axes[0].hist(abs_b_all, bins=36, range=(0, 90), density=True, alpha=0.45, label="parent")
    axes[0].hist(abs_b_lum, bins=36, range=(0, 90), density=True, alpha=0.65, label="luminous")
    axes[0].set_xlabel(r"$|b|$ (deg)")
    axes[0].set_ylabel("density")
    axes[0].set_title(rf"Plane conc. ratio={plane_ratio:.2f}")
    axes[0].legend(fontsize=8)

    families = var_lum["var_family"].value_counts() if len(var_lum) else pd.Series(dtype=int)
    if len(families):
        axes[1].bar(range(len(families)), families.values, color="C0", alpha=0.85)
        axes[1].set_xticks(range(len(families)))
        axes[1].set_xticklabels(list(families.index), rotation=30, ha="right", fontsize=8)
        axes[1].set_ylabel("count")
        axes[1].set_title("Luminous variability classes")
    else:
        axes[1].text(0.5, 0.5, "no luminous variables", ha="center", va="center")
        axes[1].set_axis_off()
    fig.tight_layout()
    fig.savefig(paths.img_dir / "luminous_plane_variability.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    metrics = {
        "plane frac": frac_plane_lum,
        "parent plane": frac_plane_all,
        "RUWE>1.4": frac_ruwe,
        "NSS frac": frac_nss,
        "var frac": frac_var,
    }
    ax.bar(range(len(metrics)), list(metrics.values()), color="C2", alpha=0.85)
    ax.set_xticks(range(len(metrics)))
    ax.set_xticklabels(list(metrics.keys()), rotation=25, ha="right", fontsize=8)
    ax.set_ylabel("fraction")
    ax.set_title(rf"Luminous diagnostics (NSS enrich={nss_enrich:.2f})")
    fig.tight_layout()
    fig.savefig(paths.img_dir / "luminous_diagnostics.png", dpi=160)
    plt.close(fig)

    elapsed = time.perf_counter() - t0
    summary = {
        "avenue": "W15 / luminous envelope vs retired high-mass",
        "device": "cpu",
        "elapsed_s": {"total": round(elapsed, 3)},
        "n": int(len(parent)),
        "n_luminous": int(n_lum),
        "frac_plane_luminous": frac_plane_lum,
        "frac_plane_parent": frac_plane_all,
        "plane_concentration_ratio": plane_ratio,
        "frac_ruwe_gt_1p4": frac_ruwe,
        "frac_nss": frac_nss,
        "nss_enrichment": nss_enrich,
        "frac_variability": frac_var,
        "n_var_luminous": int(len(var_lum)),
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"verdict": verdict, "n_lum": n_lum, "plane_ratio": plane_ratio, "nss_enrich": nss_enrich}, indent=2))


if __name__ == "__main__":
    main()
