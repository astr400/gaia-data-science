#!/usr/bin/env python3
"""Export Upper Sco young-association CMD for Part III Chapter 3."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample


def main() -> None:
    paths = analysis_paths("08-03-young-association-cmd")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    cone_path = paths.cache_dir / "upper_sco_cone.parquet"
    members_path = paths.sample_parquet_path
    pms_path = paths.cache_dir / "pms_candidates.parquet"
    ridge_path = paths.cache_dir / "field_ms_ridge.csv"
    if not cone_path.is_file() or not members_path.is_file():
        raise FileNotFoundError(
            f"Missing Upper Sco cache under {paths.cache_dir}; "
            "run scripts/build_phase2_analyses.py first."
        )

    cone = add_absolute_g_mag(pd.read_parquet(cone_path))
    members = add_absolute_g_mag(load_sample(members_path))
    if pms_path.is_file() and ridge_path.is_file():
        above_ms = add_absolute_g_mag(pd.read_parquet(pms_path))
        ridge = pd.read_csv(ridge_path)
        centers = ridge["bp_rp"].to_numpy()
        ridge_mg = ridge["field_ms_mg"].to_numpy()
    else:
        vol = add_absolute_g_mag(
            load_sample(analysis_paths("03-volume-limited-cmd").sample_parquet_path)
        )
        ridge_lo = 0.65
        field = vol.loc[
            (vol["absolute_g_mag"] > 2)
            & (vol["bp_rp"] >= ridge_lo)
            & (vol["bp_rp"] < 3.5)
        ].copy()
        bins = np.arange(ridge_lo, 3.51, 0.15)
        field = field.assign(cbin=pd.cut(field["bp_rp"], bins))
        ridge_s = field.groupby("cbin", observed=True)["absolute_g_mag"].median()
        centers = np.array([(iv.left + iv.right) / 2 for iv in ridge_s.index])
        ridge_mg = ridge_s.to_numpy()
        ridge_at = np.interp(
            members["bp_rp"].to_numpy(), centers, ridge_mg, left=np.nan, right=np.nan
        )
        delta = ridge_at - members["absolute_g_mag"].to_numpy()
        above_ms = members.loc[np.isfinite(delta) & (delta >= 1.0)].copy()

    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    ax.scatter(
        cone["bp_rp"],
        cone["absolute_g_mag"],
        s=3,
        c="0.75",
        alpha=0.25,
        label=f"cone (N={len(cone):,})",
    )
    ax.scatter(
        members["bp_rp"],
        members["absolute_g_mag"],
        s=10,
        c="C0",
        alpha=0.55,
        label=f"members (N={len(members):,})",
    )
    ax.scatter(
        above_ms["bp_rp"],
        above_ms["absolute_g_mag"],
        s=18,
        c="C3",
        alpha=0.85,
        label=f"≥1 mag above field MS (N={len(above_ms):,})",
    )
    ax.plot(centers, ridge_mg, "k--", lw=1.4, label="field MS median (volume-limited)")
    ax.set_xlabel(r"$BP-RP$ (mag)")
    ax.set_ylabel(r"$M_G$ (mag)")
    ax.set_xlim(-0.3, 3.5)
    ax.set_ylim(-2, 12)
    ax.invert_yaxis()
    ax.set_title("Upper Scorpius: members vs field MS")
    ax.legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    out = fig_dir / "cmd_upper_sco.png"
    fig.savefig(out, dpi=160, bbox_inches="tight")
    plt.close(fig)

    meta = {
        "figures": ["cmd_upper_sco.png"],
        "n_cone": len(cone),
        "n_members": len(members),
        "n_above_ms": len(above_ms),
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Wrote {out.name} (members={len(members)}, above_ms={len(above_ms)})")


if __name__ == "__main__":
    main()
