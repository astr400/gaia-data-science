#!/usr/bin/env python3
"""One page for an outside reader: the four untyped metal-like stars.

Reads the review tables, the spectra cached by ``04_error_budget.py`` and the
X-Shooter files for A1 cached by ``11_archive_spectra.py``.
Writes ``img/expert_summary.pdf`` (and a PNG copy).
"""

from __future__ import annotations

import importlib.util
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from astropy.io import fits

from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots

CELLS = [("A", 1), ("A", 17), ("A", 22), ("B", 7)]
BLUE, ORANGE, INK, MUTED, GREEN = "#2a78d6", "#eb6834", "#0b0b0b", "#898781", "#008300"


def xshooter(folder, tags, lo: float, hi: float, step: float = 2.0) -> tuple[np.ndarray, np.ndarray]:
    """Inverse-variance mean of the exposures of one arm, then binned (nm)."""
    flux, weight = [], []
    for tag in tags:
        with fits.open(folder / f"ADP_{tag}.fits") as hdu:
            d = hdu[1].data
            wave, f, e, q = d["WAVE"][0].astype(float), d["FLUX"][0].astype(float), d["ERR"][0].astype(float), d["QUAL"][0]
        good = (q == 0) & (e > 0) & np.isfinite(f)
        flux.append(np.where(good, f, 0.0))
        weight.append(np.where(good, 1.0 / np.where(good, e, 1.0) ** 2, 0.0))
    flux, weight = np.array(flux), np.array(weight)
    total = weight.sum(0)
    mean = (flux * weight).sum(0) / np.where(total > 0, total, 1.0)
    edges = np.arange(lo, hi + step, step)
    out = np.full(len(edges) - 1, np.nan)
    for k in range(len(out)):
        m = (wave >= edges[k]) & (wave < edges[k + 1]) & (total > 0)
        if m.sum() > 5:
            mid = np.median(mean[m])
            keep = np.abs(mean[m] - mid) <= 7.4 * np.median(np.abs(mean[m] - mid))  # 5 sigma
            out[k] = np.average(mean[m][keep], weights=total[m][keep])
    return 0.5 * (edges[:-1] + edges[1:]), out


