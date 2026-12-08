#!/usr/bin/env python3
"""Build Phase-5 GSP-Spec teaser: ap_rvs ⋈ gaia_source ⋈ ap_xp (+ optional ap_chem)."""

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


ANALYSIS_ID = "12-01-ap-rvs-gspspec"

# Shared 1% sky footprint with the field parent (not a row quota).
SKY_FRACTION = 0.01

SELECT = """
s.source_id, s.ra, s.dec, s.l, s.b,
  s.parallax, s.parallax_over_error,
  s.phot_g_mean_mag, s.bp_rp,
  r.teff_gspspec, r.logg_gspspec, r.mh_gspspec,
  r.alphafe_gspspec, r.feh_gspspec, r.flags_gspspec,
  x.teff_gspphot, x.logg_gspphot, x.mh_gspphot,
  c.mgfe_gspspec
""".strip()

FROM_WHERE = """
FROM gaiadr4.ap_rvs AS r
JOIN gaiadr4.gaia_source AS s USING (source_id)
JOIN gaiadr4.ap_xp AS x USING (source_id)
LEFT OUTER JOIN gaiadr4.ap_chem AS c USING (source_id)
WHERE s.parallax_over_error >= 10
  AND s.parallax > 0
  AND s.bp_rp IS NOT NULL
  AND s.phot_g_mean_mag IS NOT NULL
  AND r.teff_gspspec IS NOT NULL
  AND r.logg_gspspec IS NOT NULL
  AND r.mh_gspspec IS NOT NULL
  AND x.teff_gspphot IS NOT NULL
  AND x.mh_gspphot IS NOT NULL
""".strip()


def export_figures(frame, fig_dir) -> list[str]:
    fig_dir.mkdir(parents=True, exist_ok=True)
    n = len(frame)
    figures: list[str] = []

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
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
    fig.tight_layout()
    out1 = fig_dir / "cmd_mh_kiel_alpha.png"
    fig.savefig(out1, dpi=160)
    plt.close(fig)
    figures.append(out1.name)

    # Diverge: GSP-Phot vs GSP-Spec metallicity.
    mh_p = frame["mh_gspphot"].to_numpy(dtype=float)
    mh_s = frame["mh_gspspec"].to_numpy(dtype=float)
    teff_s = frame["teff_gspspec"].to_numpy(dtype=float)
    ok = np.isfinite(mh_p) & np.isfinite(mh_s)
    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    sc = ax.scatter(
        mh_p[ok],
        mh_s[ok],
        c=teff_s[ok],
        s=8,
        cmap="plasma",
        alpha=0.55,
        vmin=3500,
        vmax=7000,
    )
    lim_lo, lim_hi = -1.5, 0.8
    ax.plot([lim_lo, lim_hi], [lim_lo, lim_hi], "k--", lw=1.2, label="1:1")
    ax.set_xlim(lim_lo, lim_hi)
    ax.set_ylim(lim_lo, lim_hi)
    ax.set_xlabel(r"$[\mathrm{M/H}]_{\mathrm{Phot}}$ (dex)")
    ax.set_ylabel(r"$[\mathrm{M/H}]_{\mathrm{Spec}}$ (dex)")
    ax.set_title("GSP-Phot vs GSP-Spec metallicity")
    ax.set_aspect("equal", adjustable="box")
    ax.legend(loc="upper left", frameon=False)
    cb = fig.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label(r"$T_{\mathrm{eff,Spec}}$ (K)")
    fig.tight_layout()
    out2 = fig_dir / "mh_phot_vs_spec.png"
    fig.savefig(out2, dpi=160)
    plt.close(fig)
    figures.append(out2.name)

    # Teff diverge (secondary beat).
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
    fig.tight_layout()
    out3 = fig_dir / "teff_phot_vs_spec.png"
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
        name="ap_rvs_xp_join",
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
        queries=[fetched.meta("ap_rvs_xp_join")],
        notes=(
            "ap_rvs GSP-Spec ⋈ gaia_source ⋈ ap_xp (GSP-Phot) with optional ap_chem; "
            f"shared {fetched.sample_fraction:.2%} level-{fetched.healpix_level} "
            f"sky cluster (K={fetched.n_pixels}) for Phot vs Spec diverge."
        ),
        table="gaiadr4.ap_rvs⋈gaia_source⋈ap_xp(+ap_chem)",
    )

    figures = export_figures(frame, paths.img_dir)
    print(f"  wrote {', '.join(figures)} n={len(frame)}", flush=True)

    write_notebook(
        paths.notebook_path,
        [
            md_cell(
                """# GSP-Spec (RVS) vs GSP-Phot (XP)

RVS-based GSP-Spec parameters from `gaiadr4.ap_rvs`, joined to `gaia_source` and
`ap_xp` so photometric and spectroscopic estimators can **diverge** on the same
stars. $[\\mathrm{M/H}]$ and $T_{\\mathrm{eff}}$ are model inferences, not truth.

| Symbol | Code name | Content |
| --- | --- | --- |
| $[\\mathrm{M/H}]_{\\mathrm{Spec}}$ | `mh_gspspec` | GSP-Spec metallicity |
| $[\\mathrm{M/H}]_{\\mathrm{Phot}}$ | `mh_gspphot` | GSP-Phot metallicity |
| $[\\alpha/\\mathrm{Fe}]$ | `alphafe_gspspec` | GSP-Spec alpha enhancement |
| $M_G$ | `absolute_g_mag` | absolute G |
"""
            ),
            code_cell(
                f"""from IPython.display import Markdown, display
from matplotlib import pyplot as plt

from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

%matplotlib inline

paths = analysis_paths("{ANALYSIS_ID}", namespace=globals())
configure_plots()
frame = load_sample(paths.sample_parquet_path)
display(Markdown(f"Joined sample **{{len(frame):,}}** stars with both Spec and Phot labels."))
"""
            ),
            md_cell(
                "# 1. Observe — Spec CMD and Kiel\n\n"
                "Colour the photometric CMD by Spec metallicity; Kiel by "
                "$[\\alpha/\\mathrm{Fe}]$."
            ),
            code_cell(
                """# Re-export via scripts/01_gspspec_figures.py for writeup figures.
display(Markdown(
    "**Notes**\\n\\n"
    "- Requiring both `ap_rvs` and `ap_xp` is itself a selection (bright enough for RVS).\\n"
    "- Scatter off the Phot–Spec 1:1 line is the diverge beat — neither silently corrects the other.\\n"
    "- `ap_chem` abundances (e.g. Mg) are sparse in this window; $[\\\\alpha/\\\\mathrm{Fe}]$ carries the chemistry theme."
))
"""
            ),
            md_cell("# Credits\n\nESA Gaia + DPAC."),
        ],
    )


if __name__ == "__main__":
    main()
