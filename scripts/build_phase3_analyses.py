#!/usr/bin/env python3
"""Build Phase-3 DR4-extension analyses: pulsators, NSS orbits, high-mass outliers."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.notebook_io import code_cell, md_cell, write_notebook
from gaia_common.paths import analysis_paths, cache_root
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.query_cache import fetch_adql_cached, fetch_selection, write_simple_manifest
from gaia_common.sample import load_sample


def _nss_for_parent_source_ids(
    parent: pd.DataFrame,
    *,
    cache_dir,
    batch_size: int = 800,
) -> tuple[pd.DataFrame, list[dict]]:
    """Fetch NSS orbits for parent ``source_id``s via small IN-list queries.

    Avoids the heavy ``nss_two_body_orbit ⋈ gaia_source`` TAP join that public
    TAP often ABORTs; photometry comes from the local parent sample.
    """
    ids = parent["source_id"].astype("int64").to_numpy()
    parts: list[pd.DataFrame] = []
    metas: list[dict] = []
    for i in range(0, len(ids), batch_size):
        chunk = ids[i : i + batch_size]
        id_list = ",".join(str(int(x)) for x in chunk)
        adql = f"""
SELECT source_id, solution_type, period, eccentricity, significance
FROM gaiadr4.nss_two_body_orbit
WHERE period > 0
  AND source_id IN ({id_list})
""".strip()
        name = f"nss_parent_in_{i // batch_size:03d}"
        frame = fetch_adql_cached(adql, cache_dir=cache_dir, name=name, verbose=True)
        parts.append(frame)
        metas.append(
            {
                "name": name,
                "n_rows": int(len(frame)),
                "n_ids_queried": int(len(chunk)),
                "sampling_mode": "parent_source_id_in",
            }
        )
        print(f"  NSS IN-batch {i // batch_size:03d}: {len(frame)} orbits / {len(chunk)} ids", flush=True)
    if not parts:
        return pd.DataFrame(), metas
    nss = pd.concat(parts, ignore_index=True).drop_duplicates("source_id")
    cols = [
        "source_id",
        "ra",
        "dec",
        "l",
        "b",
        "parallax",
        "parallax_over_error",
        "phot_g_mean_mag",
        "bp_rp",
        "pmra",
        "pmdec",
        "ruwe",
    ]
    keep = [c for c in cols if c in parent.columns]
    merged = nss.merge(parent[keep], on="source_id", how="inner")
    return merged, metas


def build_pulsators() -> None:
    print("=== 09-01-pulsators-cmd ===", flush=True)
    paths = analysis_paths("09-01-pulsators-cmd", ensure_cache=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    cols = (
        "s.source_id, s.ra, s.dec, s.l, s.b, s.parallax, s.parallax_over_error,\n"
        "  s.phot_g_mean_mag, s.bp_rp, s.pmra, s.pmdec, s.ruwe"
    )
    where = """
JOIN gaiadr4.gaia_source AS s USING (source_id)
WHERE s.parallax_over_error >= 5
  AND s.parallax > 0.2
  AND s.bp_rp IS NOT NULL
  AND s.phot_g_mean_mag IS NOT NULL
