#!/usr/bin/env python3
"""Export local kinematic-clump figures for Part III Chapter 3."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample


def main() -> None:
    paths = analysis_paths("08-02-moving-groups-kinematics")
    vol = analysis_paths("03-volume-limited-cmd")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    paths.cache_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    sample = add_absolute_g_mag(load_sample(vol.sample_parquet_path))
    sample = sample.dropna(subset=["pmra", "pmdec", "parallax"]).copy()

    hyades = sample.loc[
        (sample["parallax"] > 15)
        & (sample["parallax"] < 30)
        & (sample["pmra"] > 80)
        & (sample["pmra"] < 140)
        & (sample["pmdec"] > -60)
        & (sample["pmdec"] < 0)
    ].copy()
    clump_name = "Hyades-like window"
    clump = hyades
    if len(clump) < 30:
        near = sample.loc[sample["parallax"] > 15]
        H, xedges, yedges = np.histogram2d(
            near["pmra"], near["pmdec"], bins=40, range=[[-200, 200], [-200, 200]]
        )
        iy, ix = np.unravel_index(np.argmax(H), H.shape)
        pmra0 = 0.5 * (xedges[ix] + xedges[ix + 1])
        pmdec0 = 0.5 * (yedges[iy] + yedges[iy + 1])
        clump = near.loc[
            (near["pmra"] > pmra0 - 25)
            & (near["pmra"] < pmra0 + 25)
            & (near["pmdec"] > pmdec0 - 25)
            & (near["pmdec"] < pmdec0 + 25)
        ].copy()
        clump_name = f"densest-PM window near ({pmra0:.0f},{pmdec0:.0f})"

    clump.to_parquet(paths.sample_parquet_path, index=False)
    meta = {
        "clump_name": clump_name,
        "n_parent": len(sample),
        "n_clump": len(clump),
        "pmra_median": float(clump["pmra"].median()) if len(clump) else None,
        "pmdec_median": float(clump["pmdec"].median()) if len(clump) else None,
        "parallax_median": float(clump["parallax"].median()) if len(clump) else None,
    }
    (paths.cache_dir / "clump_meta.json").write_text(json.dumps(meta, indent=2) + "\n")

    fig, ax = plt.subplots(figsize=(7, 6))
    hb = ax.hexbin(
        sample["pmra"], sample["pmdec"], gridsize=80, cmap="viridis", mincnt=2, bins="log"
    )
    fig.colorbar(hb, ax=ax, label=r"$\log_{10}\,N$ per hex")
    ax.scatter(
        clump["pmra"], clump["pmdec"], s=18, c="C1", alpha=0.8, label=f"clump (N={len(clump)})"
    )
    ax.set_xlabel(r"$\mu_{\alpha*}$ (mas\,yr$^{-1}$)")
    ax.set_ylabel(r"$\mu_\delta$ (mas\,yr$^{-1}$)")
    ax.set_title(r"Local volume: proper-motion plane ($\varpi>10\,\mathrm{mas}$)")
    ax.set_xlim(-200, 200)
    ax.set_ylim(-200, 200)
    ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    pm_out = fig_dir / "pm_plane.png"
    fig.savefig(pm_out, dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    axes[0].scatter(sample["ra"], sample["dec"], s=2, c="0.7", alpha=0.3, label="volume")
    axes[0].scatter(clump["ra"], clump["dec"], s=14, c="C1", alpha=0.8, label="clump")
    axes[0].set_xlabel(r"RA (deg)")
    axes[0].set_ylabel(r"Dec (deg)")
    axes[0].set_title("Sky (ICRS)")
    axes[0].legend(fontsize=8)
    plot_cmd(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        ax=axes[1],
        gridsize=50,
        mincnt=2,
        title="CMD",
        xlim=(-0.5, 3.5),
        ylim=(-1, 16),
    )
    axes[1].scatter(
        clump["bp_rp"], clump["absolute_g_mag"], s=14, c="C1", alpha=0.85, label="clump"
    )
    axes[1].legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    sky_out = fig_dir / "clump_sky_cmd.png"
    fig.savefig(sky_out, dpi=160)
    plt.close(fig)

    export_meta = {
        "figures": ["pm_plane.png", "clump_sky_cmd.png"],
        **meta,
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(export_meta, indent=2) + "\n")
    print(f"Wrote {pm_out.name}, {sky_out.name} ({clump_name}, N={len(clump)})")


if __name__ == "__main__":
    main()
