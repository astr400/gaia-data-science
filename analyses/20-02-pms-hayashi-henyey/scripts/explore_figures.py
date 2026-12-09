#!/usr/bin/env python3
"""Upper Sco PMS strip vs field ridge and MESA Hayashi/Henyey envelopes."""

from __future__ import annotations

import json
import runpy
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.isochrones import plot_isochrone_overlay
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

DELTA_MG_MIN = 1.0
UPPER_SCO_MYR = 10.0


def _load_mesa_helpers():
    mesa_scripts = analysis_paths("18-04-mesa-envelopes").scripts_dir / "explore_figures.py"
    return runpy.run_path(str(mesa_scripts))


def main() -> None:
    paths = analysis_paths("20-02-pms-hayashi-henyey")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    t0 = time.perf_counter()

    young = analysis_paths("08-03-young-association-cmd")
    members = add_absolute_g_mag(load_sample(young.sample_parquet_path))
    pms_path = young.cache_dir / "pms_candidates.parquet"
    ridge_path = young.cache_dir / "field_ms_ridge.csv"
    if pms_path.is_file():
        pms = add_absolute_g_mag(pd.read_parquet(pms_path))
    else:
        raise FileNotFoundError(pms_path)
    if ridge_path.is_file():
        ridge = pd.read_csv(ridge_path)
        centers = ridge["bp_rp"].to_numpy()
        ridge_mg = ridge["field_ms_mg"].to_numpy()
    else:
        raise FileNotFoundError(ridge_path)

    field = add_absolute_g_mag(
        load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    )
    # Colour-binned median ΔM_G for PMS vs random field stars in same colours.
    bins = np.arange(0.5, 3.51, 0.25)
    ridge_at_pms = np.interp(pms["bp_rp"], centers, ridge_mg, left=np.nan, right=np.nan)
    delta_pms = ridge_at_pms - pms["absolute_g_mag"].to_numpy(dtype=float)
    pms = pms.assign(delta_mg=delta_pms)
    pms_ok = pms.loc[np.isfinite(pms["delta_mg"]) & (pms["delta_mg"] >= DELTA_MG_MIN)]

    field_ms = field.loc[
        (field["bp_rp"] >= 0.5) & (field["bp_rp"] < 3.5) & (field["absolute_g_mag"] > 2)
    ].copy()
    ridge_at_f = np.interp(field_ms["bp_rp"], centers, ridge_mg, left=np.nan, right=np.nan)
    field_ms = field_ms.assign(delta_mg=ridge_at_f - field_ms["absolute_g_mag"])
    field_ms = field_ms.loc[np.isfinite(field_ms["delta_mg"])]

    pms_med = float(np.nanmedian(pms_ok["delta_mg"])) if len(pms_ok) else float("nan")
    field_med = float(np.nanmedian(field_ms["delta_mg"])) if len(field_ms) else float("nan")

    mesa = _load_mesa_helpers()
    tracks = mesa["track_list"]()
    hr_rows = []
    frames = []
    for spec in tracks:
        if not spec["hr"]:
            continue
        if not Path(spec["path"]).is_file():
            continue
        frame = mesa["read_history"](spec["path"])
        info = mesa["segment_track"](frame)
        info["label"] = spec["label"]
        info["mass"] = spec["mass"]
        hr_rows.append(info)
        tagged = frame.copy()
        tagged["track"] = spec["label"]
        frames.append(tagged)

    solar = next((r for r in hr_rows if r["label"] == "1"), None)
    solar_ok = solar is not None and 1.0 <= solar["bend_age_myr"] <= 50.0
    # Support: PMS sits clearly above field ridge and solar Hayashi bend is
    # consistent with Upper Sco age scale (matches 18-04 logic).
    morph_ok = np.isfinite(pms_med) and pms_med >= DELTA_MG_MIN and pms_med > field_med + 0.3
    verdict = "support" if morph_ok and solar_ok else "cut"

    fig, ax = plt.subplots(figsize=(7.6, 6.4))
    ax.scatter(
        field_ms["bp_rp"].sample(n=min(40_000, len(field_ms)), random_state=0),
        field_ms["absolute_g_mag"].sample(n=min(40_000, len(field_ms)), random_state=0),
        s=2,
        c="0.75",
        alpha=0.15,
        label="field backdrop",
        rasterized=True,
    )
    ax.scatter(
        members["bp_rp"],
        members["absolute_g_mag"],
        s=8,
        c="C0",
        alpha=0.4,
        label=f"Upper Sco members (N={len(members):,})",
    )
    ax.scatter(
        pms_ok["bp_rp"],
        pms_ok["absolute_g_mag"],
        s=14,
        c="C3",
        alpha=0.75,
        label=rf"PMS $\Delta M_G\geq{DELTA_MG_MIN}$ (N={len(pms_ok):,})",
    )
    ax.plot(centers, ridge_mg, "k--", lw=1.4, label="field MS median")
    plot_isochrone_overlay(ax, ages_myr=(10, 50, 100))
    ax.set_xlim(-0.3, 3.5)
    ax.set_ylim(-2, 12)
    ax.invert_yaxis()
    ax.set_xlabel(r"$BP-RP$ (mag)")
    ax.set_ylabel(r"$M_G$ (mag)")
    ax.set_title("Upper Sco PMS vs field ridge + isochrones")
    ax.legend(loc="lower left", fontsize=7)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_pms_vs_field.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.2, 6.0))
    palette = ("0.35", "0.45", "0.55", "0.25", "0.15")
    for row, color, frame in zip(hr_rows, palette, frames):
        mesa["_draw_segments"](ax, frame, row, color)
        ax.text(
            row["hayashi_min_log_teff"] - 0.02,
            float(frame["log_L"].iloc[0]),
            f"{row['label']} $M_\\odot$",
            fontsize=8,
            ha="right",
            va="bottom",
        )
    ax.plot([], [], color="C3", lw=1.8, label="Hayashi")
    ax.plot([], [], color="C0", lw=1.8, label="Henyey")
    ax.invert_xaxis()
    ax.set_xlabel(r"$\log T_{\mathrm{eff}}$")
    ax.set_ylabel(r"$\log L/L_\odot$")
    ax.set_title(rf"MESA envelopes (Upper Sco $\sim${UPPER_SCO_MYR:g} Myr)")
    ax.legend(loc="lower left", fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "mesa_hayashi_henyey.png", dpi=160)
    plt.close(fig)

    # Colour-binned median ΔM_G
    fig, ax = plt.subplots(figsize=(7.0, 4.6))
    pms_bin = pd.cut(pms_ok["bp_rp"], bins)
    field_bin = pd.cut(field_ms["bp_rp"], bins)
    p_med = pms_ok.groupby(pms_bin, observed=True)["delta_mg"].median()
    f_med = field_ms.groupby(field_bin, observed=True)["delta_mg"].median()
    xc = np.array([(iv.left + iv.right) / 2 for iv in p_med.index])
    ax.plot(xc, p_med.to_numpy(), "o-", color="C3", label="PMS median ΔM_G")
    xf = np.array([(iv.left + iv.right) / 2 for iv in f_med.index])
    ax.plot(xf, f_med.to_numpy(), "s--", color="0.4", label="field median ΔM_G")
    ax.axhline(DELTA_MG_MIN, color="k", ls=":", lw=1)
    ax.set_xlabel(r"$BP-RP$")
    ax.set_ylabel(r"$\Delta M_G$ (brighter than ridge)")
    ax.set_title("Colour-binned above-ridge locus")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "delta_mg_colour_bins.png", dpi=160)
    plt.close(fig)

    elapsed = time.perf_counter() - t0
    summary = {
        "avenue": "W12 / Part 3.4 PMS Hayashi–Henyey",
        "device": "cpu",
        "elapsed_s": {"total": round(elapsed, 3)},
        "n": int(len(members)),
        "n_pms": int(len(pms_ok)),
        "median_delta_mg_pms": pms_med,
        "median_delta_mg_field": field_med,
        "solar_hayashi_bend_myr": None if solar is None else solar["bend_age_myr"],
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"verdict": verdict, "pms_med": pms_med, "field_med": field_med}, indent=2))


if __name__ == "__main__":
    main()
