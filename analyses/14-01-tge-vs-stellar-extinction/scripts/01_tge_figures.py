#!/usr/bin/env python3
"""Export TGE vs stellar extinction figures from cached sample parquet."""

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

    figures = [out1.name, out2.name, out3.name]
    (fig_dir / "export_meta.json").write_text(
        json.dumps({"figures": figures, "n": n}, indent=2) + "\n"
    )
    print(f"Wrote {', '.join(figures)}")


if __name__ == "__main__":
    main()
