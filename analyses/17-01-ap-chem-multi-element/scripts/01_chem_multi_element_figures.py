#!/usr/bin/env python3
"""Export multi-element chemistry figures from cached sample parquet."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.gspspec_flags import flags_gspspec_clean
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample


def _scatter_1to1(ax, x, y, c, *, xlabel, ylabel, title, clim, cmap):
    ok = np.isfinite(x) & np.isfinite(y) & np.isfinite(c)
    sc = ax.scatter(
        x[ok],
        y[ok],
        c=c[ok],
        s=8,
        cmap=cmap,
        alpha=0.55,
        vmin=clim[0],
        vmax=clim[1],
    )
    lim_lo = float(np.nanpercentile(np.concatenate([x[ok], y[ok]]), 1))
    lim_hi = float(np.nanpercentile(np.concatenate([x[ok], y[ok]]), 99))
    pad = 0.05 * (lim_hi - lim_lo + 1e-3)
    lo, hi = lim_lo - pad, lim_hi + pad
    ax.plot([lo, hi], [lo, hi], "k--", lw=1.2, label="1:1")
    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.set_aspect("equal", adjustable="box")
    ax.legend(loc="upper left", frameon=False)
    return sc


def main() -> None:
    paths = analysis_paths("17-01-ap-chem-multi-element")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    if not paths.sample_parquet_path.is_file():
        raise FileNotFoundError(
            f"Missing {paths.sample_parquet_path}; run scripts/build_chem_multi_element.py"
        )

    raw = add_absolute_g_mag(load_sample(paths.sample_parquet_path))
    from gaia_common.gspspec_flags import flags_gspspec_mild

    flag_cut = "none"
    if "flags_gspspec" in raw.columns:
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
    figures: list[str] = []

    mg = frame["mgfe_gspspec"].to_numpy(dtype=float)
    si = frame["sife_gspspec"].to_numpy(dtype=float)
    ni = frame["nife_gspspec"].to_numpy(dtype=float)
    mh = frame["mh_gspspec"].to_numpy(dtype=float)
    teff = frame["teff_gspspec"].to_numpy(dtype=float)

    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.8), sharey=True)
    panels = (
        (mg, r"$[\mathrm{Mg/Fe}]$ (dex)", r"$\alpha$: Mg"),
        (si, r"$[\mathrm{Si/Fe}]$ (dex)", r"$\alpha$: Si"),
        (ni, r"$[\mathrm{Ni/Fe}]$ (dex)", r"iron-peak: Ni"),
    )
    for ax, (y, ylabel, title) in zip(axes, panels):
        ok = np.isfinite(mh) & np.isfinite(y) & np.isfinite(teff)
        sc = ax.scatter(
            mh[ok],
            y[ok],
            c=teff[ok],
            s=6,
            cmap="plasma",
            alpha=0.55,
            vmin=3800,
            vmax=6200,
        )
        ax.set_xlabel(r"$[\mathrm{M/H}]_{\mathrm{Spec}}$ (dex)")
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        ax.set_xlim(-1.2, 0.6)
        ax.set_ylim(-0.45, 0.55)
        ax.axhline(0.0, color="0.5", lw=0.8, ls=":")
    fig.colorbar(
        sc,
        ax=axes.ravel().tolist(),
        pad=0.01,
        fraction=0.025,
        shrink=0.92,
        label=r"$T_{\mathrm{eff,Spec}}$ (K)",
    )
    fig.suptitle(rf"Chemical planes (clean flags, $N={n:,}$)", y=1.02)
    out1 = fig_dir / "chem_planes_mg_si_ni.png"
    fig.savefig(out1, dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append(out1.name)

    fig, ax = plt.subplots(figsize=(7.2, 6.4))
    sc = _scatter_1to1(
        ax,
        mg,
        si,
        mh,
        xlabel=r"$[\mathrm{Mg/Fe}]$ (dex)",
        ylabel=r"$[\mathrm{Si/Fe}]$ (dex)",
        title=r"$[\mathrm{Si/Fe}]$ vs $[\mathrm{Mg/Fe}]$ ($\alpha$ track)",
        clim=(-0.8, 0.4),
        cmap="coolwarm",
    )
    cb = fig.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label(r"$[\mathrm{M/H}]_{\mathrm{Spec}}$ (dex)")
    out2 = fig_dir / "sife_vs_mgfe.png"
    fig.savefig(out2, dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append(out2.name)

    fig, ax = plt.subplots(figsize=(7.2, 6.4))
    sc = _scatter_1to1(
        ax,
        mg,
        ni,
        mh,
        xlabel=r"$[\mathrm{Mg/Fe}]$ (dex)",
        ylabel=r"$[\mathrm{Ni/Fe}]$ (dex)",
        title=r"$[\mathrm{Ni/Fe}]$ vs $[\mathrm{Mg/Fe}]$ (iron-peak vs $\alpha$)",
        clim=(-0.8, 0.4),
        cmap="coolwarm",
    )
    cb = fig.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label(r"$[\mathrm{M/H}]_{\mathrm{Spec}}$ (dex)")
    out3 = fig_dir / "nife_vs_mgfe.png"
    fig.savefig(out3, dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append(out3.name)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
    for ax, col, label, vmin, vmax, cmap in (
        (axes[0], si, r"$[\mathrm{Si/Fe}]$ (dex)", -0.3, 0.45, "viridis"),
        (axes[1], ni, r"$[\mathrm{Ni/Fe}]$ (dex)", -0.3, 0.35, "magma"),
    ):
        sc = ax.scatter(
            frame["bp_rp"],
            frame["absolute_g_mag"],
            c=col,
            s=6,
            cmap=cmap,
            alpha=0.55,
            vmin=vmin,
            vmax=vmax,
        )
        ax.set_xlabel(r"$\mathrm{BP}-\mathrm{RP}$ (mag)")
        ax.set_ylabel(r"$M_G$ (mag)")
        ax.set_xlim(-0.5, 3.5)
        ax.set_ylim(14, -2)
        ax.set_title(label)
        cb = fig.colorbar(sc, ax=ax, pad=0.02)
        cb.set_label(label)
    fig.suptitle(rf"CMD by enrichment tracer ($N={n:,}$)", y=1.02)
    out4 = fig_dir / "cmd_si_ni.png"
    fig.savefig(out4, dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append(out4.name)

    (fig_dir / "export_meta.json").write_text(
        json.dumps({"figures": figures, "n": n, "flag_cut": flag_cut, "n_raw": len(raw)}, indent=2)
        + "\n"
    )
    print(f"wrote {', '.join(figures)} n={n} flag_cut={flag_cut}")


if __name__ == "__main__":
    main()
