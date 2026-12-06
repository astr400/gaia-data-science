"""Matplotlib defaults and CMD helpers for Gaia analyses."""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
from astropy.visualization import quantity_support
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from numpy.typing import ArrayLike


def configure_plots() -> None:
    """Enable Quantity-aware axes and a clean grid style."""
    quantity_support()
    style = (
        "seaborn-v0_8-whitegrid"
        if "seaborn-v0_8-whitegrid" in plt.style.available
        else "default"
    )
    plt.style.use(style)


def plot_cmd(
    bp_rp: ArrayLike,
    absolute_g_mag: ArrayLike,
    *,
    ax: Axes | None = None,
    gridsize: int = 120,
    cmap: str = "viridis",
    title: str | None = "Gaia DR4 colour–magnitude diagram",
    xlim: tuple[float, float] | None = (-0.5, 3.5),
    ylim: tuple[float, float] | None = (-2.0, 14.0),
    mincnt: int = 3,
    linewidths: float = 0.0,
) -> tuple[Figure, Axes]:
    r"""Density CMD: absolute G vs BP-RP (hot/blue left, bright up).

    ``ylim`` is in astronomical sense (faint end larger); the axis is inverted
    so bright stars plot toward the top. ``mincnt`` suppresses singleton hexes
    that clutter the inter-sequence field.
    """
    if ax is None:
        fig, ax = plt.subplots(figsize=(8.0, 7.0))
    else:
        fig = ax.figure

    x = np.asarray(bp_rp, dtype=float)
    y = np.asarray(absolute_g_mag, dtype=float)
    mask = np.isfinite(x) & np.isfinite(y)
    if xlim is not None:
        mask &= (x >= xlim[0]) & (x <= xlim[1])
    if ylim is not None:
        mask &= (y >= ylim[0]) & (y <= ylim[1])

    hb = ax.hexbin(
        x[mask],
        y[mask],
        gridsize=gridsize,
        cmap=cmap,
        mincnt=mincnt,
        bins="log",
        linewidths=linewidths,
        extent=None if xlim is None or ylim is None else (xlim[0], xlim[1], ylim[0], ylim[1]),
    )
    fig.colorbar(hb, ax=ax, label=r"$\log_{10}\,N$ per hex", pad=0.02, fraction=0.046)
    ax.set_xlabel(r"$\mathrm{BP}-\mathrm{RP}$ (mag)")
    ax.set_ylabel(r"$M_G$ (mag)")
    if xlim is not None:
        ax.set_xlim(*xlim)
    if ylim is not None:
        ax.set_ylim(*ylim)
    # Bright up; avoid double-flip when called on shared axes.
    if not ax.yaxis_inverted():
        ax.invert_yaxis()
    if title:
        ax.set_title(title)
    return fig, ax


def annotate_cmd_ridges(
    ax: Axes,
    *,
    labels: dict[str, tuple[float, float]] | None = None,
    arrows: bool = True,
) -> None:
    """Qualitative ridge labels (MS / red clump / giants / WD) — not fitted.

    Coordinates are $(BP-RP,\\,M_G)$ in the usual CMD frame (bright $=\\mathrm{small}\\,M_G$).
    """
    # (label_xy, tip_xy) — tip sits on the ridge; label is offset for readability.
    defaults: dict[str, tuple[tuple[float, float], tuple[float, float]]] = {
        "main sequence": ((2.55, 9.2), (1.85, 7.8)),
        "red clump": ((2.55, 0.35), (1.25, 0.7)),
        "RGB / giants": ((2.85, 2.2), (1.85, 1.4)),
        "WD region": ((1.15, 13.2), (0.35, 12.2)),
    }
    if labels is not None:
        # Simple API: map name → label position only (tip = label).
        items = {
            name: ((xy[0], xy[1]), (xy[0], xy[1])) for name, xy in labels.items()
        }
    else:
        items = defaults

    for text, (label_xy, tip_xy) in items.items():
        if arrows and tip_xy != label_xy:
            ax.annotate(
                text,
                xy=tip_xy,
                xytext=label_xy,
                fontsize=9,
                color="0.1",
                ha="left",
                va="center",
                arrowprops={
                    "arrowstyle": "->",
                    "color": "0.25",
                    "lw": 0.9,
                    "shrinkA": 0,
                    "shrinkB": 2,
                },
                bbox={
                    "boxstyle": "round,pad=0.22",
                    "facecolor": "white",
                    "alpha": 0.8,
                    "edgecolor": "0.75",
                    "linewidth": 0.6,
                },
            )
        else:
            ax.annotate(
                text,
                xy=label_xy,
                fontsize=9,
                color="0.1",
                ha="center",
                va="center",
                bbox={
                    "boxstyle": "round,pad=0.22",
                    "facecolor": "white",
                    "alpha": 0.8,
                    "edgecolor": "0.75",
                    "linewidth": 0.6,
                },
            )