def main() -> None:
    paths = analysis_paths("23-03-wd-chromaticity-oddballs")
    spec = importlib.util.spec_from_file_location("budget", paths.scripts_dir / "04_error_budget.py")
    budget = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(budget)

    queue = pd.read_csv(paths.data_dir / "review_queue.csv").set_index(["snr_tier", "review_order"])
    test = pd.read_csv(paths.data_dir / "error_budget.csv").set_index(["snr_tier", "review_order"])
    every = pd.read_parquet(paths.cache_dir / "error_budget_all.parquet")
    known = every[every["label"].notna() & ~every["in_queue"]]
    passed = {k: (int((g["test"] == "metal-like").sum()), len(g)) for k, g in known.groupby("label")}

    z = np.load(paths.cache_dir / "error_budget_spectra.npz")
    wave, flux, err, smooth = z["wave"], z["flux_value"], z["flux_err"], z["flux_smooth"]
    lin = budget.functionals()
    ref = flux @ lin[0]
    colour = np.log10(ref / (flux @ lin[1]))
    row = {int(s): i for i, s in enumerate(z["source_id"])}
    ordinary = np.flatnonzero(z["source_id"][:, None].__eq__(
        every.loc[every["label"].eq("ordinary") & ~every["in_queue"], "source_id"].to_numpy()).any(1))

    configure_plots()
    fig, axes = plt.subplots(2, 2, figsize=(11, 8.5), facecolor="white")
    fig.subplots_adjust(left=0.05, right=0.985, top=0.775, bottom=0.185, hspace=0.62, wspace=0.12)
    for ax, cell in zip(axes.flat, CELLS):
        q, t = queue.loc[cell], test.loc[cell]
        i = row[int(q["source_id"])]
        near = ordinary[np.argsort(np.abs(colour[ordinary] - colour[i]))[: budget.N_NEAR]]
        p16, p50, p84 = np.percentile(flux[near] / ref[near][:, None], [16, 50, 84], axis=0)
        y, s = flux[i] / ref[i], err[i] / ref[i] * budget.ERR_SCALE
        for band in ("CaHK", "CaI", "Na"):
            ax.axvspan(*budget.BANDS[band], color=ORANGE, alpha=0.15, lw=0)
        ax.fill_between(wave, p16, p84, color=MUTED, alpha=0.35, lw=0)
        ax.plot(wave, p50, color=MUTED, lw=1.1, ls="--", label="ordinary white dwarfs of the same red color (median, 16-84%)")
        ax.fill_between(wave, y - s, y + s, color=BLUE, alpha=0.22, lw=0)
        ax.plot(wave, y, color=BLUE, lw=1.3, label="this star (1σ)")
        ax.plot(wave, smooth[i] / (smooth[i] @ lin[0]), color=INK, lw=0.8, label="this star, smoother basis")
        if cell == ("A", 1):
            folder = paths.cache_dir / "eso_A1"
            red = xshooter(folder, ("057", "078"), 556.0, 950.0)
            norm = np.nanmean(red[1][(red[0] >= 600) & (red[0] <= 640)])
            for n, (x, v) in enumerate((xshooter(folder, ("053", "074"), 370.0, 552.0), red)):
                ax.plot(x, v / norm, color=GREEN, lw=1.1, label="ESO X-Shooter, 2 nm bins (A1 only)" if n == 0 else None)
        inside = (wave > 400) & (wave < 950)
        ax.set(xlim=(370, 950), ylim=(-0.15, max(np.percentile(y[inside], 99), p50[inside].max()) * 1.15))
        ax.tick_params(labelsize=7)
        ax.set_title(
            f"{cell[0]}{cell[1]}.  Gaia DR4 {int(q['source_id'])}\n"
            f"RA {q['ra']:.4f}  Dec {q['dec']:+.4f}   G {q['phot_g_mean_mag']:.2f}   BP−RP {q['bp_rp']:.2f}   S/N {q['snr']:.0f}\n"
            f"violet {t['z_violet']:+.1f}σ   Ca I {t['z_CaI']:+.1f}σ   Mg {t['z_Mg']:+.1f}σ   Na {t['z_Na']:+.1f}σ   "
            f"power {t['power']:.0%}\n"
            f"machine types: Vincent+24 {q['vincent24']}, García-Zamora+23 {q['garciazamora23']}",
            fontsize=7.6, loc="left", color=INK)
    for ax in axes[1]:
        ax.set_xlabel("wavelength (nm)", fontsize=8)
    for ax in axes[:, 0]:
        ax.set_ylabel("flux / flux at 600–640 nm", fontsize=8)

    fig.text(0.05, 0.962, "Four white dwarfs that may be metal-polluted, from Gaia DR4 XP spectra: what do you make of them?",
             fontsize=13, weight="bold", color=INK)
    intro = (
        "These stars lie within 100 pc and have no published spectroscopic type that we found. Archive search: A1 "
        "has public X-Shooter spectra (ESO 114.272S.001, October 2024); none found for the other three in ESO, "
        "SDSS DR18, DESI DR1 or LAMOST DR9. Each passes a test requiring a deficit of at least "
        "3σ both at 385–440 nm and at Ca I, with Ca I deeper than the C2 bands, relative to ordinary white dwarfs of "
        "the same red color. Shaded: "
        "Ca H&K, Ca I, Na D. No extinction correction. We are not white dwarf specialists; the analysis was done "
        "with AI assistance.")
    fig.text(0.05, 0.945, textwrap.fill(intro, 168), fontsize=8.5, va="top", color=INK)
    handles, labels = axes.flat[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.043, 0.878), ncol=4, fontsize=8, frameon=False)

    limits = (
        f"Limits. The test passes {passed['metal'][0]} of {passed['metal'][1]} known polluted and "
        f"{passed['ordinary'][0]} of {passed['ordinary'][1]} known ordinary white dwarfs, so a non-detection says "
        "little. Power: take bright known polluted stars that pass, give them this star's noise, and count the share "
        "that still pass. At 0% (B7), treat the detection as tentative. XP cannot separate calcium from other "
        "violet absorbers. These are not claimed as new: Vincent+2024 predict DZ for all four from the same kind "
        "of data, while García-Zamora+2023 do not.")
    ask = (
        "Questions. (1) In A17, A22 and B7, do the features look real or like XP artifacts? (A1's X-Shooter "
        "spectrum appears to show broad Na D, Mg and Ca.) (2) Is any worth a follow-up spectrum? (3) Is anyone "
        "already working on these stars?")
    fig.text(0.05, 0.128, textwrap.fill(limits, 178), fontsize=8, va="top", color=INK)
    fig.text(0.05, 0.062, textwrap.fill(ask, 178), fontsize=8, va="top", color=INK, weight="bold")
    fig.text(0.05, 0.018, "Methods and code: github.com/astr400/gaia-data-science, analyses/23-03-wd-chromaticity-oddballs. "
             "Data: ESA Gaia DPAC; ESO Science Archive, programme 114.272S.001.", fontsize=7, color=MUTED)
    fig.savefig(paths.img_dir / "expert_summary.pdf")
    fig.savefig(paths.img_dir / "expert_summary.png", dpi=130)
    plt.close(fig)
    print(passed)


if __name__ == "__main__":
    main()
