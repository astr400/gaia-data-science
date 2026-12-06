#!/usr/bin/env python3
"""Export ap_chem abundance teaser figures from cached sample parquet."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from gaia_common.gspspec_flags import flags_gspspec_clean
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample


def main() -> None:
    paths = analysis_paths("13-01-ap-chem-abundances")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    if not paths.sample_parquet_path.is_file():
        raise FileNotFoundError(
            f"Missing {paths.sample_parquet_path}; run scripts/build_apchem_analysis.py"
        )

    raw = load_sample(paths.sample_parquet_path)
    flag_cut = "none"
    if "flags_gspspec" in raw.columns:
        from gaia_common.gspspec_flags import flags_gspspec_mild

        clean = flags_gspspec_clean(raw["flags_gspspec"])
        if int(clean.sum()) >= 50:
            frame = raw.loc[clean].copy()
            flag_cut = "leading13_zero"
        else:
            mild = flags_gspspec_mild(raw["flags_gspspec"], max_digit=1)
            if int(mild.sum()) >= 50:
                frame = raw.loc[mild].copy()
                flag_cut = "leading13_maxdigit<=1"
            else:
                frame = raw
                flag_cut = "unflagged_chem_selection"
    else:
        frame = raw
    n = len(frame)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), constrained_layout=True)
    sc = axes[0].scatter(
        frame["bp_rp"],
        frame["absolute_g_mag"],
        c=frame["mgfe_gspspec"],
        s=6,
        cmap="viridis",
        alpha=0.55,
        vmin=-0.3,
        vmax=0.5,
    )
    axes[0].set_xlabel(r"$\mathrm{BP}-\mathrm{RP}$ (mag)")
    axes[0].set_ylabel(r"$M_G$ (mag)")
    axes[0].set_xlim(-0.5, 3.5)
    axes[0].set_ylim(14, -2)
    axes[0].set_title(rf"CMD by $[\mathrm{{Mg/Fe}}]$ ($N={n:,}$)")
    cb = fig.colorbar(sc, ax=axes[0], pad=0.02)
    cb.set_label(r"$[\mathrm{Mg/Fe}]$ (dex)")

    sc2 = axes[1].scatter(
        frame["mh_gspspec"],
        frame["mgfe_gspspec"],
        c=frame["teff_gspspec"],
        s=6,
        cmap="plasma",
        alpha=0.55,
        vmin=3500,
        vmax=6500,
    )
    axes[1].set_xlabel(r"$[\mathrm{M/H}]_{\mathrm{Spec}}$ (dex)")
    axes[1].set_ylabel(r"$[\mathrm{Mg/Fe}]$ (dex)")
    axes[1].set_xlim(-1.2, 0.6)
    axes[1].set_ylim(-0.4, 0.6)
    axes[1].set_title(r"$[\mathrm{Mg/Fe}]$ vs $[\mathrm{M/H}]$")
    cb2 = fig.colorbar(sc2, ax=axes[1], pad=0.02)
    cb2.set_label(r"$T_{\mathrm{eff,Spec}}$ (K)")
    out1 = fig_dir / "cmd_mgfe_mh.png"
    fig.savefig(out1, dpi=160, bbox_inches="tight")
    plt.close(fig)

    mg = frame["mgfe_gspspec"].to_numpy(dtype=float)
    al = frame["alphafe_gspspec"].to_numpy(dtype=float)
    mh = frame["mh_gspspec"].to_numpy(dtype=float)
    ok = np.isfinite(mg) & np.isfinite(al)
    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    sc = ax.scatter(
        al[ok],
        mg[ok],
        c=mh[ok],
        s=8,
        cmap="coolwarm",
        alpha=0.55,
        vmin=-0.8,
        vmax=0.4,
    )
    lim_lo, lim_hi = -0.35, 0.55
    ax.plot([lim_lo, lim_hi], [lim_lo, lim_hi], "k--", lw=1.2, label="1:1")
    ax.set_xlim(lim_lo, lim_hi)
    ax.set_ylim(lim_lo, lim_hi)
    ax.set_xlabel(r"$[\alpha/\mathrm{Fe}]$ (dex)")
    ax.set_ylabel(r"$[\mathrm{Mg/Fe}]$ (dex)")
    ax.set_title(r"$[\mathrm{Mg/Fe}]$ vs $[\alpha/\mathrm{Fe}]$")
    ax.set_aspect("equal", adjustable="box")
    ax.legend(loc="upper left", frameon=False)
    cb = fig.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label(r"$[\mathrm{M/H}]_{\mathrm{Spec}}$ (dex)")
    out2 = fig_dir / "mgfe_vs_alphafe.png"
    fig.savefig(out2, dpi=160, bbox_inches="tight")
    plt.close(fig)

    ca = frame["cafe_gspspec"].to_numpy(dtype=float)
    ok_c = np.isfinite(mg) & np.isfinite(ca)
    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    sc = ax.scatter(
        mg[ok_c],
        ca[ok_c],
        c=frame["teff_gspspec"].to_numpy(dtype=float)[ok_c],
        s=8,
        cmap="plasma",
        alpha=0.55,
        vmin=3500,
        vmax=6500,
    )
    lim_lo, lim_hi = -0.5, 0.7
    ax.plot([lim_lo, lim_hi], [lim_lo, lim_hi], "k--", lw=1.2, label="1:1")
    ax.set_xlim(lim_lo, lim_hi)
    ax.set_ylim(lim_lo, lim_hi)
    ax.set_xlabel(r"$[\mathrm{Mg/Fe}]$ (dex)")
    ax.set_ylabel(r"$[\mathrm{Ca/Fe}]$ (dex)")
    ax.set_title(r"$[\mathrm{Ca/Fe}]$ vs $[\mathrm{Mg/Fe}]$")
    ax.set_aspect("equal", adjustable="box")
    ax.legend(loc="upper left", frameon=False)
    cb = fig.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label(r"$T_{\mathrm{eff,Spec}}$ (K)")
    out3 = fig_dir / "cafe_vs_mgfe.png"
    fig.savefig(out3, dpi=160, bbox_inches="tight")
    plt.close(fig)

    figures = [out1.name, out2.name, out3.name]
    (fig_dir / "export_meta.json").write_text(
        json.dumps({"figures": figures, "n": n, "flag_cut": flag_cut, "n_raw": len(raw)}, indent=2)
        + "\n"
    )
    print(f"Wrote {', '.join(figures)} (n={n}, flag_cut={flag_cut})")


if __name__ == "__main__":
    main()
