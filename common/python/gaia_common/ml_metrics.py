"""Calibration helpers for exploration ML (reliability + Brier)."""

from __future__ import annotations

import numpy as np
from matplotlib.axes import Axes
from numpy.typing import ArrayLike


def brier_score(y_true: ArrayLike, y_prob: ArrayLike) -> float:
    """Mean squared error between binary labels and predicted probabilities."""
    y = np.asarray(y_true, dtype=float)
    p = np.asarray(y_prob, dtype=float)
    mask = np.isfinite(y) & np.isfinite(p)
    if not mask.any():
        return float("nan")
    return float(np.mean((p[mask] - y[mask]) ** 2))


def reliability_curve(
    y_true: ArrayLike,
    y_prob: ArrayLike,
    *,
    n_bins: int = 10,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Bin predicted probabilities; return ``(bin_centers, frac_positive, counts)``."""
    y = np.asarray(y_true, dtype=float)
    p = np.asarray(y_prob, dtype=float)
    mask = np.isfinite(y) & np.isfinite(p)
    y, p = y[mask], p[mask]
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    centers = 0.5 * (edges[:-1] + edges[1:])
    frac = np.full(n_bins, np.nan)
    counts = np.zeros(n_bins, dtype=int)
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        in_bin = (p >= lo) & (p < hi if i < n_bins - 1 else p <= hi)
        counts[i] = int(in_bin.sum())
        if counts[i] > 0:
            frac[i] = float(y[in_bin].mean())
    return centers, frac, counts


def plot_reliability(
    y_true: ArrayLike,
    y_prob: ArrayLike,
    *,
    ax: Axes,
    n_bins: int = 10,
    label: str | None = None,
) -> dict[str, float]:
    """Draw a reliability diagram on ``ax``; return ``{brier, n}``."""
    centers, frac, counts = reliability_curve(y_true, y_prob, n_bins=n_bins)
    ok = counts > 0
    ax.plot([0, 1], [0, 1], ls="--", color="0.5", lw=1, label="perfect")
    ax.plot(centers[ok], frac[ok], "o-", label=label)
    ax.set_xlabel("Predicted probability")
    ax.set_ylabel("Observed fraction")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect("equal")
    brier = brier_score(y_true, y_prob)
    n = int(np.isfinite(np.asarray(y_true, dtype=float)).sum())
    return {"brier": brier, "n": n}
