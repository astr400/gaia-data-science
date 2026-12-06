#!/usr/bin/env python3
"""Export Pleiades CMD + isochrone overlays and field contrast figures."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.isochrones import plot_isochrone_overlay
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample


def _save(fig: plt.Figure, *dests: Path) -> None:
    for dest in dests:
        dest.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(dest, dpi=160, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    paths = analysis_paths("07-open-cluster-cmd")
    vol = analysis_paths("03-volume-limited-cmd")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    cone = add_absolute_g_mag(pd.read_parquet(paths.cache_dir / "pleiades_cone.parquet"))
    members = add_absolute_g_mag(load_sample(paths.sample_parquet_path))
    field = add_absolute_g_mag(load_sample(vol.sample_parquet_path))

    # --- Pleiades + overlays ---
    fig, ax = plt.subplots(figsize=(7.5, 7.0))
    ax.scatter(
        cone["bp_rp"],
        cone["absolute_g_mag"],
        s=3,
        c="0.75",
        alpha=0.25,
        label=rf"cone ($N={len(cone):,}$)",
        rasterized=True,
    )
    ax.scatter(
        members["bp_rp"],
        members["absolute_g_mag"],
        s=12,
        c="C0",
        alpha=0.75,
        label=rf"members ($N={len(members):,}$)",
        rasterized=True,
        zorder=3,
    )
    plot_isochrone_overlay(ax, ages_myr=(50, 100, 150))
    ax.set_xlabel(r"$\mathrm{BP}-\mathrm{RP}$ (mag)")
    ax.set_ylabel(r"$M_G$ (mag)")
    ax.set_xlim(-0.3, 3.5)
    ax.set_ylim(14, -2)
    ax.legend(loc="lower left", fontsize=8)
    ax.set_title("Pleiades: membership + didactic isochrone overlays")
    ax.text(
        0.98,
        0.02,
        r"overlays $\neq$ fitted age; $A_V=0$",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=8,
        color="0.35",
    )
    fig.tight_layout()
    _save(
        fig,
        fig_dir / "cmd_pleiades_isochrones.png",
        paths.img_dir / "cmd_pleiades_isochrones.png",
        paths.img_dir / "cmd_pleiades.png",
    )

    # --- Volume-limited field contrast ---
    fig, ax = plt.subplots(figsize=(7.5, 7.0))
    ax.scatter(
        field["bp_rp"],
        field["absolute_g_mag"],
        s=4,
        c="0.45",
        alpha=0.35,
        label=rf"volume-limited field ($N={len(field):,}$)",
        rasterized=True,
    )
    plot_isochrone_overlay(ax, ages_myr=(50, 100, 150))
    ax.set_xlabel(r"$\mathrm{BP}-\mathrm{RP}$ (mag)")
    ax.set_ylabel(r"$M_G$ (mag)")
    ax.set_xlim(-0.3, 3.5)
    ax.set_ylim(14, -2)
    ax.legend(loc="lower left", fontsize=8)
    ax.set_title("Field contrast: same overlays on a mixed-age local CMD")
    ax.text(
        0.98,
        0.02,
        r"no single age describes the field",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=8,
        color="0.35",
    )
    fig.tight_layout()
    _save(
        fig,
        fig_dir / "cmd_field_isochrone_contrast.png",
        paths.img_dir / "cmd_field_isochrone_contrast.png",
    )

    meta = {
        "n_cone": int(len(cone)),
        "n_members": int(len(members)),
        "n_field": int(len(field)),
        "isochrone_ages_myr": [50, 100, 150],
        "figures": [
            "cmd_pleiades_isochrones.png",
            "cmd_field_isochrone_contrast.png",
        ],
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(
        f"Pleiades members={len(members)} cone={len(cone)} field={len(field)} → {fig_dir}"
    )


if __name__ == "__main__":
    main()
