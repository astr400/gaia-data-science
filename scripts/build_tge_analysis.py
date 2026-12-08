#!/usr/bin/env python3
"""Build Phase-7 TGE map vs stellar extinction teaser."""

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
from gaia_common.query_cache import fetch_adql_cached, fetch_selection, write_simple_manifest


ANALYSIS_ID = "14-01-tge-vs-stellar-extinction"

# Two-step fetch: star⋈ap_xp first (archive aborts heavy 3-way joins), then
# map_opt rows for the HEALPix-9 ids implied by source_id (level-12 = // 2^35).
SKY_FRACTION = 0.01

STARS_SELECT = """
s.source_id, s.ra, s.dec, s.l, s.b,
  s.parallax, s.parallax_over_error,
  s.phot_g_mean_mag, s.bp_rp, s.ag, s.ebpminrp,
  a.azero_gspphot
""".strip()

STARS_FROM_WHERE = """
FROM gaiadr4.gaia_source AS s
JOIN gaiadr4.ap_xp AS a USING (source_id)
WHERE s.parallax_over_error >= 10
  AND s.parallax > 0
  AND s.bp_rp IS NOT NULL
  AND s.phot_g_mean_mag IS NOT NULL
  AND s.ag IS NOT NULL
  AND a.azero_gspphot IS NOT NULL
""".strip()

HPX12_DIV = 2**35  # Gaia nested HEALPix level-12 in source_id
HPX9_DIV = 4**3  # 12 → 9


