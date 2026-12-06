"""Didactic Gaia isochrone overlays for CMD teaching (not formal fitting)."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

import numpy as np
import pandas as pd
from matplotlib.axes import Axes

from gaia_common.paths import repo_root

DEFAULT_ISOCHRONE_FILE = "mist_like_solar_gaia_50_100_150myr.csv"
DEFAULT_AGES_MYR: tuple[int, ...] = (50, 100, 150)


def isochrone_data_dir() -> Path:
    """In-repo isochrone tables under ``common/data/isochrones/``."""
    return repo_root() / "common" / "data" / "isochrones"


def default_isochrone_path() -> Path:
    return isochrone_data_dir() / DEFAULT_ISOCHRONE_FILE


def load_isochrones(
    path: Path | None = None,
    *,
    ages_myr: Sequence[float] | None = None,
    feh: float | None = 0.0,
) -> pd.DataFrame:
    """Load overlay isochrone table (CSV with comment header lines).

    Expected columns: ``age_myr``, ``feh``, ``initial_mass``, ``bp_rp``,
    ``absolute_g_mag``, optional ``phase``.
    """
    csv_path = path or default_isochrone_path()
    if not csv_path.is_file():
        raise FileNotFoundError(f"Isochrone table missing: {csv_path}")
    frame = pd.read_csv(csv_path, comment="#")
    required = {"age_myr", "bp_rp", "absolute_g_mag"}
    missing = required - set(frame.columns)
    if missing:
        raise KeyError(f"Isochrone CSV missing columns: {sorted(missing)}")
    if feh is not None and "feh" in frame.columns:
        frame = frame.loc[np.isclose(frame["feh"].astype(float), float(feh))]
    if ages_myr is not None:
        ages = {float(a) for a in ages_myr}
        frame = frame.loc[frame["age_myr"].astype(float).isin(ages)]
    return frame.reset_index(drop=True)


def plot_isochrone_overlay(
    ax: Axes,
    *,
    ages_myr: Sequence[float] = DEFAULT_AGES_MYR,
    path: Path | None = None,
    feh: float = 0.0,
    colors: Sequence[str] | None = None,
    lw: float = 1.6,
    zorder: float = 5,
) -> list:
    """Overlay isochrone tracks on a CMD axes (``bp_rp``, ``absolute_g_mag``).

    Returns the list of Line2D artists. Tracks are teaching overlays — not fits.
    """
    iso = load_isochrones(path, ages_myr=ages_myr, feh=feh)
    if colors is None:
        colors = ("C3", "C1", "C2", "C4", "C5")
    lines = []
    for i, age in enumerate(ages_myr):
        track = iso.loc[np.isclose(iso["age_myr"].astype(float), float(age))]
        if track.empty:
            continue
        # Draw MS then hook in colour order within each phase for a clean curve.
        parts = []
        if "phase" in track.columns:
            for phase in ("MS", "hook"):
                sub = track.loc[track["phase"] == phase].sort_values("bp_rp")
                if len(sub):
                    parts.append(sub)
        else:
            parts.append(track.sort_values("bp_rp"))
        color = colors[i % len(colors)]
        label = (
            rf"${int(age)}\,\mathrm{{Myr}}$"
            if float(age).is_integer()
            else rf"${age}\,\mathrm{{Myr}}$"
        )
        first = True
        for part in parts:
            (ln,) = ax.plot(
                part["bp_rp"],
                part["absolute_g_mag"],
                color=color,
                lw=lw,
                zorder=zorder,
                label=label if first else None,
            )
            lines.append(ln)
            first = False
    return lines
