#!/usr/bin/env python3
"""Build Phase-6 ap_chem teaser: elemental abundances vs GSP-Spec [α/Fe]."""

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


ANALYSIS_ID = "13-01-ap-chem-abundances"

SKY_FRACTION = 0.01

SELECT = """
s.source_id, s.ra, s.dec, s.l, s.b,
  s.parallax, s.parallax_over_error,
  s.phot_g_mean_mag, s.bp_rp,
  r.teff_gspspec, r.logg_gspspec, r.mh_gspspec, r.alphafe_gspspec,
  r.flags_gspspec,
  c.mgfe_gspspec, c.cafe_gspspec, c.sife_gspspec, c.nife_gspspec,
  c.mgfe_gspspec_nlines, c.cafe_gspspec_nlines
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
  AND r.mh_gspspec IS NOT NULL
  AND r.alphafe_gspspec IS NOT NULL
""".strip()


def export_figures(frame, fig_dir) -> list[str]:
    fig_dir.mkdir(parents=True, exist_ok=True)
    n = len(frame)
    figures: list[str] = []

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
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
    fig.tight_layout()
    out1 = fig_dir / "cmd_mgfe_mh.png"
    fig.savefig(out1, dpi=160)
    plt.close(fig)
    figures.append(out1.name)

    # Diverge: elemental Mg vs bulk [α/Fe].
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
    fig.tight_layout()
    out2 = fig_dir / "mgfe_vs_alphafe.png"
    fig.savefig(out2, dpi=160)
    plt.close(fig)
    figures.append(out2.name)

    # Ca vs Mg elemental compare.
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
    fig.tight_layout()
    out3 = fig_dir / "cafe_vs_mgfe.png"
    fig.savefig(out3, dpi=160)
    plt.close(fig)
    figures.append(out3.name)

    (fig_dir / "export_meta.json").write_text(
        json.dumps({"figures": figures, "n": n}, indent=2) + "\n"
    )
    return figures


def main() -> None:
    print(f"=== {ANALYSIS_ID} ===", flush=True)
    paths = analysis_paths(ANALYSIS_ID, ensure_cache=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    fetched = fetch_selection(
        SELECT,
        FROM_WHERE,
        name="ap_chem_rvs_join",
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
        queries=[fetched.meta("ap_chem_rvs_join")],
        notes=(
            "ap_chem abundances ⋈ ap_rvs ⋈ gaia_source; Mg required; "
            f"shared {fetched.sample_fraction:.2%} level-{fetched.healpix_level} "
            f"sky cluster (K={fetched.n_pixels}); Mg vs [α/Fe] and Ca vs Mg diverge beats."
        ),
        table="gaiadr4.ap_chem⋈ap_rvs⋈gaia_source",
    )

    figures = export_figures(frame, paths.img_dir)
    print(f"  wrote {', '.join(figures)} n={len(frame)}", flush=True)

    write_notebook(
        paths.notebook_path,
        [
            md_cell(
                """# Elemental abundances (ap_chem)

GSP-Spec elemental ratios from `gaiadr4.ap_chem`, joined to `ap_rvs` bulk
labels and `gaia_source` for the CMD. $[\\mathrm{Mg/Fe}]$ is an elemental
tracer; $[\\alpha/\\mathrm{Fe}]$ is a bulk Spec summary --- they
**diverge**.

| Symbol | Code name | Content |
| --- | --- | --- |
| $[\\mathrm{Mg/Fe}]$ | `mgfe_gspspec` | magnesium abundance |
| $[\\mathrm{Ca/Fe}]$ | `cafe_gspspec` | calcium abundance |
| $[\\alpha/\\mathrm{Fe}]$ | `alphafe_gspspec` | bulk alpha from `ap_rvs` |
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
display(Markdown(f"Abundance join **{{len(frame):,}}** stars with published $[\\\\mathrm{{Mg/Fe}}]$."))
"""
            ),
            md_cell(
                "# Notes\n\n"
                "- Requiring `ap_chem` Mg is a bright/cool RVS selection.\n"
                "- Scatter off Mg vs $[\\alpha/\\mathrm{Fe}]$ 1:1 is the diverge beat.\n"
                "- Not a full abundance census; DataLink spectra remain deferred."
            ),
            md_cell("# Credits\n\nESA Gaia + DPAC."),
        ],
    )


if __name__ == "__main__":
    main()
