#!/usr/bin/env python3
"""Build Phase-10 multi-element chemistry: α (Mg, Si) vs iron-peak (Ni)."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.notebook_io import code_cell, md_cell, write_notebook
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.query_cache import fetch_selection, write_simple_manifest


ANALYSIS_ID = "17-01-ap-chem-multi-element"

# Require Mg + Si + Ni so α vs iron-peak compare is defined on the same stars.
SKY_FRACTION = 0.01

SELECT = """
s.source_id, s.ra, s.dec, s.l, s.b,
  s.parallax, s.parallax_over_error,
  s.phot_g_mean_mag, s.bp_rp,
  r.teff_gspspec, r.logg_gspspec, r.mh_gspspec, r.alphafe_gspspec,
  r.flags_gspspec,
  c.mgfe_gspspec, c.sife_gspspec, c.cafe_gspspec, c.tife_gspspec,
  c.nife_gspspec,
  c.mgfe_gspspec_nlines, c.sife_gspspec_nlines, c.nife_gspspec_nlines
""".strip()

FROM_WHERE = """
FROM gaiadr4.ap_chem AS c
JOIN gaiadr4.ap_rvs AS r USING (source_id)
JOIN gaiadr4.gaia_source AS s USING (source_id)
WHERE s.parallax_over_error >= 10
  AND s.parallax > 0
  AND s.bp_rp IS NOT NULL
  AND s.phot_g_mean_mag IS NOT NULL
  AND c.mgfe_gspspec IS NOT NULL
  AND c.sife_gspspec IS NOT NULL
  AND c.nife_gspspec IS NOT NULL
  AND r.mh_gspspec IS NOT NULL
""".strip()


def _scatter_1to1(ax, x, y, c, *, xlabel: str, ylabel: str, title: str, clim, cmap: str) -> None:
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


def export_figures(frame, fig_dir) -> list[str]:
    fig_dir.mkdir(parents=True, exist_ok=True)
    n = len(frame)
    figures: list[str] = []

    mg = frame["mgfe_gspspec"].to_numpy(dtype=float)
    si = frame["sife_gspspec"].to_numpy(dtype=float)
    ni = frame["nife_gspspec"].to_numpy(dtype=float)
    mh = frame["mh_gspspec"].to_numpy(dtype=float)
    teff = frame["teff_gspspec"].to_numpy(dtype=float)

    # Chemical planes: α (Mg, Si) and iron-peak (Ni) vs metallicity.
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.8), sharey=True)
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
    fig.colorbar(sc, ax=axes.ravel().tolist(), pad=0.02, label=r"$T_{\mathrm{eff,Spec}}$ (K)")
    fig.suptitle(rf"Chemical planes ($N={n:,}$)", y=1.02)
    fig.tight_layout()
    out1 = fig_dir / "chem_planes_mg_si_ni.png"
    fig.savefig(out1, dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append(out1.name)

    # α track: Si vs Mg should roughly follow 1:1.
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
    fig.tight_layout()
    out2 = fig_dir / "sife_vs_mgfe.png"
    fig.savefig(out2, dpi=160)
    plt.close(fig)
    figures.append(out2.name)

    # Iron-peak vs α: Ni vs Mg — the enrichment diverge beat.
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
    fig.tight_layout()
    out3 = fig_dir / "nife_vs_mgfe.png"
    fig.savefig(out3, dpi=160)
    plt.close(fig)
    figures.append(out3.name)

    # CMD coloured by [Si/Fe] vs [Ni/Fe] — loci under different enrichment tracers.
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
    fig.tight_layout()
    out4 = fig_dir / "cmd_si_ni.png"
    fig.savefig(out4, dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append(out4.name)

    (fig_dir / "export_meta.json").write_text(
        json.dumps({"figures": figures, "n": n}, indent=2) + "\n"
    )
    return figures


def main() -> None:
    print(f"=== {ANALYSIS_ID} ===", flush=True)
    paths = analysis_paths(ANALYSIS_ID, ensure_cache=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    paths.notebooks_dir.mkdir(parents=True, exist_ok=True)
    paths.scripts_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    fetched = fetch_selection(
        SELECT,
        FROM_WHERE,
        name="ap_chem_multi_element",
        cache_dir=paths.cache_dir,
        sky_fraction=SKY_FRACTION,
        try_count=False,
        max_pixels_per_query=50,
    )
    frame = add_absolute_g_mag(fetched.frame)
    frame.to_parquet(paths.sample_parquet_path, index=False)
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.sample_parquet_path,
        frame=frame,
        queries=[fetched.meta("ap_chem_multi_element")],
        notes=(
            "ap_chem ⋈ ap_rvs ⋈ gaia_source; Mg+Si+Ni required; "
            f"shared {fetched.sample_fraction:.2%} level-{fetched.healpix_level} "
            f"sky cluster (K={fetched.n_pixels}); "
            "α (Si vs Mg) track vs iron-peak (Ni vs Mg) diverge."
        ),
        table="gaiadr4.ap_chem⋈ap_rvs⋈gaia_source",
    )

    figures = export_figures(frame, paths.img_dir)
    print(f"  wrote {', '.join(figures)} n={len(frame)}", flush=True)

    write_notebook(
        paths.notebook_path,
        [
            md_cell(
                """# Multi-element chemistry (ap_chem)

