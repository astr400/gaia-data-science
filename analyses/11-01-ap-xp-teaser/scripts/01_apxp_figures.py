#!/usr/bin/env python3
"""Export AP/XP teaser figures: Teff CMD, Kiel, [M/H], parallax vs GSP-Phot distance."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample


def main() -> None:
    paths = analysis_paths("11-01-ap-xp-teaser")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    if not paths.sample_parquet_path.is_file():
        raise FileNotFoundError(f"Missing {paths.sample_parquet_path}")

    frame = load_sample(paths.sample_parquet_path)
    n = len(frame)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
    sc = axes[0].scatter(
        frame["bp_rp"],
        frame["absolute_g_mag"],
        c=frame["teff_gspphot"],
        s=6,
        cmap="plasma",
        alpha=0.55,
        vmin=3000,
        vmax=9000,
    )
    axes[0].set_xlabel(r"$\mathrm{BP}-\mathrm{RP}$ (mag)")
    axes[0].set_ylabel(r"$M_G$ (mag)")
    axes[0].set_xlim(-0.5, 3.5)
    axes[0].set_ylim(14, -2)
    axes[0].set_title(rf"CMD coloured by $T_{{\rm eff}}$ ($N={n:,}$)")
    cb = fig.colorbar(sc, ax=axes[0], pad=0.02)
    cb.set_label(r"$T_{\mathrm{eff}}$ (K) from GSP-Phot")

    sc2 = axes[1].scatter(
        frame["teff_gspphot"],
        frame["logg_gspphot"],
        c=frame["mh_gspphot"],
        s=6,
        cmap="coolwarm",
        alpha=0.55,
        vmin=-1.0,
        vmax=0.5,
    )
    axes[1].set_xlabel(r"$T_{\mathrm{eff}}$ (K)")
    axes[1].set_ylabel(r"$\log g$ (cgs)")
    axes[1].set_xlim(9000, 3000)
    axes[1].set_ylim(5.5, 0.0)
    axes[1].set_title("Kiel diagram (GSP-Phot)")
    cb2 = fig.colorbar(sc2, ax=axes[1], pad=0.02)
    cb2.set_label(r"$[\mathrm{M/H}]$ (dex)")
    fig.tight_layout()
    out1 = fig_dir / "cmd_teff_kiel.png"
    fig.savefig(out1, dpi=160, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    sc = ax.scatter(
        frame["bp_rp"],
        frame["absolute_g_mag"],
        c=frame["mh_gspphot"],
        s=8,
        cmap="coolwarm",
        alpha=0.6,
        vmin=-1.0,
        vmax=0.5,
    )
    ax.set_xlabel(r"$\mathrm{BP}-\mathrm{RP}$ (mag)")
    ax.set_ylabel(r"$M_G$ (mag)")
    ax.set_xlim(-0.5, 3.5)
    ax.set_ylim(14, -2)
    ax.set_title(r"CMD coloured by $[\mathrm{M/H}]$ (GSP-Phot)")
    cb = fig.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label(r"$[\mathrm{M/H}]$ (dex)")
    fig.tight_layout()
    out2 = fig_dir / "cmd_mh.png"
    fig.savefig(out2, dpi=160, bbox_inches="tight")
    plt.close(fig)

    # Observe → diverge: inverse-parallax distance vs GSP-Phot distance.
    d_parallax = 1000.0 / frame["parallax"].to_numpy(dtype=float)
    d_gsp = frame["distance_gspphot"].to_numpy(dtype=float)
    poe = frame["parallax_over_error"].to_numpy(dtype=float)
    ok = np.isfinite(d_parallax) & np.isfinite(d_gsp) & (d_parallax > 0) & (d_gsp > 0)
    d_parallax, d_gsp, poe = d_parallax[ok], d_gsp[ok], poe[ok]

    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    sc = ax.scatter(
        d_parallax,
        d_gsp,
        c=poe,
        s=8,
        cmap="viridis",
        alpha=0.55,
        vmin=5,
        vmax=50,
    )
    lim_lo = 40.0
    lim_hi = 8000.0
    ax.plot([lim_lo, lim_hi], [lim_lo, lim_hi], "k--", lw=1.2, label="1:1")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(lim_lo, lim_hi)
    ax.set_ylim(lim_lo, lim_hi)
    ax.set_xlabel(r"$d_{\varpi}=1000/\varpi$ (pc)")
    ax.set_ylabel(r"$d_{\mathrm{GSP-Phot}}$ (pc)")
    ax.set_title("Parallax distance vs GSP-Phot distance")
    ax.set_aspect("equal", adjustable="box")
    ax.legend(loc="upper left", frameon=False)
    cb = fig.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label(r"$\varpi/\sigma_{\varpi}$")
    fig.tight_layout()
    out3 = fig_dir / "distance_parallax_vs_gspphot.png"
    fig.savefig(out3, dpi=160, bbox_inches="tight")
    plt.close(fig)

    figures = ["cmd_teff_kiel.png", "cmd_mh.png", "distance_parallax_vs_gspphot.png"]
    (fig_dir / "export_meta.json").write_text(
        json.dumps({"figures": figures, "n": n}, indent=2) + "\n"
    )
    print(f"Wrote {', '.join(figures)}")


if __name__ == "__main__":
    main()
