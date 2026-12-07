#!/usr/bin/env python3
"""Ca and Ti chemical planes versus the Mg/Si/Ni handbook teaser."""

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
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

ELEMENTS = {
    "mg": ("mgfe_gspspec", r"$[\mathrm{Mg/Fe}]$"),
    "si": ("sife_gspspec", r"$[\mathrm{Si/Fe}]$"),
    "ca": ("cafe_gspspec", r"$[\mathrm{Ca/Fe}]$"),
    "ti": ("tife_gspspec", r"$[\mathrm{Ti/Fe}]$"),
    "ni": ("nife_gspspec", r"$[\mathrm{Ni/Fe}]$"),
}


def main() -> None:
    paths = analysis_paths("19-10-apchem-more-elements")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    frame = add_absolute_g_mag(
        load_sample(analysis_paths("17-01-ap-chem-multi-element").sample_parquet_path)
    )
    mh = pd.to_numeric(frame["mh_gspspec"], errors="coerce").to_numpy(dtype=float)
    vals = {
        key: pd.to_numeric(frame[col], errors="coerce").to_numpy(dtype=float)
        for key, (col, _) in ELEMENTS.items()
    }

    t0 = time.perf_counter()
    # Correlations with Mg on overlapping finite stars.
    corr = {}
    mg = vals["mg"]
    for key, arr in vals.items():
        if key == "mg":
            continue
        ok = np.isfinite(mg) & np.isfinite(arr)
        corr[key] = float(np.corrcoef(mg[ok], arr[ok])[0, 1]) if ok.sum() > 5 else float("nan")
    elapsed = time.perf_counter() - t0

    # Support if Ca or Ti correlate with Mg less like Si and more like / below Ni,
    # or if their Mg correlation is materially below Si.
    si_c, ca_c, ti_c, ni_c = corr["si"], corr["ca"], corr["ti"], corr["ni"]
    alpha_like = (ca_c > 0.5 * si_c) and (ti_c > 0.5 * si_c)
    # If Ca/Ti are weaker trackers than Si (gap), expanding the set is informative.
    gap = float(si_c - min(ca_c, ti_c))
    verdict = "support" if gap > 0.15 or not alpha_like else "cut"

    fig, axes = plt.subplots(2, 3, figsize=(13.5, 8), constrained_layout=True)
    panel = [
        ("mg", axes[0, 0]),
        ("si", axes[0, 1]),
        ("ni", axes[0, 2]),
        ("ca", axes[1, 0]),
        ("ti", axes[1, 1]),
    ]
    for key, ax in panel:
        y = vals[key]
        ok = np.isfinite(mh) & np.isfinite(y)
        ax.scatter(mh[ok], y[ok], s=14, c="C0", alpha=0.7)
        ax.axhline(0, color="0.5", lw=0.8)
        ax.set_xlabel(r"$[\mathrm{M/H}]$")
        ax.set_ylabel(ELEMENTS[key][1])
        n = int(ok.sum())
        extra = "" if key == "mg" else rf" (corr Mg={corr.get(key, float('nan')):.2f})"
        ax.set_title(rf"{ELEMENTS[key][1]} ($N={n}${extra})")
    axes[1, 2].bar(["Si", "Ca", "Ti", "Ni"], [si_c, ca_c, ti_c, ni_c], color=["C0", "C1", "C2", "C3"])
    axes[1, 2].set_ylabel(r"corr with $[\mathrm{Mg/Fe}]$")
    axes[1, 2].set_ylim(-0.2, 1.0)
    axes[1, 2].set_title("Do other species track Mg?")
    axes[1, 2].axhline(0, color="0.5", lw=0.8)
    fig.savefig(paths.img_dir / "chem_planes_ca_ti.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 5), constrained_layout=True)
    for ax, key, cmap in ((axes[0], "ca", "viridis"), (axes[1], "ti", "plasma")):
        c = vals[key]
        ok = np.isfinite(frame["bp_rp"]) & np.isfinite(frame["absolute_g_mag"]) & np.isfinite(c)
        sc = ax.scatter(
            frame.loc[ok, "bp_rp"],
            frame.loc[ok, "absolute_g_mag"],
            c=c[ok],
            s=20,
            cmap=cmap,
            alpha=0.85,
        )
        ax.set_xlim(-0.3, 3.2)
        ax.set_ylim(10, -2)
        ax.set_xlabel(r"$BP-RP$")
        ax.set_ylabel(r"$M_G$")
        ax.set_title(ELEMENTS[key][1] + " on CMD")
        fig.colorbar(sc, ax=ax, fraction=0.046)
    fig.savefig(paths.img_dir / "cmd_ca_ti.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # Ca vs Mg and Ti vs Mg 1:1 style.
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5), constrained_layout=True)
    for ax, key in zip(axes, ("ca", "ti"), strict=True):
        y = vals[key]
        ok = np.isfinite(mg) & np.isfinite(y)
        ax.scatter(mg[ok], y[ok], s=16, alpha=0.75)
        lim = np.nanpercentile(np.concatenate([mg[ok], y[ok]]), [2, 98])
        ax.plot(lim, lim, "k--", lw=1)
        ax.set_xlabel(r"$[\mathrm{Mg/Fe}]$")
        ax.set_ylabel(ELEMENTS[key][1])
        ax.set_title(rf"corr={corr[key]:.2f}")
        ax.set_aspect("equal", adjustable="box")
    fig.savefig(paths.img_dir / "ca_ti_vs_mg.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    summary = {
        "avenue": "fuller ap_chem Ca/Ti",
        "device": "cpu",
        "elapsed_s": round(elapsed, 3),
        "n": int(len(frame)),
        "n_ti": int(np.isfinite(vals["ti"]).sum()),
        "corr_with_mg": corr,
        "si_minus_min_ca_ti": gap,
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
