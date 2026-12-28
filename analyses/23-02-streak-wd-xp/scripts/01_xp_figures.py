#!/usr/bin/env python3
"""XP spectra of the Kiel streak: what GSP-Phot was looking at.

Reads ``groups.parquet`` and ``xp_coefficients.parquet`` (``00_fetch_xp.py``),
converts coefficients to sampled, flux-calibrated spectra with GaiaXPy
(``uv sync --group xp``), and writes figures + ``img/summary.json``.

GaiaXPy 3.0 was built for DR3 bases; the spectral-colour vs observed BP-RP panel
is the sanity check that the DR4 coefficients calibrate sensibly.
"""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots

ANALYSIS_ID = "23-02-streak-wd-xp"

WAVE = np.arange(336.0, 1021.0, 2.0)  # nm
NORM_BAND = (500.0, 600.0)
BLUE_BAND = (440.0, 500.0)
RED_BAND = (640.0, 760.0)
# Balmer line windows: (centre, half-width, blue continuum, red continuum), nm.
BALMER = {
    "Hbeta": (486.1, 6.0, (456.0, 466.0), (506.0, 516.0)),
    "Halpha": (656.3, 6.0, (616.0, 626.0), (696.0, 706.0)),
}
LINES = {r"H$\alpha$": 656.3, r"H$\beta$": 486.1, r"H$\gamma$": 434.0, r"H$\delta$": 410.2}
DA_DEPTH = 0.10  # Hbeta depth above which a spectrum is called DA-like (stated, not tuned)

COLOUR_BINS = [-0.45, -0.30, -0.15, 0.0, 0.15, 0.30, 0.45, 0.60]  # BP−RP bin edges, figure 6
MIN_PER_BIN = 5  # draw a bin only when both groups have at least this many spectra
N_BOOT = 300

GROUPS = ["streak_wd", "hot_wd", "cool_wd", "ms_6500"]
LABELS = {
    "streak_wd": "WDs in Kiel streak",
    "hot_wd": "hot WDs outside streak",
    "cool_wd": "cool WDs (BP−RP 0.7–1.0)",
    "ms_6500": "6500 K dwarfs (control)",
}
COLORS = {"streak_wd": "#f47230", "hot_wd": "#257de0", "cool_wd": "#00b894", "ms_6500": "#6a4ce2"}


def _band_mean(flux: np.ndarray, band: tuple[float, float]) -> np.ndarray:
    m = (WAVE >= band[0]) & (WAVE <= band[1])
    return np.nanmean(flux[:, m], axis=1)


