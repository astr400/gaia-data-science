#!/usr/bin/env python3
"""Hayashi, Henyey, and later cool edges on existing astro-psets MESA histories."""

from __future__ import annotations

import json
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from astropy.table import Table

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.isochrones import plot_isochrone_overlay
from gaia_common.paths import analysis_paths, repo_root
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

ASTRO_PSETS_ENV = "ASTRO_PSETS_ROOT"
UPPER_SCO_MYR = 10.0
ISOCHRONE_MYR = 50.0

TRACK_SPECS = (
    {
        "label": "1",
        "mass": 1.0,
        "z": 0.0165,
        "hr": True,
        "rel": "ps03-mesa-stellar-evolution/data/solar/LOGS/history.data",
    },
    {
        "label": "2",
        "mass": 2.0,
        "z": 0.02,
        "hr": True,
        "rel": "ps03-mesa-intro/data/2msun/LOGS/history.data",
    },
    {
        "label": "5",
        "mass": 5.0,
        "z": 0.02,
        "hr": True,
        "rel": "ps03-mesa-intro/data/5msun/LOGS/history.data",
    },
    {
        "label": "13",
        "mass": 13.0,
        "z": 0.0165,
        "hr": True,
        "rel": "ps03-mesa-stellar-evolution/data/m13_solarZ/LOGS/history.data",
    },
    {
        "label": "13, Z=0.008",
        "mass": 13.0,
        "z": 0.008,
        "hr": False,
        "rel": "ps03-mesa-stellar-evolution/data/m13_lowZ/LOGS/history.data",
    },
    {
        "label": "13, Z=0.03",
        "mass": 13.0,
        "z": 0.03,
        "hr": False,
        "rel": "ps03-mesa-stellar-evolution/data/m13_highZ/LOGS/history.data",
    },
    {
        "label": "15",
        "mass": 15.0,
        "z": None,
        "hr": True,
        "rel": "ps03-mesa-intro/data/tutorial/LOGS/history.data",
    },
)


def astro_psets_root() -> Path:
    """Locate sibling astro-psets (override with ``ASTRO_PSETS_ROOT``)."""
    override = os.environ.get(ASTRO_PSETS_ENV)
    if override:
        return Path(override).expanduser().resolve()
    sibling = repo_root().parent / "astro-psets"
    if sibling.is_dir():
        return sibling.resolve()
    raise FileNotFoundError(
        "Could not locate astro-psets. Set ASTRO_PSETS_ROOT or clone it as a "
        "sibling of this repo (../astro-psets)."
    )


def track_list(astro_psets: Path | None = None) -> list[dict]:
    root = astro_psets if astro_psets is not None else astro_psets_root()
    return [
        {
            "label": spec["label"],
            "mass": spec["mass"],
            "z": spec["z"],
            "hr": spec["hr"],
            "path": root / spec["rel"],
            "source_rel": f"astro-psets/{spec['rel']}",
        }
        for spec in TRACK_SPECS
    ]

COLUMNS = (
    "star_age",
    "star_mass",
    "log_Teff",
    "log_L",
    "log_R",
    "center_h1",
    "conv_mx1_top",
)


def read_history(path: Path) -> pd.DataFrame:
    table = Table.read(path, format="ascii", header_start=4)
    frame = table[list(COLUMNS)].to_pandas()
    return frame.sort_values("star_age").reset_index(drop=True)


def surface_convective(conv_top: np.ndarray) -> np.ndarray:
    """``conv_mx1_top`` saturates at 1 in these logs, so it is a mass fraction."""
    return conv_top >= 0.9


def hayashi_end(log_teff: np.ndarray, convective: np.ndarray) -> int:
    """Last point still within 0.02 dex of the cool floor on the opening convective stretch."""
    if convective[0]:
        end = 1
        while end < len(convective) and convective[end]:
            end += 1
        # Keep a one-point step past the retreat so a single-point dip is ignored.
        prefix = log_teff[:end]
    else:
        prefix = log_teff
    floor = float(np.min(prefix))
    cool = np.flatnonzero(prefix <= floor + 0.02)
    return int(cool[-1]) if len(cool) else 0


def zams_index(
    log_teff: np.ndarray,
    center_h1: np.ndarray,
    convective: np.ndarray,
    start: int,
) -> int | None:
    """First settled point after the cool edge: surface CZ gone for two steps, or Xc down 0.005."""
    x0 = float(center_h1[0])
    for i in range(start + 1, len(log_teff) - 1):
        cz_gone = (not convective[i]) and (not convective[i + 1])
        x_down = float(center_h1[i]) <= x0 - 0.005
        if cz_gone or x_down:
            return i
    if float(center_h1[-1]) > x0 - 0.005 and convective[-1]:
        return None
    return len(log_teff) - 1


