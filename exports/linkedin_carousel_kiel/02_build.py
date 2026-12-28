#!/usr/bin/env python3
"""Draw the five Kiel-diagram slides (1080 x 1350) and join them into one PDF.

``uv run python exports/linkedin_carousel_kiel/02_build.py``; needs the outputs of
``01_extract.py``. Every measured number on a slide is read from ``carousel_data.npz``.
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
Z = np.load(HERE / "carousel_data.npz")
EXT = (3000, 9000, 0.0, 5.5)
BLOCK, STREAK = (7300, 6000, 2.5, 3.5), (7200, 6000, 0.8, 1.5)
METAL = plt.get_cmap("coolwarm").copy()
METAL.set_bad(BG)
COUNT = plt.get_cmap("inferno").copy()
COUNT.set_bad(BG)


def pct(x):
    return f"{100 * float(x):.0f}%"


def slide(n: int, title: str, sub: str):
    fig = plt.figure(figsize=(10.8, 13.5), facecolor=BG)
    fig.text(0.07, 0.945, title, color=INK, fontsize=50, weight="black", va="top", linespacing=1.08)
    fig.text(0.07, 0.8, sub, color=SOFT, fontsize=25, va="top", linespacing=1.35)
    fig.text(0.07, 0.03, "Data: ESA/Gaia/DPAC, Gaia DR4", color=SOFT, fontsize=17)
    fig.text(0.93, 0.03, f"{n} / 5", color=SOFT, fontsize=17, ha="right")
    return fig


def kiel(fig, box, what, *, xlim=(9000, 3000), ylim=(5.5, 0)):
    ax = fig.add_axes(box, facecolor=BG)
    if isinstance(what, str) and what.endswith(".png"):
        # The scatter images were drawn with exactly these limits.
        ax.imshow(plt.imread(HERE / what), extent=(9000, 3000, 5.5, 0), aspect="auto")
    elif what.startswith("mh"):
        ax.imshow(np.ma.masked_invalid(Z[what].T), origin="lower", extent=EXT, aspect="auto", cmap=METAL,
                  vmin=-1, vmax=0.5, interpolation="nearest")
    else:
        ax.imshow(np.ma.masked_equal(Z[what].T, 0), origin="lower", extent=EXT, aspect="auto", cmap=COUNT,
                  norm=LogNorm(0.3, Z["count"].max()), interpolation="nearest")
    ax.set(xlim=xlim, ylim=ylim, xticks=[], yticks=[])
    for s in ax.spines.values():
        s.set_visible(False)
    return ax


def outline(ax, box, name=None):
    t0, t1, g0, g1 = box
    ax.plot([t0, t1, t1, t0, t0], [g0, g0, g1, g1, g0], color=INK, lw=2, ls=(0, (4, 2)))
    if name:
        ax.text(t0, g0 - 0.07, name, color=INK, fontsize=21, weight="bold", va="bottom")


def metal_key(fig, x, y, w=0.26):
    ax = fig.add_axes((x, y, w, 0.011))
    ax.imshow(np.linspace(0, 1, 200)[None], aspect="auto", cmap=METAL)
    ax.axis("off")
    fig.text(x, y - 0.008, "fewer metals", color=SOFT, fontsize=17, va="top")
    fig.text(x + w, y - 0.008, "more", color=SOFT, fontsize=17, va="top", ha="right")


def one():
    fig = slide(1, "2.3 million stars.\nTwo shapes mislead", "Each dot is a star, placed by the temperature and\nsurface gravity Gaia's software worked out for it.")
    ax = kiel(fig, (0.1, 0.13, 0.83, 0.57), "scatter_wide.png")
    outline(ax, BLOCK, "A red block")
    outline(ax, STREAK, "A blue streak")
    arrow = {"arrowstyle": "->", "color": SOFT, "lw": 1.5}
    ax.annotate("", (1, -0.02), (0, -0.02), xycoords="axes fraction", arrowprops=arrow)
    ax.text(0, -0.032, "hotter", transform=ax.transAxes, color=SOFT, fontsize=18, va="top")
    ax.text(1, -0.032, "cooler", transform=ax.transAxes, color=SOFT, fontsize=18, va="top", ha="right")
    ax.annotate("", (-0.02, 1), (-0.02, 0), xycoords="axes fraction", arrowprops=arrow)
    ax.text(-0.032, 1, "weaker gravity, larger stars", transform=ax.transAxes, color=SOFT, fontsize=18, rotation=90, ha="right", va="top")
    metal_key(fig, 0.385, 0.098)
    return fig


def two():
    share = 100 * float(Z["n_block"]) / float(Z["n_all"])
    fig = slide(2, "The boldest shape\nholds few stars", f"The same {int(Z['n_seen']):,} stars, drawn two ways.")
    for x, what, name, sub in ((0.07, "scatter_tall.png", "One dot per star", "a few dots can fill a large area"),
                               (0.515, "count", "Counting the stars", "brighter means more stars")):
        ax = kiel(fig, (x, 0.235, 0.415, 0.42), what)
        outline(ax, BLOCK)
        fig.text(x, 0.7, name, color=INK, fontsize=25, weight="bold")
        fig.text(x, 0.671, sub, color=SOFT, fontsize=19)
    fig.text(0.07, 0.205, "Across: hot to cool.  Up: weaker gravity.  Left panel: red means more metals.", color=SOFT, fontsize=18)
    fig.text(0.07, 0.13, f"The boxed block holds just {share:.1f}% of the stars.\nThe eye reads painted area, not number of stars.", color=INK, fontsize=27, weight="bold", va="center", linespacing=1.3)
    return fig


def three():
    fig = slide(3, "So what are\nthese stars?", "Checking them against facts the diagram doesn't show\npoints to poor fits in both shapes.")
    rows = ((0.435, BLOCK, (7500, 5800), (3.6, 2.4), "The red block", (
                f"{pct(Z['block_near_plane'])} lie near the Milky Way's dusty\ndisc. For ordinary stars fitted at the\nsame temperature, it's {pct(Z['dwarf_near_plane'])}.",
                "Dust reddens starlight, so a dusty\nstar is easily given the wrong\ntemperature.")),
            (0.105, STREAK, (7400, 5800), (1.6, 0.7), "The blue streak", (
                f"{pct(Z['streak_wd'])} are where white dwarfs sit by\ncolour and brightness: tiny, dense\nstars, labelled here as giants.",
                f"Their colours vary widely, yet half\nwere fitted within {float(Z['streak_teff_iqr']):.0f} degrees of\neach other.")))
    for y, box, xl, yl, name, facts in rows:
        ax = kiel(fig, (0.07, y, 0.33, 0.255), "mh" if box is STREAK else "count", xlim=xl, ylim=yl)
        outline(ax, box)
        fig.text(0.44, y + 0.255, name, color=HOT, fontsize=30, weight="black", va="top")
        fig.text(0.44, y + 0.21, facts[0], color=INK, fontsize=23, va="top", linespacing=1.28)
        fig.text(0.44, y + 0.1, facts[1], color=SOFT, fontsize=23, va="top", linespacing=1.28)
    fig.text(0.07, 0.425, "brighter: more stars", color=SOFT, fontsize=16, va="top")
    fig.text(0.07, 0.095, "blue: fitted as metal-poor", color=SOFT, fontsize=16, va="top")
    return fig


def four():
    lost = 1 - float(Z["n_keep"]) / float(Z["n_all"])
    fig = slide(4, "Filter with care,\nand they fade", "We dropped very dusty stars, white dwarfs, and stars\nwith uncertain distances or fits.")
    for x, what, name, sub in ((0.07, "mh", "All stars", f"{int(Z['n_all']):,}"), (0.515, "mh_cut", "After the cuts", f"{int(Z['n_keep']):,}")):
        ax = kiel(fig, (x, 0.262, 0.415, 0.375), what)
        outline(ax, BLOCK)
        outline(ax, STREAK)
        fig.text(x, 0.682, name, color=INK, fontsize=25, weight="bold")
        fig.text(x, 0.653, sub + " stars", color=SOFT, fontsize=19)
    fig.text(0.07, 0.217, "Blue: typically few metals.  Red: many.\nSquares with fewer than three stars are left blank.", color=SOFT, fontsize=18, linespacing=1.3)
    fig.text(0.07, 0.135, f"Gone: {pct(1 - Z['block_survive'])} of the block, {pct(1 - Z['streak_survive'])} of the streak, and {pct(lost)} of all stars.\nThe software's own error bars gave no warning: in the\nblock they are as small as for ordinary stars.",
             color=INK, fontsize=24, va="center", linespacing=1.32)
    return fig


def five():
    fig = slide(5, "Before you trust\na pretty plot", "Three checks that work on any large dataset,\nnot just stars.")
    ax = kiel(fig, (0, 0.06, 1, 0.42), "count")
    ax.images[0].set_alpha(0.3)
    ax.set_zorder(-1)
    for k, t in enumerate(("Count the points, don't just draw them", "Test odd shapes with other data", "Say what your filters removed")):
        fig.text(0.07, 0.665 - k * 0.055, "→  " + t, color=INK, fontsize=29, weight="bold")
    fig.text(0.07, 0.46, "github.com/astr400/\ngaia-data-science", color=HOT, fontsize=42, weight="black", va="top", linespacing=1.15)
    fig.text(0.07, 0.115, "This work has made use of data from the European Space Agency (ESA) mission Gaia\n"
             "(cosmos.esa.int/gaia), processed by the Gaia Data Processing and Analysis\nConsortium (DPAC).", color=SOFT, fontsize=16, va="center", linespacing=1.35)
    return fig


def main() -> None:
    with PdfPages(HERE / "gaia_dr4_kiel_carousel.pdf", metadata={"Title": "2.3 million stars. Two shapes mislead: Gaia DR4"}) as pdf:
        for n, make in enumerate((one, two, three, four, five), 1):
            fig = make()
            fig.savefig(HERE / f"slide_{n}.png", dpi=100, facecolor=BG)
            pdf.savefig(fig, dpi=200, facecolor=BG)
            plt.close(fig)


if __name__ == "__main__":
    main()
