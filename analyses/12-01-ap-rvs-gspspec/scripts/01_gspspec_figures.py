#!/usr/bin/env python3
"""Export GSP-Spec teaser figures from cached sample parquet."""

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
    paths = analysis_paths("12-01-ap-rvs-gspspec")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    if not paths.sample_parquet_path.is_file():
        raise FileNotFoundError(
            f"Missing {paths.sample_parquet_path}; run scripts/build_gspspec_analysis.py"
        )

    raw = load_sample(paths.sample_parquet_path)
    n_raw = len(raw)
    if "flags_gspspec" in raw.columns:
        clean = flags_gspspec_clean(raw["flags_gspspec"])
        frame = raw.loc[clean].copy()
    else:
        clean = None
        frame = raw
    n = len(frame)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), constrained_layout=True)
    sc = axes[0].scatter(
        frame["bp_rp"],
        frame["absolute_g_mag"],
        c=frame["mh_gspspec"],
        s=6,
        cmap="coolwarm",
        alpha=0.55,
        vmin=-1.0,
        vmax=0.5,
    )
    axes[0].set_xlabel(r"$\mathrm{BP}-\mathrm{RP}$ (mag)")
    axes[0].set_ylabel(r"$M_G$ (mag)")
    axes[0].set_xlim(-0.5, 3.5)
    axes[0].set_ylim(14, -2)
    axes[0].set_title(rf"CMD by $[\mathrm{{M/H}}]_{{\rm Spec}}$ ($N={n:,}$)")
    cb = fig.colorbar(sc, ax=axes[0], pad=0.02)
    cb.set_label(r"$[\mathrm{M/H}]$ (dex) GSP-Spec")

    sc2 = axes[1].scatter(
        frame["teff_gspspec"],
        frame["logg_gspspec"],
        c=frame["alphafe_gspspec"],
        s=6,
        cmap="viridis",
        alpha=0.55,
        vmin=-0.2,
        vmax=0.4,
    )
    axes[1].set_xlabel(r"$T_{\mathrm{eff}}$ (K) GSP-Spec")
    axes[1].set_ylabel(r"$\log g$ (cgs)")
    axes[1].set_xlim(7500, 3500)
    axes[1].set_ylim(5.5, 0.0)
    axes[1].set_title(r"Kiel diagram coloured by $[\alpha/\mathrm{Fe}]$")
    cb2 = fig.colorbar(sc2, ax=axes[1], pad=0.02)
    cb2.set_label(r"$[\alpha/\mathrm{Fe}]$ (dex)")
    out1 = fig_dir / "cmd_mh_kiel_alpha.png"
    fig.savefig(out1, dpi=160, bbox_inches="tight")
    plt.close(fig)

    mh_p = frame["mh_gspphot"].to_numpy(dtype=float)
    mh_s = frame["mh_gspspec"].to_numpy(dtype=float)
    teff_s = frame["teff_gspspec"].to_numpy(dtype=float)
    ok = np.isfinite(mh_p) & np.isfinite(mh_s)
    fig, ax = plt.subplots(figsize=(7.5, 6.5), constrained_layout=True)
    sc = ax.scatter(
        mh_p[ok],
        mh_s[ok],
        c=teff_s[ok],
        s=8,
        cmap="plasma",
        alpha=0.35,
        vmin=3500,
        vmax=7000,
        rasterized=True,
    )
    # Binned median Spec [M/H] vs Phot to expose the conditional trend.
    if ok.sum() > 50:
        hb = ax.hexbin(
            mh_p[ok],
            mh_s[ok],
            C=mh_s[ok],
            reduce_C_function=np.median,
            gridsize=25,
            mincnt=5,
            cmap="Greys",
            alpha=0.35,
            linewidths=0,
        )
    lim_lo, lim_hi = -1.5, 0.8
    ax.plot([lim_lo, lim_hi], [lim_lo, lim_hi], "k--", lw=1.2, label="1:1")
    ax.set_xlim(lim_lo, lim_hi)
    ax.set_ylim(lim_lo, lim_hi)
    ax.set_xlabel(r"$[\mathrm{M/H}]_{\mathrm{Phot}}$ (dex)")
    ax.set_ylabel(r"$[\mathrm{M/H}]_{\mathrm{Spec}}$ (dex)")
    ax.set_title("GSP-Phot vs GSP-Spec metallicity (clean flags)")
    ax.set_aspect("equal", adjustable="box")
    ax.legend(loc="upper left", frameon=False)
    cb = fig.colorbar(sc, ax=ax, pad=0.02, fraction=0.046)
    cb.set_label(r"$T_{\mathrm{eff,Spec}}$ (K)")
    out2 = fig_dir / "mh_phot_vs_spec.png"
    fig.savefig(out2, dpi=160, bbox_inches="tight")
    plt.close(fig)

    teff_p = frame["teff_gspphot"].to_numpy(dtype=float)
    ok_t = np.isfinite(teff_p) & np.isfinite(teff_s)
    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    sc = ax.scatter(
        teff_p[ok_t],
        teff_s[ok_t],
        c=frame["mh_gspspec"].to_numpy(dtype=float)[ok_t],
        s=8,
        cmap="coolwarm",
        alpha=0.55,
        vmin=-1.0,
        vmax=0.5,
    )
    t_lo, t_hi = 3500.0, 7500.0
    ax.plot([t_lo, t_hi], [t_lo, t_hi], "k--", lw=1.2, label="1:1")
    ax.set_xlim(t_lo, t_hi)
    ax.set_ylim(t_lo, t_hi)
    ax.set_xlabel(r"$T_{\mathrm{eff,Phot}}$ (K)")
    ax.set_ylabel(r"$T_{\mathrm{eff,Spec}}$ (K)")
    ax.set_title(r"$T_{\mathrm{eff}}$: GSP-Phot vs GSP-Spec")
    ax.set_aspect("equal", adjustable="box")
    ax.legend(loc="upper left", frameon=False)
    cb = fig.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label(r"$[\mathrm{M/H}]_{\mathrm{Spec}}$ (dex)")
    out3 = fig_dir / "teff_phot_vs_spec.png"
    fig.savefig(out3, dpi=160, bbox_inches="tight")
    plt.close(fig)

    # Break-it: clean vs rejected Spec stars on the CMD.
    if clean is not None and (~clean).any():
        rejected = raw.loc[~clean]
        fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), constrained_layout=True, sharex=True, sharey=True)
        for ax, sub, title in (
            (axes[0], frame, rf"Clean flags ($N={len(frame):,}$)"),
            (axes[1], rejected, rf"Rejected ($N={len(rejected):,}$)"),
        ):
            ax.scatter(
                sub["bp_rp"],
                sub["absolute_g_mag"],
                s=4,
                c="C0",
                alpha=0.35,
                rasterized=True,
            )
            ax.set_xlabel(r"$\mathrm{BP}-\mathrm{RP}$ (mag)")
            ax.set_ylabel(r"$M_G$ (mag)")
            ax.set_xlim(-0.5, 3.5)
            ax.set_ylim(14, -2)
            ax.set_title(title)
        out4 = fig_dir / "cmd_clean_vs_reject.png"
        fig.savefig(out4, dpi=160, bbox_inches="tight")
        plt.close(fig)
    else:
        out4 = None
        rejected = None

    delta_mh = mh_p[ok] - mh_s[ok]
    figures = [out1.name, out2.name, out3.name]
    if out4 is not None:
        figures.append(out4.name)
    meta = {
        "figures": figures,
        "n": n,
        "n_raw": n_raw,
        "n_clean_flags": n,
        "mh_phot_minus_spec_median": round(float(np.median(delta_mh)), 3) if ok.any() else None,
        "mh_abs_diff_median": round(float(np.median(np.abs(delta_mh))), 3) if ok.any() else None,
    }
    if clean is not None:
        meta["frac_clean_flags"] = round(float(clean.mean()), 3)
        meta["n_rejected"] = int((~clean).sum())
        g_col = "phot_g_mean_mag"
        for key, sub in (("clean", frame), ("rejected", rejected if rejected is not None else frame.iloc[0:0])):
            if len(sub) == 0:
                continue
            meta[f"median_g_{key}"] = round(float(sub[g_col].median()), 2) if g_col in sub.columns else None
            meta[f"median_bp_rp_{key}"] = round(float(sub["bp_rp"].median()), 2) if "bp_rp" in sub.columns else None
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Wrote {', '.join(figures)} (clean N={n:,} / raw {n_raw:,})")


if __name__ == "__main__":
    main()