def later_cool(log_teff: np.ndarray, center_h1: np.ndarray) -> tuple[int, int] | None:
    x0 = float(center_h1[0])
    exhausted = np.flatnonzero(center_h1 <= min(0.01, 0.05 * x0))
    if len(exhausted) == 0:
        return None
    i0 = int(exhausted[0])
    segment = log_teff[i0:]
    if len(segment) < 3:
        return None
    peak = int(np.argmax(segment))
    after = segment[peak:]
    if len(after) < 2:
        return None
    trough = peak + int(np.argmin(after))
    if float(segment[peak] - segment[trough]) < 0.05:
        return None
    return i0 + peak, i0 + trough


def segment_track(frame: pd.DataFrame) -> dict:
    log_teff = frame["log_Teff"].to_numpy(dtype=float)
    log_l = frame["log_L"].to_numpy(dtype=float)
    center_h1 = frame["center_h1"].to_numpy(dtype=float)
    age = frame["star_age"].to_numpy(dtype=float)
    conv = frame["conv_mx1_top"].to_numpy(dtype=float)
    convective = surface_convective(conv)
    i_hayashi = hayashi_end(log_teff, convective)
    i_zams = zams_index(log_teff, center_h1, convective, i_hayashi)
    cool = later_cool(log_teff, center_h1)
    hayashi = slice(0, i_hayashi + 1)
    surface = convective[hayashi]
    return {
        "n": int(len(frame)),
        "hayashi_end": i_hayashi,
        "zams": i_zams,
        "bend_age_yr": float(age[i_hayashi]),
        "bend_age_myr": float(age[i_hayashi] / 1e6),
        "zams_age_myr": None if i_zams is None else float(age[i_zams] / 1e6),
        "age_end_myr": float(age[-1] / 1e6),
        "center_h1_end": float(center_h1[-1]),
        "hayashi_min_log_teff": float(np.min(log_teff[hayashi])),
        "convective_surface_frac": float(np.mean(surface)),
        "later_cool": None if cool is None else [int(cool[0]), int(cool[1])],
        "later_cool_min_log_teff": None if cool is None else float(log_teff[cool[1]]),
    }


def _draw_segments(ax, frame: pd.DataFrame, info: dict, color: str) -> None:
    log_teff = frame["log_Teff"].to_numpy(dtype=float)
    log_l = frame["log_L"].to_numpy(dtype=float)
    i_h = info["hayashi_end"]
    i_z = info["zams"] if info["zams"] is not None else i_h
    ax.plot(log_teff[: i_h + 1], log_l[: i_h + 1], color="C3", lw=1.8, zorder=3)
    if i_z > i_h:
        ax.plot(log_teff[i_h : i_z + 1], log_l[i_h : i_z + 1], color="C0", lw=1.8, zorder=3)
    rest = i_z if info["zams"] is not None else i_h
    ax.plot(log_teff[rest:], log_l[rest:], color=color, lw=1.0, alpha=0.85, zorder=2)
    cool = info["later_cool"]
    if cool is not None:
        ax.plot(
            log_teff[cool[0] : cool[1] + 1],
            log_l[cool[0] : cool[1] + 1],
            color="C1",
            lw=2.0,
            zorder=4,
        )
    ax.plot(log_teff[i_h], log_l[i_h], "o", color="k", ms=3.5, zorder=5)