def calibrate(xp: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    from gaiaxpy import calibrate as gxp_calibrate

    frame = xp.copy()
    for col in frame.columns:
        if col.endswith(("_coefficients", "_coefficient_errors", "_coefficient_correlations")):
            frame[col] = frame[col].apply(lambda v: np.asarray(v, dtype=float))
    spectra, _ = gxp_calibrate(frame, sampling=WAVE, save_file=False)
    flux = np.vstack(spectra["flux"].to_numpy()).astype(float)
    err = np.vstack(spectra["flux_error"].to_numpy()).astype(float)
    order = pd.Index(spectra["source_id"]).get_indexer(xp["source_id"])
    return flux[order], err[order]


def balmer_depth(norm: np.ndarray, line: str) -> np.ndarray:
    centre, half, blue, red = BALMER[line]
    fb, fr = _band_mean(norm, blue), _band_mean(norm, red)
    wb, wr = np.mean(blue), np.mean(red)
    cont = fb + (fr - fb) * (centre - wb) / (wr - wb)
    core = _band_mean(norm, (centre - half, centre + half))
    return 1.0 - core / cont


def _mark_lines(ax, ymax: float, labels: bool = True) -> None:
    for name, w in LINES.items():
        ax.axvline(w, color="0.6", lw=0.8, ls=":")
        if labels:
            ax.text(w, ymax, name, ha="center", va="bottom", fontsize=8, color="0.35")


def main() -> None:
    paths = analysis_paths(ANALYSIS_ID)
    out = paths.img_dir
    out.mkdir(parents=True, exist_ok=True)
    configure_plots()

    groups = pd.read_parquet(paths.cache_dir / "groups.parquet")
    final = paths.cache_dir / "xp_coefficients.parquet"
    if final.is_file():
        xp, partial = pd.read_parquet(final), False
    else:
        # Download still running: use the batches cached so far (groups are interleaved,
        # so a partial set stays balanced). Outputs are marked partial in summary.json.
        batches = sorted((paths.cache_dir / "xp_batches").glob("xp_*.parquet"))
        if not batches:
            raise FileNotFoundError("No XP spectra yet; run 00_fetch_xp.py")
        xp, partial = pd.concat([pd.read_parquet(b) for b in batches], ignore_index=True), True
    xp = xp[xp["source_id"].isin(groups["source_id"])].drop_duplicates("source_id").reset_index(drop=True)
    flux, err = calibrate(xp)
    meta = xp[["source_id"]].merge(groups, on="source_id", how="left")

    norm_level = _band_mean(flux, NORM_BAND)
    good = np.isfinite(norm_level) & (norm_level > 0)
    flux, err, meta, norm_level = flux[good], err[good], meta[good].reset_index(drop=True), norm_level[good]
    norm = flux / norm_level[:, None]
    meta["spec_colour"] = -2.5 * np.log10(_band_mean(flux, BLUE_BAND) / _band_mean(flux, RED_BAND))
    meta["snr"] = np.nanmedian(flux[:, (WAVE > 400) & (WAVE < 900)], axis=1) / np.nanmedian(
        err[:, (WAVE > 400) & (WAVE < 900)], axis=1)
    for line in BALMER:
        meta[f"depth_{line}"] = balmer_depth(norm, line)
    np.savez_compressed(paths.cache_dir / "xp_sampled.npz", wave=WAVE, flux=flux, flux_error=err,
                        source_id=meta["source_id"].to_numpy())
    meta.to_parquet(paths.cache_dir / "xp_features.parquet", index=False)
    figures: list[str] = []

    # 1 — Median normalised spectrum per group.
    fig, ax = plt.subplots(figsize=(11, 5.6))
    for g in GROUPS:
        sel = (meta["group"] == g).to_numpy()
        if sel.sum() < 5:
            continue
        lo, med, hi = np.nanpercentile(norm[sel], [16, 50, 84], axis=0)
        ax.fill_between(WAVE, lo, hi, color=COLORS[g], alpha=0.15, linewidth=0)
        ax.plot(WAVE, med, color=COLORS[g], lw=2, label=f"{LABELS[g]} ($N={sel.sum():,}$)")
    _mark_lines(ax, 3.5)
    ax.set_xlim(WAVE[0], WAVE[-1])
    ax.set_ylim(0, 3.5)  # faint spectra blow up below ~380 nm
    ax.set_xlabel("wavelength (nm)")
    ax.set_ylabel(f"flux / mean flux {NORM_BAND[0]:.0f}–{NORM_BAND[1]:.0f} nm")
    ax.set_title("XP mean spectra: median and 16–84% band per group")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(out / "xp_group_medians.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append("xp_group_medians.png")

    # 2 — Every spectrum, sorted by observed colour: streak vs hot WDs outside it.
    fig, axes = plt.subplots(1, 2, figsize=(14, 6.2), sharex=True)
    for ax, g in zip(axes, ("streak_wd", "hot_wd")):
        sel = np.where((meta["group"] == g).to_numpy())[0]
        sel = sel[np.argsort(meta.loc[sel, "bp_rp"].to_numpy())]
        img = np.log10(np.clip(norm[sel], 1e-2, None))
        mesh = ax.imshow(img, aspect="auto", origin="lower", cmap="magma", vmin=-0.6, vmax=0.4,
                         extent=(WAVE[0], WAVE[-1], 0, len(sel)), interpolation="nearest")
        ticks = np.linspace(0, len(sel) - 1, 6).astype(int) if len(sel) else []
        ax.set_yticks(ticks + 0.5 if len(sel) else [])
        ax.set_yticklabels([f"{meta.loc[sel[t], 'bp_rp']:.2f}" for t in ticks] if len(sel) else [])
        ax.set_ylabel("observed BP−RP (sorted)")
        ax.set_xlabel("wavelength (nm)")
        ax.set_title(f"{LABELS[g]} ($N={len(sel):,}$)")
        for w in LINES.values():
            ax.axvline(w, color="w", lw=0.5, ls=":", alpha=0.6)
    fig.colorbar(mesh, ax=axes, pad=0.01, label="log$_{10}$ normalised flux")
    fig.savefig(out / "xp_sorted_spectra.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append("xp_sorted_spectra.png")

    # 3 — Balmer depth vs colour.
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.0), sharex=True)
    for ax, line, title in ((axes[0], "Hbeta", r"H$\beta$ depth"), (axes[1], "Halpha", r"H$\alpha$ depth")):
        for g in GROUPS:
            sel = meta["group"] == g
            ax.scatter(meta.loc[sel, "bp_rp"], meta.loc[sel, f"depth_{line}"], s=6, alpha=0.5,
                       color=COLORS[g], linewidths=0, label=LABELS[g])
        ax.axhline(0, color="0.4", lw=0.8)
        ax.set_ylim(-0.4, 0.8)
        ax.set_xlabel("observed BP−RP (mag)")
        ax.set_ylabel("1 − core / continuum")
        ax.set_title(title)
    axes[0].axhline(DA_DEPTH, color="#ec4647", lw=1, ls="--", label=f"DA-like threshold {DA_DEPTH}")
    axes[0].legend(frameon=True, markerscale=3, fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "xp_balmer_vs_colour.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append("xp_balmer_vs_colour.png")

    # 4 — Sanity + signal-to-noise: is the calibration sane, and is the streak the noisy end?
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.0))
    for g in GROUPS:
        sel = meta["group"] == g
        axes[0].scatter(meta.loc[sel, "bp_rp"], meta.loc[sel, "spec_colour"], s=6, alpha=0.5,
                        color=COLORS[g], linewidths=0, label=LABELS[g])
        axes[1].scatter(meta.loc[sel, "phot_g_mean_mag"], meta.loc[sel, "snr"], s=6, alpha=0.5,
                        color=COLORS[g], linewidths=0, label=LABELS[g])
    axes[0].set_xlabel("observed BP−RP (mag)")
    axes[0].set_ylabel(f"XP colour {BLUE_BAND[0]:.0f}–{BLUE_BAND[1]:.0f} vs {RED_BAND[0]:.0f}–{RED_BAND[1]:.0f} nm (mag)")
    axes[0].set_title("Calibration check: XP colour tracks observed colour")
    axes[1].set_yscale("log")
    axes[1].set_xlabel(r"$G$ (mag)")
    axes[1].set_ylabel("median flux / flux error, 400–900 nm")
    axes[1].set_title("Spectrum signal-to-noise")
    axes[1].legend(frameon=True, markerscale=3, fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "xp_calibration_snr.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append("xp_calibration_snr.png")

    # 5 — Inside the streak: GSP-Phot sub-tracks against brightness and Balmer depth.
    s = meta[meta["group"] == "streak_wd"]
    fig, axes = plt.subplots(1, 3, figsize=(17, 4.8), sharex=True, sharey=True)
    for ax, col, label, cmap in (
        (axes[0], "phot_g_mean_mag", r"$G$ (mag)", "viridis"),
        (axes[1], "depth_Hbeta", r"H$\beta$ depth", "cividis"),
        (axes[2], "bp_rp", "observed BP−RP", "plasma"),
    ):
        # Clip the colour range to the 2–98th percentile so one outlier cannot flatten the panel.
        lo, hi = np.nanpercentile(s[col], [2, 98]) if len(s) else (None, None)
        sc = ax.scatter(s["teff_gspphot"], s["logg_gspphot"], c=s[col], s=8, cmap=cmap, linewidths=0,
                        vmin=lo, vmax=hi)
        fig.colorbar(sc, ax=ax, pad=0.02, label=label)
        ax.set_xlabel(r"GSP-Phot $T_{\mathrm{eff}}$ (K)")
        ax.set_title(f"Streak coloured by {label}")
    axes[0].set_ylabel(r"GSP-Phot $\log g$")
    axes[0].invert_xaxis()
    axes[0].invert_yaxis()
    fig.tight_layout()
    fig.savefig(out / "xp_streak_subtracks.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append("xp_streak_subtracks.png")

    # 6 — Colour-matched comparison: streak vs hot WDs outside it, in bins of observed BP−RP.
    # The groups have different colour mixes (streak median BP−RP is redder), so the
    # all-colour medians in figure 1 confound "in the streak" with "redder". Within a bin
    # the colour is held fixed; the bootstrap band says how big a difference noise alone makes.
    rng = np.random.default_rng(20261222)
    edges = COLOUR_BINS
    nb = len(edges) - 1
    fig, axes = plt.subplots(2, nb, figsize=(2.6 * nb, 5.6), sharex=True, sharey="row",
                             gridspec_kw={"height_ratios": [2.2, 1]})
    in_band = (WAVE >= 400) & (WAVE <= 900)
    matched = []
    for i in range(nb):
        a, b = edges[i], edges[i + 1]
        top, bot = axes[0, i], axes[1, i]
        sel = {g: np.where(((meta["group"] == g) & (meta["bp_rp"] >= a) & (meta["bp_rp"] < b)).to_numpy())[0]
               for g in ("streak_wd", "hot_wd")}
        ns, nh = len(sel["streak_wd"]), len(sel["hot_wd"])
        top.set_title(f"BP−RP {a:+.2f}…{b:+.2f}\n$N$ = {ns} streak / {nh} other", fontsize=9)
        row = {"bp_rp_bin": [a, b], "n_streak": ns, "n_hot": nh}
        if min(ns, nh) < MIN_PER_BIN:
            top.text(0.5, 0.5, f"fewer than {MIN_PER_BIN}\nin a group", transform=top.transAxes,
                     ha="center", va="center", fontsize=9, color="0.4")
            matched.append(row)
            continue
        meds = {}
        for g in ("streak_wd", "hot_wd"):
            lo, med, hi = np.nanpercentile(norm[sel[g]], [16, 50, 84], axis=0)
            top.fill_between(WAVE, lo, hi, color=COLORS[g], alpha=0.15, linewidth=0)
            top.plot(WAVE, med, color=COLORS[g], lw=1.6, label=LABELS[g])
            meds[g] = med
        diff = meds["streak_wd"] - meds["hot_wd"]
        boot = np.empty((N_BOOT, len(WAVE)))
        for k in range(N_BOOT):
            bs = rng.choice(sel["streak_wd"], ns)
            bh = rng.choice(sel["hot_wd"], nh)
            boot[k] = np.nanmedian(norm[bs], axis=0) - np.nanmedian(norm[bh], axis=0)
        sig = np.nanstd(boot, axis=0)
        bot.fill_between(WAVE, -2 * sig, 2 * sig, color="0.6", alpha=0.35, linewidth=0,
                         label="±2σ bootstrap")
        bot.plot(WAVE, diff, color="0.15", lw=1.2, label="streak − other")
        bot.axhline(0, color="0.4", lw=0.6)
        within = np.abs(diff[in_band]) <= 2 * sig[in_band]
        row.update({
            "frac_400_900_within_2sigma": round(float(np.mean(within)), 3),
            "mean_abs_diff_400_900": round(float(np.nanmean(np.abs(diff[in_band]))), 3),
            "median_depth_Hbeta_streak": round(float(meta["depth_Hbeta"].iloc[sel["streak_wd"]].median()), 3),
            "median_depth_Hbeta_hot": round(float(meta["depth_Hbeta"].iloc[sel["hot_wd"]].median()), 3),
            "median_snr_streak": round(float(meta["snr"].iloc[sel["streak_wd"]].median()), 1),
            "median_snr_hot": round(float(meta["snr"].iloc[sel["hot_wd"]].median()), 1),
        })
        matched.append(row)
    for ax in axes[0]:
        _mark_lines(ax, 3.0, labels=False)  # narrow panels: labels would hit the titles
        ax.set_ylim(0, 3.0)
    for ax in axes[1]:
        ax.set_ylim(-0.8, 0.8)
        ax.set_xlabel("λ (nm)")
    axes[0, 0].set_xlim(WAVE[0], WAVE[-1])
    axes[0, 0].set_ylabel("flux / mean 500–600 nm")
    axes[1, 0].set_ylabel("difference")
    axes[0, 0].legend(frameon=False, fontsize=8, loc="upper right")
    axes[1, 0].legend(frameon=False, fontsize=7, loc="lower right")
    fig.suptitle("Colour-matched XP medians: Kiel-streak WDs vs hot WDs outside the streak", y=1.0)
    fig.tight_layout()
    fig.savefig(out / "xp_colour_matched.png", dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append("xp_colour_matched.png")

    # Summary numbers.
    def gstats(g: str) -> dict:
        d = meta[meta["group"] == g]
        n_req = int((groups["group"] == g).sum())
        return {
            "n_requested": n_req,
            "n_with_xp": int(len(d)),
            "median_g": round(float(d["phot_g_mean_mag"].median()), 2) if len(d) else None,
            "median_snr": round(float(d["snr"].median()), 2) if len(d) else None,
            "median_depth_Hbeta": round(float(d["depth_Hbeta"].median()), 3) if len(d) else None,
            "median_depth_Halpha": round(float(d["depth_Halpha"].median()), 3) if len(d) else None,
            "frac_da_like": round(float((d["depth_Hbeta"] > DA_DEPTH).mean()), 3) if len(d) else None,
        }

    ok = np.isfinite(meta["spec_colour"]) & np.isfinite(meta["bp_rp"])
    summary = {
        "partial_download": partial,
        "groups": {g: gstats(g) for g in GROUPS},
        "calibration_check": {
            "pearson_spec_colour_vs_bp_rp": round(float(np.corrcoef(meta.loc[ok, "spec_colour"],
                                                                    meta.loc[ok, "bp_rp"])[0, 1]), 3),
            "pearson_snr_gt_5": round(float(np.corrcoef(meta.loc[ok & (meta["snr"] > 5), "spec_colour"],
                                                        meta.loc[ok & (meta["snr"] > 5), "bp_rp"])[0, 1]), 3),
            "n_snr_gt_5": int((ok & (meta["snr"] > 5)).sum()),
        },
        "streak_internal": {
            "spearman_logg_vs_g": round(float(s[["logg_gspphot", "phot_g_mean_mag"]].corr("spearman").iloc[0, 1]), 3),
            "spearman_logg_vs_hbeta": round(float(s[["logg_gspphot", "depth_Hbeta"]].corr("spearman").iloc[0, 1]), 3),
            "spearman_teff_vs_bp_rp": round(float(s[["teff_gspphot", "bp_rp"]].corr("spearman").iloc[0, 1]), 3),
        },
        "colour_matched": matched,
        "thresholds": {"da_depth": DA_DEPTH, "balmer": BALMER, "norm_band": NORM_BAND},
        "figures": figures,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
