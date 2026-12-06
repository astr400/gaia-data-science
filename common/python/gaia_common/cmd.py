"""Colour–magnitude / HR helpers for Gaia photometry + parallax."""

from __future__ import annotations

import numpy as np
import pandas as pd
from numpy.typing import ArrayLike


def absolute_g_magnitude(
    phot_g_mean_mag: ArrayLike,
    parallax_mas: ArrayLike,
) -> np.ndarray:
    """Absolute G magnitude from apparent G and parallax in milliarcseconds.

    $$
    M_G = G + 5\\log_{10}(\\varpi_{\\mathrm{mas}}) - 10
    $$

    Requires positive parallax. Non-positive or non-finite inputs yield NaN.
    """
    g_mag = np.asarray(phot_g_mean_mag, dtype=float)
    parallax = np.asarray(parallax_mas, dtype=float)
    out = np.full_like(g_mag, np.nan, dtype=float)
    ok = np.isfinite(g_mag) & np.isfinite(parallax) & (parallax > 0)
    out[ok] = g_mag[ok] + 5.0 * np.log10(parallax[ok]) - 10.0
    return out


def add_absolute_g_mag(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with ``absolute_g_mag`` derived from G and parallax."""
    out = frame.copy()
    out["absolute_g_mag"] = absolute_g_magnitude(
        out["phot_g_mean_mag"],
        out["parallax"],
    )
    return out