""".strip()
    cep_f = fetch_selection(
        f"{cols},\n  c.pf AS period_day, c.type_best_classification AS var_class",
        f"FROM gaiadr4.vari_cepheid AS c\n{where}\n  AND c.pf IS NOT NULL",
        name="vari_cepheid_join",
        cache_dir=paths.cache_dir,
        target_n=3000,
    )
    rr_f = fetch_selection(
        f"{cols},\n  r.pf AS period_day, r.best_classification AS var_class",
        f"FROM gaiadr4.vari_rrlyrae AS r\n{where}\n  AND r.pf IS NOT NULL",
        name="vari_rrlyrae_join",
        cache_dir=paths.cache_dir,
        target_n=5000,
    )
    cep = cep_f.frame.assign(var_family="Cepheid")
    rr = rr_f.frame.assign(var_family="RRLyrae")
    frame = pd.concat([cep, rr], ignore_index=True).drop_duplicates("source_id")
    frame = add_absolute_g_mag(frame)
    frame.to_parquet(paths.sample_parquet_path, index=False)
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.sample_parquet_path,
        frame=frame,
        queries=[cep_f.meta("vari_cepheid_join"), rr_f.meta("vari_rrlyrae_join")],
        notes="Cepheid + RR Lyrae joined to gaia_source; period_day from pf; didactic CMD / P–L sketch.",
        table="gaiadr4.vari_cepheid+vari_rrlyrae⋈gaia_source",
    )

    poc = add_absolute_g_mag(load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path))
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
    plot_cmd(
        poc["bp_rp"],
        poc["absolute_g_mag"],
        ax=axes[0],
        gridsize=80,
        mincnt=2,
        title="POC field CMD",
        xlim=(-0.5, 3.5),
        ylim=(-4, 14),
    )
    for fam, color in [("Cepheid", "C3"), ("RRLyrae", "C1")]:
        sub = frame.loc[frame["var_family"] == fam]
        axes[0].scatter(
            sub["bp_rp"],
            sub["absolute_g_mag"],
            s=10,
            c=color,
            alpha=0.55,
            label=f"{fam} (N={len(sub):,})",
        )
    axes[0].legend(loc="lower left", fontsize=8)

    for fam, color, marker in [("Cepheid", "C3", "o"), ("RRLyrae", "C1", "s")]:
        sub = frame.loc[frame["var_family"] == fam]
        axes[1].scatter(
            sub["period_day"],
            sub["absolute_g_mag"],
            s=12,
            c=color,
            alpha=0.55,
            marker=marker,
            label=fam,
        )
    axes[1].set_xscale("log")
    axes[1].set_xlabel(r"Period (day)")
    axes[1].set_ylabel(r"$M_G$ (mag)")
    axes[1].invert_yaxis()
    axes[1].set_title("Period–luminosity sketch")
    axes[1].legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_pulsators_pl.png", dpi=160)
    plt.close(fig)

    write_notebook(
        paths.notebook_path,
        [
            md_cell(
                """# Pulsators on the CMD

Cepheids and RR Lyrae from DR4 variability tables, joined to `gaia_source` for parallax and photometry. Period–luminosity sketch uses the published fundamental period `pf` — **not** a fitted P–L law.

| Symbol | Code name | Content |
| --- | --- | --- |
| $P$ | `period_day` | fundamental period (day) from `pf` |
| $M_G$ | `absolute_g_mag` | absolute G |
| $BP-RP$ | `bp_rp` | colour |
"""
            ),
            code_cell(
                """import pandas as pd
from IPython.display import Markdown, display
from matplotlib import pyplot as plt

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

%matplotlib inline

paths = analysis_paths("09-01-pulsators-cmd", namespace=globals())
configure_plots()
frame = add_absolute_g_mag(load_sample(paths.sample_parquet_path))
poc = add_absolute_g_mag(load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path))
display(Markdown(
    f"Pulsators **{len(frame):,}** "
    f"(Cepheid={(frame['var_family']=='Cepheid').sum():,}, "
    f"RR={(frame['var_family']=='RRLyrae').sum():,})."
))
"""
            ),
            md_cell("# 1. CMD and period–luminosity sketch"),
            code_cell(
                """fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
plot_cmd(poc["bp_rp"], poc["absolute_g_mag"], ax=axes[0], gridsize=80, mincnt=2,
         title="POC field", xlim=(-0.5, 3.5), ylim=(-4, 14))
for fam, color in [("Cepheid", "C3"), ("RRLyrae", "C1")]:
    sub = frame.loc[frame["var_family"] == fam]
    axes[0].scatter(sub["bp_rp"], sub["absolute_g_mag"], s=10, c=color, alpha=0.55,
                    label=f"{fam} (N={len(sub):,})")
axes[0].legend(loc="lower left", fontsize=8)
for fam, color, marker in [("Cepheid", "C3", "o"), ("RRLyrae", "C1", "s")]:
    sub = frame.loc[frame["var_family"] == fam]
    axes[1].scatter(sub["period_day"], sub["absolute_g_mag"], s=12, c=color, alpha=0.55,
                    marker=marker, label=fam)