α-process tracers ($[\\mathrm{Mg/Fe}]$, $[\\mathrm{Si/Fe}]$) versus the
iron-peak tracer $[\\mathrm{Ni/Fe}]$ on the same RVS stars. Chemical
evolution fundamentals: core-collapse enrichment lifts α elements relative
to Fe at low metallicity; Ni tracks Fe more closely. Scatter off the Si–Mg
1:1 line is pipeline / line-selection noise; systematic Ni–Mg offset is the
**diverge** between enrichment channels.

| Symbol | Code name | Role |
| --- | --- | --- |
| $[\\mathrm{Mg/Fe}]$ | `mgfe_gspspec` | α tracer |
| $[\\mathrm{Si/Fe}]$ | `sife_gspspec` | α tracer |
| $[\\mathrm{Ni/Fe}]$ | `nife_gspspec` | iron-peak tracer |
| $[\\mathrm{M/H}]$ | `mh_gspspec` | Spec metallicity |
"""
            ),
            code_cell(
                f"""from IPython.display import Markdown, display

from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

%matplotlib inline

paths = analysis_paths("{ANALYSIS_ID}", namespace=globals())
configure_plots()
frame = load_sample(paths.sample_parquet_path)
display(Markdown(
    f"Multi-element join **{{len(frame):,}}** stars with Mg, Si, and Ni."
))
"""
            ),
            md_cell(
                "# Notes\n\n"
                "- Requiring three elemental ratios is a bright / cool RVS selection.\n"
                "- Si vs Mg tests the α track; Ni vs Mg is the iron-peak diverge.\n"
                "- Not a full twenty-element census; raw RVS spectra remain out of scope."
            ),
            md_cell("# Credits\n\nESA Gaia + DPAC."),
        ],
    )

    plan = paths.analysis_root / "plan.md"
    plan.write_text(
        f"""# {ANALYSIS_ID}

**Status:** complete — Phase-10 multi-element chemistry (α vs iron-peak).

## Goal

Show chemical-evolution fundamentals on Gaia GSP-Spec abundances: Mg and Si
as α tracers versus Ni as an iron-peak tracer. Same-star compare makes the
enrichment channels **diverge**.

## Data

- `gaiadr4.ap_chem` ⋈ `gaiadr4.ap_rvs` ⋈ `gaiadr4.gaia_source`
- Require published Mg, Si, and Ni; quality family $(\\mathrm{{parallax\\_over\\_error}})\\ge 10$

## Deliverables

1. Chemical planes $[X/\\mathrm{{Fe}}]$ vs $[\\mathrm{{M/H}}]$ for Mg, Si, Ni.
2. Si vs Mg (α track) and Ni vs Mg (iron-peak diverge).
3. CMD coloured by Si and Ni.
4. Handbook chapter `ch51_chemelem`.

## Out of scope

Full twenty-element census; DataLink RVS spectra; claiming true birth abundances.
"""
    )


if __name__ == "__main__":
    main()
