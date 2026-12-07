#!/usr/bin/env python3
"""Export Upper Sco young-association CMD for Part III Chapter 3."""

from __future__ import annotations

import json

import hdbscan
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

FEATURE_COLS = ("l", "b", "parallax", "pmra", "pmdec")
MIN_SIZES = (20, 40, 80, 120, 200)


def _upper_sco_window(frame: pd.DataFrame) -> pd.Series:
    return (
        (frame["parallax"] > 5.5)
        & (frame["parallax"] < 9.0)
        & (frame["pmra"] > -30)
        & (frame["pmra"] < 5)
        & (frame["pmdec"] > -40)
        & (frame["pmdec"] < -10)
    )


def _largest_cluster(labels: np.ndarray) -> np.ndarray:
    ids = [c for c in set(labels) if c >= 0]
    if not ids:
        return np.zeros(len(labels), dtype=bool)
    best = max(ids, key=lambda c: int((labels == c).sum()))
    return labels == best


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

    # Window vs 5D HDBSCAN: membership N vs min_cluster_size.
    dens = cone.dropna(subset=list(FEATURE_COLS)).copy()
    in_window = _upper_sco_window(dens).to_numpy()
    scaled = StandardScaler().fit_transform(dens[list(FEATURE_COLS)].to_numpy(dtype=float))
    sweep: list[dict] = []
    mid_member = np.zeros(len(dens), dtype=bool)
    for mcs in MIN_SIZES:
        labels = hdbscan.HDBSCAN(
            min_cluster_size=mcs,
            min_samples=max(5, mcs // 4),
            metric="euclidean",
        ).fit_predict(scaled)
        member = _largest_cluster(labels)
        if mcs == 40:
            mid_member = member
        sweep.append(
            {
                "min_cluster_size": mcs,
                "n_member": int(member.sum()),
                "n_overlap_window": int(np.sum(member & in_window)),
            }
        )
    n_members_sweep = [row["n_member"] for row in sweep]
    n_spread = int(max(n_members_sweep) - min(n_members_sweep))
    n_window = int(in_window.sum())

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.5), constrained_layout=True)
    axes[0].scatter(dens["pmra"], dens["pmdec"], s=3, c="0.75", alpha=0.25, rasterized=True)
    axes[0].scatter(
        dens.loc[in_window, "pmra"],
        dens.loc[in_window, "pmdec"],
        s=8,
        c="C0",
        alpha=0.65,
        label=rf"window ($N={n_window:,}$)",
    )
    axes[0].set_xlabel(r"$\mu_{\alpha*}$")
    axes[0].set_ylabel(r"$\mu_\delta$")
    axes[0].set_title("Didactic $\\varpi$–PM window")
    axes[0].legend(fontsize=7, frameon=False)

    axes[1].scatter(dens["pmra"], dens["pmdec"], s=3, c="0.75", alpha=0.25, rasterized=True)
    axes[1].scatter(
        dens.loc[mid_member, "pmra"],
        dens.loc[mid_member, "pmdec"],
        s=8,
        c="C1",
        alpha=0.65,
        label=rf"HDBSCAN mcs$=40$ ($N={int(mid_member.sum()):,}$)",
    )
    axes[1].set_xlabel(r"$\mu_{\alpha*}$")
    axes[1].set_ylabel(r"$\mu_\delta$")
    axes[1].set_title("5D density membership")
    axes[1].legend(fontsize=7, frameon=False)

    axes[2].plot(
        [s["min_cluster_size"] for s in sweep],
        [s["n_member"] for s in sweep],
        "o-",
        label="HDBSCAN $N$",
    )
    axes[2].axhline(n_window, color="C0", ls="--", label="window $N$")
    axes[2].set_xlabel("min_cluster_size")
    axes[2].set_ylabel("Membership $N$")
    axes[2].set_title(rf"$N$ spread $= {n_spread}$")
    axes[2].legend(fontsize=7, frameon=False)
    dens_out = fig_dir / "pm_window_vs_hdbscan.png"
    fig.savefig(dens_out, dpi=160, bbox_inches="tight")
    plt.close(fig)

    meta = {
        "figures": ["cmd_upper_sco.png", "pm_window_vs_hdbscan.png"],
        "n_cone": len(cone),
        "n_members": len(members),
        "n_above_ms": len(above_ms),
        "n_window": n_window,
        "n_hdbscan_mcs40": int(mid_member.sum()),
        "n_member_spread": n_spread,
        "hdbscan_sweep": sweep,
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(
        f"Wrote {out.name}, {dens_out.name} "
        f"(members={len(members)}, above_ms={len(above_ms)}, N_spread={n_spread})"
    )


if __name__ == "__main__":
    main()