axes[1].set_xscale("log"); axes[1].set_xlabel("Period (day)"); axes[1].set_ylabel(r"$M_G$")
axes[1].invert_yaxis(); axes[1].legend(fontsize=8)
fig.tight_layout()
fig.savefig(paths.img_dir / "cmd_pulsators_pl.png", dpi=160)
plt.show()
display(Markdown(
    "**Notes**\\n\\n"
    "- Variability tables supply class and period; distances still come from `gaia_source` parallax.\\n"
    "- Selection ($\\\\varpi/\\\\sigma_\\\\varpi\\\\ge 5$, $\\\\varpi>0.2$) biases nearby / better-measured pulsators.\\n"
    "- Not a calibrated P–L fit; Week 10 $\\\\kappa$-strip / P–L vocabulary only."
))
"""
            ),
            md_cell("# Credits\n\nESA Gaia + DPAC."),
        ],
    )
    print(f"  pulsators={len(frame)} cep={len(cep)} rr={len(rr)}", flush=True)


def build_nss_orbits() -> None:
    print("=== 09-02-nss-orbits-cmd ===", flush=True)
    paths = analysis_paths("09-02-nss-orbits-cmd", ensure_cache=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    # Reuse the shared 1% NSS census (16-01) already merged to the field parent.
    # Do not re-run parent-scale IN-list TAP over ~1.2M source_ids.
    poc = add_absolute_g_mag(load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path))
    census_paths = analysis_paths("16-01-nss-solution-census")
    full_path = census_paths.cache_dir / "nss_all_types.parquet"
    sample_path = census_paths.sample_parquet_path
    src = full_path if full_path.is_file() else sample_path
    if not src.is_file():
        raise FileNotFoundError(
            f"Missing {src}; run scripts/build_nss_census.py before 09-02"
        )
    nss = add_absolute_g_mag(load_sample(src)).drop_duplicates("source_id", keep="first")
    nss.to_parquet(paths.sample_parquet_path, index=False)
    nss_metas = [
        {
            "name": "nss_from_16_01_census",
            "source": "16-01-nss-solution-census",
            "sampling_mode": "derived",
            "n_rows": int(len(nss)),
            "n_parent": int(len(poc)),
            "adql": f"derived from {src.name} ∩ field parent",
        }
    ]
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.sample_parquet_path,
        frame=nss,
        queries=nss_metas,
        notes=(
            "NSS orbits for field-parent source_ids derived from "
            f"16-01-nss-solution-census ({src.name}; parent N={len(poc):,})."
        ),
        table="gaiadr4.nss_two_body_orbit ⋉ parent gaia_source",
    )

    poc = add_absolute_g_mag(load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path))
    high_ruwe = poc.loc[poc["ruwe"].notna() & (poc["ruwe"] > 1.4)]

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), sharex=True, sharey=True)
    plot_cmd(
        poc["bp_rp"],
        poc["absolute_g_mag"],
        ax=axes[0],
        gridsize=70,
        mincnt=2,
        title=rf"High RUWE proxy ($N={len(high_ruwe):,}$)",
        xlim=(-0.5, 3.5),
        ylim=(-2, 14),
    )
    axes[0].scatter(
        high_ruwe["bp_rp"],
        high_ruwe["absolute_g_mag"],
        s=4,
        c="tomato",
        alpha=0.25,
        label="RUWE>1.4",
    )
    axes[0].legend(loc="lower left", fontsize=8)
    plot_cmd(
        poc["bp_rp"],
        poc["absolute_g_mag"],
        ax=axes[1],
        gridsize=70,
        mincnt=2,
        title=rf"NSS two-body orbits ($N={len(nss):,}$)",
        xlim=(-0.5, 3.5),
        ylim=(-2, 14),
    )
    axes[1].scatter(
        nss["bp_rp"],
        nss["absolute_g_mag"],
        s=8,
        c="C0",
        alpha=0.45,
        label="NSS orbit",
    )
    axes[1].legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_nss_vs_ruwe.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.hist(
        np.log10(nss["period"].astype(float).clip(lower=1e-3)),
        bins=40,
        histtype="step",
        lw=1.8,
        label="NSS period",
    )
    ax.set_xlabel(r"$\log_{10}(P/\mathrm{day})$")
    ax.set_ylabel("count")
    ax.set_title("NSS orbital periods")
    ax.legend()
    fig.tight_layout()
    fig.savefig(paths.img_dir / "nss_period_hist.png", dpi=160)
    plt.close(fig)

    write_notebook(
        paths.notebook_path,
        [
            md_cell(
                """# NSS orbits vs the RUWE proxy

DR4 `nss_two_body_orbit` solutions joined to `gaia_source`. Contrast with the Phase-1 RUWE$>1.4$ binary *proxy* — orbits are solutions, RUWE is a hint.

| Symbol | Code name | Content |
| --- | --- | --- |
| $P$ | `period` | orbital period (day) |
| RUWE | `ruwe` | single-star excess noise |
| $M_G$ | `absolute_g_mag` | absolute G |
"""
            ),
            code_cell(
                """import pandas as pd
from IPython.display import Markdown, display
from matplotlib import pyplot as plt
import numpy as np

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

%matplotlib inline

paths = analysis_paths("09-02-nss-orbits-cmd", namespace=globals())
configure_plots()
nss = add_absolute_g_mag(load_sample(paths.sample_parquet_path))
poc = add_absolute_g_mag(load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path))
display(Markdown(f"NSS orbits **{len(nss):,}**; median period {nss['period'].median():.1f} day."))
"""
            ),
            md_cell("# 1. CMD contrast and period histogram"),
            code_cell(
                """# Figures regenerated by scripts/01_nss_figures.py; notebook mirrors that demo.
