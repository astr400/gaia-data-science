#!/usr/bin/env python3
"""SFD E(B-V) versus TGE and stellar A0 on the handbook extinction sample."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.dust_sfd import configure_dustmaps, ebv_sfd, sfd_data_dir
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

R_V = 3.1


def main() -> None:
    paths = analysis_paths("19-16-external-3d-dust")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    data_dir = configure_dustmaps()
    frame = load_sample(analysis_paths("14-01-tge-vs-stellar-extinction").sample_parquet_path)
    l = pd.to_numeric(frame["l"], errors="coerce").to_numpy(dtype=float)
    b = pd.to_numeric(frame["b"], errors="coerce").to_numpy(dtype=float)
    a_star = pd.to_numeric(frame["azero_gspphot"], errors="coerce").to_numpy(dtype=float)
    a_tge = pd.to_numeric(frame["a0_tge"], errors="coerce").to_numpy(dtype=float)
    abs_b = np.abs(b)

    t0 = time.perf_counter()
    ebv = ebv_sfd(l, b)
    a_sfd = R_V * ebv  # didactic A_V proxy for A0
    elapsed = time.perf_counter() - t0

    ok = np.isfinite(ebv) & np.isfinite(a_star) & np.isfinite(a_tge) & np.isfinite(l) & np.isfinite(b)
    # Clip absurd SFD spikes near GC for correlation stats (keep in plots with vmax).
    sane = ok & (ebv < 10)
    corr_sfd_tge = float(np.corrcoef(a_sfd[sane], a_tge[sane])[0, 1])
    corr_sfd_star = float(np.corrcoef(a_sfd[sane], a_star[sane])[0, 1])
    corr_tge_star = float(np.corrcoef(a_tge[sane], a_star[sane])[0, 1])
    resid_sfd_tge = a_sfd - a_tge
    resid_sfd_star = a_sfd - a_star

    # Bin mean residual vs |b|
    bins = np.linspace(0, 90, 10)
    centers = 0.5 * (bins[:-1] + bins[1:])

    def bin_mean(values, mask):
        out = []
        for i in range(len(bins) - 1):
            m = mask & (abs_b >= bins[i]) & (abs_b < bins[i + 1])
            out.append(float(np.mean(values[m])) if m.any() else np.nan)
        return out

    # Support if SFD is correlated with Gaia maps but still diverges (not identical).
    diverge = abs(corr_sfd_tge - 1.0) > 0.05 and corr_sfd_tge > 0.3
    verdict = "support" if diverge else "cut"

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), constrained_layout=True)
    axes[0].scatter(a_tge[sane], a_sfd[sane], s=4, c=abs_b[sane], cmap="viridis", alpha=0.35, rasterized=True, vmax=60)
    lim = [0, 8]
    axes[0].plot(lim, lim, "k--", lw=1)
    axes[0].set_xlim(*lim)
    axes[0].set_ylim(*lim)
    axes[0].set_xlabel(r"$A_{0,\mathrm{TGE}}$")
    axes[0].set_ylabel(rf"$A_{{V,\mathrm{{SFD}}}}= {R_V}\,E(B-V)$")
    axes[0].set_title(rf"SFD vs TGE (corr={corr_sfd_tge:.2f})")
    axes[0].set_aspect("equal")

    axes[1].scatter(a_star[sane], a_sfd[sane], s=4, c=abs_b[sane], cmap="viridis", alpha=0.35, rasterized=True, vmax=60)
    axes[1].plot(lim, lim, "k--", lw=1)
    axes[1].set_xlim(*lim)
    axes[1].set_ylim(*lim)
    axes[1].set_xlabel(r"$A_{0,\star}$")
    axes[1].set_ylabel(r"$A_{V,\mathrm{SFD}}$")
    axes[1].set_title(rf"SFD vs stellar (corr={corr_sfd_star:.2f})")
    axes[1].set_aspect("equal")

    axes[2].plot(centers, bin_mean(resid_sfd_tge, sane), "C0o-", label=r"$A_{V,\mathrm{SFD}}-A_{0,\mathrm{TGE}}$")
    axes[2].plot(centers, bin_mean(resid_sfd_star, sane), "C1s-", label=r"$A_{V,\mathrm{SFD}}-A_{0,\star}$")
    axes[2].axhline(0, color="0.5", lw=0.8)
    axes[2].set_xlabel(r"$|b|$ (deg)")
    axes[2].set_ylabel("Mean residual (mag)")
    axes[2].set_title("External vs Gaia residuals")
    axes[2].legend(fontsize=7, frameon=False)
    fig.savefig(paths.img_dir / "sfd_vs_gaia_a0.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), constrained_layout=True)
    sc0 = axes[0].scatter(frame.loc[sane, "l"], frame.loc[sane, "b"], c=a_sfd[sane], s=4, cmap="magma", alpha=0.45, vmin=0, vmax=6, rasterized=True)
    axes[0].set_xlim(360, 0)
    axes[0].set_xlabel(r"$\ell$")
    axes[0].set_ylabel(r"$b$")
    axes[0].set_title(r"$A_{V,\mathrm{SFD}}$ on sky")
    fig.colorbar(sc0, ax=axes[0], fraction=0.046)
    sc1 = axes[1].scatter(frame.loc[sane, "l"], frame.loc[sane, "b"], c=resid_sfd_tge[sane], s=4, cmap="coolwarm", alpha=0.45, vmin=-2, vmax=2, rasterized=True)
    axes[1].set_xlim(360, 0)
    axes[1].set_xlabel(r"$\ell$")
    axes[1].set_ylabel(r"$b$")
    axes[1].set_title(r"$A_{V,\mathrm{SFD}}-A_{0,\mathrm{TGE}}$")
    fig.colorbar(sc1, ax=axes[1], fraction=0.046)
    fig.savefig(paths.img_dir / "sfd_sky_residuals.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    summary = {
        "avenue": "external SFD dust vs Gaia A0",
        "device": "cpu",
        "elapsed_s": round(elapsed, 3),
        "n": int(ok.sum()),
        "n_sane_ebv_lt_10": int(sane.sum()),
        "r_v": R_V,
        "corr_sfd_vs_tge": corr_sfd_tge,
        "corr_sfd_vs_star": corr_sfd_star,
        "corr_tge_vs_star": corr_tge_star,
        "median_ebv": float(np.median(ebv[sane])),
        "median_a_sfd": float(np.median(a_sfd[sane])),
        "sfd_data_dir": str(data_dir),
        "sfd_files_present": (sfd_data_dir() / "sfd" / "SFD_dust_4096_ngp.fits").is_file(),
        "note": "SFD is 2D; A_V=3.1 E(B-V) is a didactic proxy for A0. Bayestar 3D still deferred.",
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