def _healpix9(source_id: np.ndarray) -> np.ndarray:
    return (source_id.astype(np.int64) // HPX12_DIV) // HPX9_DIV


def _fetch_tge_for_healpix(cache_dir, healpix_ids: np.ndarray):
    """Fetch map_opt rows for unique HEALPix ids in chunks (local join)."""
    import pandas as pd

    ids = np.unique(healpix_ids.astype(np.int64))
    chunks: list[pd.DataFrame] = []
    chunk_size = 400
    for i in range(0, len(ids), chunk_size):
        batch = ids[i : i + chunk_size]
        id_list = ",".join(str(int(x)) for x in batch)
        q = f"""
SELECT healpix_id, a0_median AS a0_tge, a0_uncertainty AS a0_tge_unc, num_tracers_used
FROM gaiadr4.total_galactic_extinction_map_opt
WHERE healpix_id IN ({id_list})
  AND a0_median IS NOT NULL
""".strip()
        part = fetch_adql_cached(
            q, cache_dir=cache_dir, name=f"tge_hpx_chunk_{i // chunk_size:03d}"
        )
        chunks.append(part)
    if not chunks:
        return pd.DataFrame(
            columns=["healpix_id", "a0_tge", "a0_tge_unc", "num_tracers_used"]
        )
    return pd.concat(chunks, ignore_index=True).drop_duplicates("healpix_id")


def export_figures(frame, fig_dir) -> list[str]:
    fig_dir.mkdir(parents=True, exist_ok=True)
    n = len(frame)
    figures: list[str] = []

    # Observe: sky positions coloured by TGE A0 (map) and stellar A0.
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.2), sharey=True)
    for ax, col, label, vmin, vmax in [
        (axes[0], "a0_tge", r"$A_{0,\mathrm{TGE}}$ (map)", 0.0, 6.0),
        (axes[1], "azero_gspphot", r"$A_{0,\star}$ (GSP-Phot)", 0.0, 6.0),
    ]:
        sc = ax.scatter(
            frame["l"],
            frame["b"],
            c=frame[col],
            s=6,
            cmap="magma",
            alpha=0.55,
            vmin=vmin,
            vmax=vmax,
        )
        ax.set_xlabel(r"Galactic $\ell$ (deg)")
        ax.set_xlim(360, 0)
        ax.set_title(label)
        cb = fig.colorbar(sc, ax=ax, pad=0.02)
        cb.set_label(r"$A_0$ (mag)")
    axes[0].set_ylabel(r"Galactic $b$ (deg)")
    fig.suptitle(rf"Map vs stellar $A_0$ on sky ($N={n:,}$)", y=1.02)
    fig.tight_layout()
    out1 = fig_dir / "sky_a0_tge_vs_star.png"
    fig.savefig(out1, dpi=160, bbox_inches="tight")
    plt.close(fig)
    figures.append(out1.name)

    # Diverge: stellar A0 vs total-column TGE A0.
    a_star = frame["azero_gspphot"].to_numpy(dtype=float)
    a_map = frame["a0_tge"].to_numpy(dtype=float)
    abs_b = np.abs(frame["b"].to_numpy(dtype=float))
    ok = np.isfinite(a_star) & np.isfinite(a_map)
    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    sc = ax.scatter(
        a_map[ok],
        a_star[ok],
        c=abs_b[ok],
        s=8,
        cmap="viridis",
        alpha=0.55,
        vmin=0,
        vmax=60,
    )
    lim_hi = 8.0
    ax.plot([0, lim_hi], [0, lim_hi], "k--", lw=1.2, label="1:1")
    ax.set_xlim(0, lim_hi)
    ax.set_ylim(0, lim_hi)
    ax.set_xlabel(r"$A_{0,\mathrm{TGE}}$ (mag; total column)")
    ax.set_ylabel(r"$A_{0,\star}$ (mag; to the star)")
    ax.set_title(r"Stellar $A_0$ vs TGE map $A_0$")
    ax.set_aspect("equal", adjustable="box")
    ax.legend(loc="upper left", frameon=False)
    cb = fig.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label(r"$|b|$ (deg)")
    fig.tight_layout()
    out2 = fig_dir / "a0_star_vs_tge.png"
    fig.savefig(out2, dpi=160)
    plt.close(fig)
    figures.append(out2.name)

    # Residual vs latitude: map − star grows toward the plane (more column beyond).
    resid = a_map - a_star
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    sc = ax.scatter(
        frame["b"].to_numpy(dtype=float)[ok],
        resid[ok],
        c=a_map[ok],
        s=8,
        cmap="magma",
        alpha=0.55,
        vmin=0,
        vmax=6,
    )
    ax.axhline(0.0, color="k", ls="--", lw=1.0)
    ax.set_xlabel(r"Galactic $b$ (deg)")
    ax.set_ylabel(r"$A_{0,\mathrm{TGE}}-A_{0,\star}$ (mag)")
    ax.set_title(r"TGE − stellar $A_0$ vs latitude")
    ax.set_xlim(-90, 90)
    cb = fig.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label(r"$A_{0,\mathrm{TGE}}$ (mag)")
    fig.tight_layout()
    out3 = fig_dir / "a0_residual_vs_b.png"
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
        STARS_SELECT,
        STARS_FROM_WHERE,
        name="stars_apxp_ag",
        cache_dir=paths.cache_dir,
        sky_fraction=SKY_FRACTION,
        try_count=False,
        max_pixels_per_query=50,
    )
    stars = fetched.frame.copy()
    stars["healpix_tge"] = _healpix9(stars["source_id"].to_numpy())
    tge = _fetch_tge_for_healpix(paths.cache_dir, stars["healpix_tge"].to_numpy())
    frame = stars.merge(tge, left_on="healpix_tge", right_on="healpix_id", how="inner")
    frame = frame.drop(columns=["healpix_id"], errors="ignore")
    frame = add_absolute_g_mag(frame)
    frame.to_parquet(paths.sample_parquet_path, index=False)
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.sample_parquet_path,
        frame=frame,
        queries=[
            fetched.meta("stars_apxp_ag"),
            {
                "name": "tge_hpx_chunks",
                "adql": "SELECT … FROM total_galactic_extinction_map_opt WHERE healpix_id IN (…)",
                "n_rows": len(tge),
                "sampling_mode": "derived",
            },
        ],
        notes=(
            "Two-step: gaia_source⋈ap_xp "
            f"(shared {fetched.sample_fraction:.2%} level-{fetched.healpix_level} "
            f"K={fetched.n_pixels}), then map_opt HEALPix-9 chunks joined locally; "
            "stellar A0 vs total-column TGE diverge."
        ),
        table="gaiadr4.gaia_source⋈ap_xp + total_galactic_extinction_map_opt",
    )

    figures = export_figures(frame, paths.img_dir)
    print(f"  wrote {', '.join(figures)} n={len(frame)}", flush=True)

    write_notebook(
        paths.notebook_path,
        [
            md_cell(
                """# TGE map vs stellar extinction

Gaia `total_galactic_extinction_map_opt` publishes total-column $A_0$ on the
sky (for extragalactic sightlines). GSP-Phot `azero_gspphot` is $A_0$
**to the star**. They **diverge**: the map includes dust beyond the star.

| Symbol | Code name | Content |
| --- | --- | --- |
| $A_{0,\\mathrm{TGE}}$ | `a0_tge` | map median $A_0$ (mag) |
| $A_{0,\\star}$ | `azero_gspphot` | stellar GSP-Phot $A_0$ |
| $A_G$ | `ag` | catalogue extinction in $G$ (different band) |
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
display(Markdown(f"TGE join **{{len(frame):,}}** stars."))
"""
            ),
            md_cell(
                "# Notes\n\n"
                "- HEALPix-9 index from `source_id // 2**35 // 64`.\n"
                "- TGE is a 2D total-column map, not a 3D dust cube; external "
                "Bayestar-style maps remain deferred.\n"
                "- Do not deredden nearby disk stars with TGE as if it were $A_{0,\\star}$."
            ),
            md_cell("# Credits\n\nESA Gaia + DPAC."),
        ],
    )


if __name__ == "__main__":
    main()