def main() -> None:
    paths = analysis_paths("18-04-mesa-envelopes")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    paths.cache_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    tracks = track_list()
    rows = []
    frames = []
    for spec in tracks:
        if not spec["path"].is_file():
            raise FileNotFoundError(spec["path"])
        frame = read_history(spec["path"])
        info = segment_track(frame)
        info.update(
            {
                "label": spec["label"],
                "mass": spec["mass"],
                "z": spec["z"],
                "source": spec["source_rel"],
            }
        )
        tagged = frame.copy()
        tagged["track"] = spec["label"]
        frames.append(tagged)
        rows.append(info)

    thin = pd.concat(frames, ignore_index=True)
    thin.to_parquet(paths.cache_dir / "mesa_tracks.parquet", index=False)
    summary_rows = []
    for row in rows:
        item = dict(row)
        summary_rows.append(item)

    hr_tracks = [row for row, spec in zip(rows, tracks) if spec["hr"]]
    # Bend ages versus the two comparison ages. A blanket Hayashi label for a
    # 10 Myr association is supported only when a solar-neighbourhood mass is
    # still on Hayashi then. High-mass bends far below 10 Myr cut that wording
    # for those masses.
    solar = next(row for row in rows if row["label"] == "1")
    high = [row for row in hr_tracks if row["mass"] >= 5]
    solar_near_upper_sco = 1.0 <= solar["bend_age_myr"] <= 50.0
    high_already_over = all(row["bend_age_myr"] < UPPER_SCO_MYR for row in high)
    verdict = "support" if solar_near_upper_sco and high_already_over else "cut"

    summary = {
        "device": "cpu",
        "upper_sco_comparison_myr": UPPER_SCO_MYR,
        "isochrone_myr": ISOCHRONE_MYR,
        "tracks": summary_rows,
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    fig, ax = plt.subplots(figsize=(7.4, 6.2))
    palette = ("0.35", "0.45", "0.55", "0.25", "0.15")
    for row, color in zip(hr_tracks, palette):
        frame = next(item for item in frames if item["track"].iloc[0] == row["label"])
        _draw_segments(ax, frame, row, color)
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
    ax.plot([], [], color="C1", lw=2.0, label="Later cool edge")
    ax.invert_xaxis()
    ax.set_xlabel(r"$\log T_{\mathrm{eff}}$")
    ax.set_ylabel(r"$\log L/L_\odot$")
    ax.set_title("MESA tracks already on disk")
    ax.legend(loc="lower left", fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "hr_segments.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.6, 5.0))
    for row in rows:
        marker = "o" if row["z"] in (0.0165, 0.02, None) else ("s" if row["z"] == 0.008 else "^")
        z_note = "Z not in the mirrored inlist" if row["z"] is None else f"Z={row['z']}"
        ax.scatter(
            row["mass"],
            row["hayashi_min_log_teff"],
            s=40,
            marker=marker,
            zorder=3,
            label=f"{row['mass']:g} $M_\\odot$, {z_note}",
        )
    ax.invert_yaxis()
    ax.set_xlabel(r"Mass ($M_\odot$)")
    ax.set_ylabel(r"Hayashi cool edge $\log T_{\mathrm{eff}}$")
    ax.set_title("Cool edge versus mass")
    ax.legend(loc="best", fontsize=7, frameon=False)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cool_edge_vs_mass.png", dpi=160)
    plt.close(fig)

    _gaia_panel(paths, rows)
    print(json.dumps({k: summary[k] for k in ("verdict", "tracks")}, indent=2))


def _myr(value: float) -> str:
    return f"{value:.2f}" if value >= 1 else f"{value:.3g}"


def _gaia_panel(paths, rows: list[dict]) -> None:
    young = analysis_paths("08-03-young-association-cmd")
    members_path = young.sample_parquet_path
    above_path = young.cache_dir / "pms_candidates.parquet"
    fig, ax = plt.subplots(figsize=(7.6, 6.4))
    if members_path.is_file():
        members = add_absolute_g_mag(load_sample(members_path))
        ax.scatter(
            members["bp_rp"],
            members["absolute_g_mag"],
            s=8,
            c="C0",
            alpha=0.35,
            linewidths=0,
            label=f"Upper Sco members (N={len(members):,})",
            zorder=2,
        )
    if above_path.is_file():
        above = add_absolute_g_mag(load_sample(above_path))
        ax.scatter(
            above["bp_rp"],
            above["absolute_g_mag"],
            s=12,
            c="C3",
            alpha=0.7,
            linewidths=0,
            label=f"$\\geq 1$ mag above field MS (N={len(above):,})",
            zorder=3,
        )
    plot_isochrone_overlay(ax, ages_myr=(50, 100, 150))
    ax.set_xlim(-0.4, 3.6)
    ax.set_ylim(-2, 12)
    ax.invert_yaxis()
    ax.set_xlabel(r"$BP-RP$ (mag)")
    ax.set_ylabel(r"$M_G$ (mag)")
    bends = ", ".join(
        f"{row['label']}: {_myr(row['bend_age_myr'])} Myr"
        for row in rows
        if row["label"] in {"1", "2", "5", "13", "15"}
    )
    ax.set_title("Gaia plane is separate from the MESA HR diagram")
    ax.legend(loc="lower left", fontsize=7, frameon=True)
    fig.text(0.01, 0.01, f"Hayashi bend ages — {bends}", fontsize=7)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(paths.img_dir / "gaia_upper_sco_isochrones.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
