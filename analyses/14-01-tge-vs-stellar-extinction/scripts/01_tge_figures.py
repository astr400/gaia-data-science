#!/usr/bin/env python3
"""Export TGE vs stellar extinction figures from cached sample parquet."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.dust_sfd import configure_dustmaps, ebv_sfd
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

R_V = 3.1


def main() -> None:
    paths = analysis_paths("14-01-tge-vs-stellar-extinction")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    if not paths.sample_parquet_path.is_file():
        raise FileNotFoundError(
            f"Missing {paths.sample_parquet_path}; run scripts/build_tge_analysis.py"
        )

    frame = load_sample(paths.sample_parquet_path)
    n = len(frame)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.2), sharey=True)
    for ax, col, label, vmin, vmax in [
        (axes[0], "a0_tge", r"$A_{0,\mathrm{TGE}}$ (map)", 0.0, 6.0),
        (axes[1], "azero_gspphot", r"$A_{0,\star}$ (GSP-Phot)", 0.0, 6.0),
    ]:
        sc = ax.scatter(
            frame["l"],
            frame["b"],
            c=frame[col],
            s=6,
            cmap="magma",
            alpha=0.55,
            vmin=vmin,
            vmax=vmax,
        )
        ax.set_xlabel(r"Galactic $\ell$ (deg)")
        ax.set_xlim(360, 0)
        ax.set_title(label)
        cb = fig.colorbar(sc, ax=ax, pad=0.02)
        cb.set_label(r"$A_0$ (mag)")
    axes[0].set_ylabel(r"Galactic $b$ (deg)")
    fig.suptitle(rf"Map vs stellar $A_0$ on sky ($N={n:,}$)", y=1.02)
    fig.tight_layout()
    out1 = fig_dir / "sky_a0_tge_vs_star.png"
    fig.savefig(out1, dpi=160, bbox_inches="tight")
    plt.close(fig)

    a_star = frame["azero_gspphot"].to_numpy(dtype=float)
    a_map = frame["a0_tge"].to_numpy(dtype=float)
    abs_b = np.abs(frame["b"].to_numpy(dtype=float))
    ok = np.isfinite(a_star) & np.isfinite(a_map)
    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    sc = ax.scatter(
        a_map[ok],
        a_star[ok],
        c=abs_b[ok],
        s=8,
        cmap="viridis",
        alpha=0.55,
        vmin=0,
        vmax=60,
    )
    lim_hi = 8.0
    ax.plot([0, lim_hi], [0, lim_hi], "k--", lw=1.2, label="1:1")
    ax.set_xlim(0, lim_hi)
    ax.set_ylim(0, lim_hi)
    ax.set_xlabel(r"$A_{0,\mathrm{TGE}}$ (mag; total column)")
    ax.set_ylabel(r"$A_{0,\star}$ (mag; to the star)")
    ax.set_title(r"Stellar $A_0$ vs TGE map $A_0$")
    ax.set_aspect("equal", adjustable="box")
    ax.legend(loc="upper left", frameon=False)
    cb = fig.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label(r"$|b|$ (deg)")
    fig.tight_layout()
    out2 = fig_dir / "a0_star_vs_tge.png"
    fig.savefig(out2, dpi=160)
    plt.close(fig)

    resid = a_map - a_star
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    sc = ax.scatter(
        frame["b"].to_numpy(dtype=float)[ok],
        resid[ok],
        c=a_map[ok],
        s=8,
        cmap="magma",
        alpha=0.55,
        vmin=0,
        vmax=6,
    )
    ax.axhline(0.0, color="k", ls="--", lw=1.0)
    ax.set_xlabel(r"Galactic $b$ (deg)")
    ax.set_ylabel(r"$A_{0,\mathrm{TGE}}-A_{0,\star}$ (mag)")
    ax.set_title(r"TGE − stellar $A_0$ vs latitude")
    ax.set_xlim(-90, 90)
    cb = fig.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label(r"$A_{0,\mathrm{TGE}}$ (mag)")
    fig.tight_layout()
    out3 = fig_dir / "a0_residual_vs_b.png"
    fig.savefig(out3, dpi=160)
    plt.close(fig)

    # External SFD A_V = 3.1 E(B-V) vs Gaia TGE / stellar A0.
    configure_dustmaps()
    l = pd.to_numeric(frame["l"], errors="coerce").to_numpy(dtype=float)
    b = pd.to_numeric(frame["b"], errors="coerce").to_numpy(dtype=float)
    ebv = ebv_sfd(l, b)
    a_sfd = R_V * ebv
    sane = (
        np.isfinite(ebv)
        & np.isfinite(a_star)
        & np.isfinite(a_map)
        & np.isfinite(l)
        & np.isfinite(b)
        & (ebv < 10)
    )
    corr_sfd_tge = float(np.corrcoef(a_sfd[sane], a_map[sane])[0, 1])
    corr_sfd_star = float(np.corrcoef(a_sfd[sane], a_star[sane])[0, 1])
    resid_sfd_tge = a_sfd - a_map
    resid_sfd_star = a_sfd - a_star
    bins = np.linspace(0, 90, 10)
    centers = 0.5 * (bins[:-1] + bins[1:])

    def _bin_mean(values: np.ndarray, mask: np.ndarray) -> list[float]:
        out: list[float] = []
        for i in range(len(bins) - 1):
            m = mask & (abs_b >= bins[i]) & (abs_b < bins[i + 1])
            out.append(float(np.mean(values[m])) if m.any() else float("nan"))
        return out

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), constrained_layout=True)
    axes[0].scatter(
        a_map[sane],
        a_sfd[sane],
        s=4,
        c=abs_b[sane],
        cmap="viridis",
        alpha=0.35,
        rasterized=True,
        vmax=60,
    )
    lim = [0, 8]
    axes[0].plot(lim, lim, "k--", lw=1)
    axes[0].set_xlim(*lim)
    axes[0].set_ylim(*lim)
    axes[0].set_xlabel(r"$A_{0,\mathrm{TGE}}$")
    axes[0].set_ylabel(rf"$A_{{V,\mathrm{{SFD}}}}={R_V}\,E(B-V)$")
    axes[0].set_title(rf"SFD vs TGE (corr$={corr_sfd_tge:.2f}$)")
    axes[0].set_aspect("equal")

    axes[1].scatter(
        a_star[sane],
        a_sfd[sane],
        s=4,
        c=abs_b[sane],
        cmap="viridis",
        alpha=0.35,
        rasterized=True,
        vmax=60,
    )
    axes[1].plot(lim, lim, "k--", lw=1)
    axes[1].set_xlim(*lim)
    axes[1].set_ylim(*lim)
    axes[1].set_xlabel(r"$A_{0,\star}$")
    axes[1].set_ylabel(r"$A_{V,\mathrm{SFD}}$")
    axes[1].set_title(rf"SFD vs stellar (corr$={corr_sfd_star:.2f}$)")
    axes[1].set_aspect("equal")

    axes[2].plot(centers, _bin_mean(resid_sfd_tge, sane), "C0o-", label=r"$A_{V,\mathrm{SFD}}-A_{0,\mathrm{TGE}}$")
    axes[2].plot(centers, _bin_mean(resid_sfd_star, sane), "C1s-", label=r"$A_{V,\mathrm{SFD}}-A_{0,\star}$")
    axes[2].axhline(0, color="0.5", lw=0.8)
    axes[2].set_xlabel(r"$|b|$ (deg)")
    axes[2].set_ylabel("Mean residual (mag)")
    axes[2].set_title("External vs Gaia residuals")
    axes[2].legend(fontsize=7, frameon=False)
    out4 = fig_dir / "sfd_vs_gaia_a0.png"
    fig.savefig(out4, dpi=160, bbox_inches="tight")
    plt.close(fig)

    figures = [out1.name, out2.name, out3.name, out4.name]
    (fig_dir / "export_meta.json").write_text(
        json.dumps(
            {
                "figures": figures,
                "n": n,
                "n_sane_ebv_lt_10": int(sane.sum()),
                "r_v": R_V,
                "corr_sfd_vs_tge": round(corr_sfd_tge, 4),
                "corr_sfd_vs_star": round(corr_sfd_star, 4),
            },
            indent=2,
        )
        + "\n"
    )
    print(f"Wrote {', '.join(figures)}")


if __name__ == "__main__":
    main()
