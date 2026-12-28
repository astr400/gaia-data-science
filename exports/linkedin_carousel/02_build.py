#!/usr/bin/env python3
"""Draw the five carousel slides (1080 x 1350) and join them into one PDF.

``uv run python exports/linkedin_carousel/02_build.py``; needs ``carousel_data.npz`` from
``01_extract.py``. Every star count on a slide is read from that file.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.colors import LogNorm

HERE = Path(__file__).parent
for f in Path("/usr/share/fonts/truetype/lato").glob("Lato-*.ttf"):
    font_manager.fontManager.addfont(f)
plt.rcParams["font.family"] = ["Lato", "DejaVu Sans"]
BG, INK, SOFT, HOT = "#0b0d14", "#ffffff", "#b4b9c6", "#ffb454"
CMAP = plt.get_cmap("inferno").copy()
CMAP.set_bad(BG)
Z = np.load(HERE / "carousel_data.npz")
XR, YR = Z["xr"], Z["yr"]
CREDIT = "Data: ESA/Gaia/DPAC, Gaia DR4"


def slide(n: int, title: str, sub: str):
    fig = plt.figure(figsize=(10.8, 13.5), facecolor=BG)
    fig.text(0.07, 0.945, title, color=INK, fontsize=50, weight="black", va="top", linespacing=1.08)
    fig.text(0.07, 0.8, sub, color=SOFT, fontsize=25, va="top", linespacing=1.35)
    fig.text(0.07, 0.03, CREDIT, color=SOFT, fontsize=17)
    fig.text(0.93, 0.03, f"{n} / 5", color=SOFT, fontsize=17, ha="right")
    return fig


def cmd(fig, box, h, *, ylim=(14.5, -3.5), cmap=CMAP, vmax=None, labels=True):
    ax = fig.add_axes(box, facecolor=BG)
    img = np.ma.masked_equal(h.T, 0)
    ax.imshow(img, origin="lower", extent=(*XR, *YR), aspect="auto", cmap=cmap, interpolation="nearest",
              norm=LogNorm(0.6 if cmap is not CMAP else 0.12, vmax or h.max()))
    ax.set(xlim=(-0.5, 3.5), ylim=ylim, xticks=[], yticks=[])
    for s in ax.spines.values():
        s.set_visible(False)
    if labels:
        ax.annotate("", (1, -0.02), (0, -0.02), xycoords="axes fraction", arrowprops={"arrowstyle": "->", "color": SOFT, "lw": 1.5})
        ax.text(0, -0.032, "bluer, hotter", transform=ax.transAxes, color=SOFT, fontsize=18, va="top")
        ax.text(1, -0.032, "redder", transform=ax.transAxes, color=SOFT, fontsize=18, va="top", ha="right")
        ax.annotate("", (-0.02, 1), (-0.02, 0), xycoords="axes fraction", arrowprops={"arrowstyle": "->", "color": SOFT, "lw": 1.5})
        ax.text(-0.032, 1, "brighter", transform=ax.transAxes, color=SOFT, fontsize=18, rotation=90, ha="right", va="top")
    return ax


def pointer(ax, text, tip, at, ha="left"):
    ax.annotate(text, tip, at, color=INK, fontsize=21, weight="bold", ha=ha, va="center",
                arrowprops={"arrowstyle": "-", "color": INK, "lw": 1.3, "shrinkB": 2})


def one():
    fig = slide(1, "1.2 million stars,\none picture", "Each star is placed by its colour and its brightness\nadjusted for distance. Position hints at life stage.")
    ax = cmd(fig, (0.1, 0.095, 0.83, 0.6), Z["h_field"])
    pointer(ax, "Main sequence\nwhere the Sun sits", (1.0, 5.9), (-0.42, 7.2))
    pointer(ax, "Giants", (1.35, 0.3), (0.75, -2.2), "right")
    pointer(ax, "White dwarfs\nburnt-out cores", (0.12, 12.1), (0.75, 13.1))
    return fig


def pair(fig, left, right, names, subs):
    top = max(Z[left].max(), Z[right].max())
    for x, key, name, sub in zip((0.07, 0.515), (left, right), names, subs):
        cmd(fig, (x, 0.2, 0.415, 0.42), Z[key], vmax=top, labels=False)
        fig.text(x, 0.665, name, color=INK, fontsize=25, weight="bold")
        fig.text(x, 0.636, sub, color=SOFT, fontsize=19)
    fig.text(0.07, 0.172, "Across: blue to red.  Up: faint to bright.", color=SOFT, fontsize=18)


def two():
    fig = slide(2, "Dust blurs\nour view", "Space dust dims starlight and turns it redder. It is\nthickest along the disc of the Milky Way.")
    pair(fig, "h_plane", "h_pole", ("Through the disc", "Away from the disc"),
         (f"{int(Z['n_plane']):,} stars", f"{int(Z['n_pole']):,} stars"))
    fig.text(0.07, 0.125, "The two views also hold different mixes of stars,\nso not every difference is dust.", color=INK, fontsize=22, va="center", linespacing=1.3)
    return fig


def three():
    fig = slide(3, "Take the dust out,\nand structure returns", f"The same {int(Z['n_observed']):,} stars, before and after\nremoving Gaia's dust estimate for each one.")
    pair(fig, "h_observed", "h_corrected", ("As observed", "Dust removed"), ("smeared to the lower right", "a sharp giant branch"))
    fig.text(0.07, 0.125, "A caution: the estimates lean on models of stars. Some\nof the sharpness, and the streaks at the top, may too.", color=INK, fontsize=22, va="center", linespacing=1.3)
    return fig


def four():
    fig = slide(4, "Some stars\nchange brightness", "Different kinds of variable star (orange) favour\ndifferent parts of the picture.")
    grey = plt.get_cmap("gray").copy()
    grey.set_bad(BG)
    kinds = [("Cepheid", "Cepheids", "pulsing giants"), ("RRLyrae", "RR Lyrae", "old pulsing stars"),
             ("EclipsingBinary", "Eclipsing pairs", "one star hides another"), ("YSO", "Young stars", "still settling down"),
             ("Flaring", "Flaring stars", "sudden bursts")]
    w, h = 0.27, 0.215
    for k, (key, name, sub) in enumerate(kinds):
        x, y = 0.07 + (k % 3) * 0.295, 0.425 - (k // 3) * 0.315
        ax = cmd(fig, (x, y, w, h), _shrink(Z["h_field"]), cmap=grey, vmax=6e4, labels=False, ylim=(14.5, -4.5))
        v = Z[f"v_{key}"]
        ax.scatter(v[:, 0], v[:, 1], s=5, color=HOT, alpha=0.6, lw=0)
        fig.text(x, y + h + 0.034, name, color=INK, fontsize=22, weight="bold")
        fig.text(x, y + h + 0.01, sub, color=SOFT, fontsize=17)
    fig.text(0.66, 0.325, "Grey: all 1.2 million\nstars from slide 1.\n\nWe capped how many\nof each kind we drew,\nso don't compare\nthe totals.", color=SOFT, fontsize=19, va="top", linespacing=1.3)
    return fig


def _shrink(h):
    return h.reshape(h.shape[0] // 2, 2, h.shape[1] // 2, 2).sum((1, 3))


def five():
    fig = slide(5, "All of it\nis open", "The samples behind these plots come from an open\nhandbook on Gaia DR4, with code to rebuild them.")
    ax = cmd(fig, (0, 0.06, 1, 0.42), Z["h_field"], labels=False)
    ax.images[0].set_alpha(0.35)
    ax.set_zorder(-1)
    for k, t in enumerate(("How to sample 1% of the sky fairly", "What each quality cut removes", "Where the results can mislead you")):
        fig.text(0.07, 0.665 - k * 0.055, "→  " + t, color=INK, fontsize=29, weight="bold")
    fig.text(0.07, 0.46, "github.com/astr400/\ngaia-data-science", color=HOT, fontsize=42, weight="black", va="top", linespacing=1.15)
    fig.text(0.07, 0.115, "This work has made use of data from the European Space Agency (ESA) mission Gaia\n"
             "(cosmos.esa.int/gaia), processed by the Gaia Data Processing and Analysis\nConsortium (DPAC).", color=SOFT, fontsize=16, va="center", linespacing=1.35)
    return fig


def main() -> None:
    with PdfPages(HERE / "gaia_dr4_carousel.pdf", metadata={"Title": "1.2 million stars, one picture: Gaia DR4"}) as pdf:
        for n, make in enumerate((one, two, three, four, five), 1):
            fig = make()
            fig.savefig(HERE / f"slide_{n}.png", dpi=100, facecolor=BG)
            pdf.savefig(fig, dpi=200, facecolor=BG)
            plt.close(fig)


if __name__ == "__main__":
    main()