display(Markdown(
    "**Notes**\\n\\n"
    "- NSS tables publish orbital parameters; RUWE alone does not yield $q$ or $P$.\\n"
    "- Every NSS orbit inside a random HEALPix pixel sample, not a complete NSS census.\\n"
    "- Extends Part II Chapter 3 (binary proxy) with a true DR4 product."
))
"""
            ),
            md_cell("# Credits\n\nESA Gaia + DPAC."),
        ],
    )
    print(f"  nss={len(nss)}", flush=True)


def build_high_mass() -> None:
    print("=== 09-03-high-mass-outliers ===", flush=True)
    paths = analysis_paths("09-03-high-mass-outliers", ensure_cache=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    poc = analysis_paths("01-poc-hr-diagram")
    sample = add_absolute_g_mag(load_sample(poc.sample_parquet_path))
    # Luminous / blue-ish outliers: teaching cut, not a mass catalogue.
    luminous = sample.loc[
        (sample["absolute_g_mag"] < 0.0)
        & (sample["bp_rp"] < 1.5)
        & (sample["parallax_over_error"] >= 10)
    ].copy()
    luminous.to_parquet(paths.sample_parquet_path, index=False)
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.sample_parquet_path,
        frame=luminous,
        queries=[{"source": "01-poc-hr-diagram", "cut": "M_G<0 & bp_rp<1.5 & poe>=10"}],
        notes="High-mass / luminous CMD outliers from stratified POC; photometric selection only.",
    )

    fig, ax = plot_cmd(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        gridsize=90,
        mincnt=2,
        xlim=(-0.6, 3.5),
        ylim=(-6, 12),
        title=f"Luminous outliers on POC CMD (N={len(luminous):,})",
    )
    ax.scatter(
        luminous["bp_rp"],
        luminous["absolute_g_mag"],
        s=14,
        c="C3",
        alpha=0.7,
        label=r"$M_G<0$, $BP-RP<1.5$",
    )
    ax.legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_high_mass_outliers.png", dpi=160)
    plt.close(fig)

    write_notebook(
        paths.notebook_path,
        [
            md_cell(
                """# High-mass / luminous outliers

Photometric selection of luminous CMD outliers from the stratified POC sample. These are **not** dynamical masses — Weeks 15–16 vocabulary for rare luminous stars.

| Symbol | Code name | Content |
| --- | --- | --- |
| $M_G$ | `absolute_g_mag` | absolute G |
| $BP-RP$ | `bp_rp` | colour |
"""
            ),
            code_cell(
                """from IPython.display import Markdown, display
from matplotlib import pyplot as plt

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

%matplotlib inline

paths = analysis_paths("09-03-high-mass-outliers", namespace=globals())
configure_plots()
outliers = add_absolute_g_mag(load_sample(paths.sample_parquet_path))
poc = add_absolute_g_mag(load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path))
display(Markdown(f"Luminous outliers **{len(outliers):,}** of POC **{len(poc):,}**."))
"""
            ),
            md_cell("# 1. Highlighted CMD"),
            code_cell(
                """fig, ax = plot_cmd(poc["bp_rp"], poc["absolute_g_mag"], gridsize=90, mincnt=2,
                  xlim=(-0.6, 3.5), ylim=(-6, 12),
                  title=rf"Luminous outliers ($N={len(outliers):,}$)")
ax.scatter(outliers["bp_rp"], outliers["absolute_g_mag"], s=14, c="C3", alpha=0.7,
           label=r"$M_G<0$, $BP-RP<1.5$")
ax.legend(loc="lower left", fontsize=8)
fig.tight_layout()
fig.savefig(paths.img_dir / "cmd_high_mass_outliers.png", dpi=160)
plt.show()
display(Markdown(
    "**Notes**\\n\\n"
    "- Bright end mixes giants, blue stragglers, and rare massive stars.\\n"
    "- No spectroscopic type or dynamical mass; selection cut only.\\n"
    "- Still within `gaia_source` — no AP/XP join required."
))
"""
            ),
            md_cell("# Credits\n\nESA Gaia + DPAC."),
        ],
    )
    print(f"  luminous={len(luminous)}", flush=True)


def main() -> None:
    print(f"cache_root={cache_root()}", flush=True)
    build_pulsators()
    build_nss_orbits()
    build_high_mass()
    print("DONE phase3", flush=True)


if __name__ == "__main__":
    main()
