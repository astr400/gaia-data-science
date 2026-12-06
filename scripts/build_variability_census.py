#!/usr/bin/env python3
"""Build Phase-8 variability census: multiple DR4 vari_* classes on one CMD."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.notebook_io import code_cell, md_cell, write_notebook
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.query_cache import fetch_adql_cached, write_simple_manifest
from gaia_common.sample import load_sample


ANALYSIS_ID = "15-01-variability-census"

# Shared photometry/quality join fragment.
_JOIN = """
JOIN gaiadr4.gaia_source AS s USING (source_id)
WHERE s.parallax_over_error >= 5
  AND s.parallax > 0.2
  AND s.bp_rp IS NOT NULL
  AND s.phot_g_mean_mag IS NOT NULL
""".strip()

QUERIES: dict[str, str] = {
    "Cepheid": f"""
SELECT TOP 2000
  s.source_id, s.ra, s.dec, s.l, s.b,
  s.parallax, s.parallax_over_error, s.phot_g_mean_mag, s.bp_rp,
  c.pf AS period_day, 'Cepheid' AS var_family
FROM gaiadr4.vari_cepheid AS c
{_JOIN}
  AND c.pf IS NOT NULL
""".strip(),
    "RRLyrae": f"""
SELECT TOP 4000
  s.source_id, s.ra, s.dec, s.l, s.b,
  s.parallax, s.parallax_over_error, s.phot_g_mean_mag, s.bp_rp,
  r.pf AS period_day, 'RRLyrae' AS var_family
FROM gaiadr4.vari_rrlyrae AS r
{_JOIN}
  AND r.pf IS NOT NULL
""".strip(),
    "EclipsingBinary": f"""
SELECT TOP 4000
  s.source_id, s.ra, s.dec, s.l, s.b,
  s.parallax, s.parallax_over_error, s.phot_g_mean_mag, s.bp_rp,
  1.0 / e.frequency AS period_day, 'EclipsingBinary' AS var_family
FROM gaiadr4.vari_eclipsing_binary AS e
{_JOIN}
  AND e.frequency IS NOT NULL
  AND e.frequency > 0
""".strip(),
    "YSO": f"""
SELECT TOP 3000
  s.source_id, s.ra, s.dec, s.l, s.b,
  s.parallax, s.parallax_over_error, s.phot_g_mean_mag, s.bp_rp,
  'YSO' AS var_family
FROM gaiadr4.vari_yso AS y
{_JOIN}
""".strip(),
    "Flaring": f"""
SELECT TOP 3000
  s.source_id, s.ra, s.dec, s.l, s.b,
  s.parallax, s.parallax_over_error, s.phot_g_mean_mag, s.bp_rp,
  'Flaring' AS var_family
FROM gaiadr4.vari_flaring_star AS f
{_JOIN}
""".strip(),
}

FAMILY_COLORS = {
    "Cepheid": "C3",
    "RRLyrae": "C1",
    "EclipsingBinary": "C0",
    "YSO": "C2",
    "Flaring": "C4",
}


def export_figures(frame: pd.DataFrame, fig_dir) -> list[str]:
    fig_dir.mkdir(parents=True, exist_ok=True)
    figures: list[str] = []
    poc = add_absolute_g_mag(
        load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    )

    # Observe / diverge: field CMD with variability classes overlaid.
    fig, ax = plt.subplots(figsize=(8.5, 7.0))
    plot_cmd(
        poc["bp_rp"],
        poc["absolute_g_mag"],
        ax=ax,
        gridsize=80,
        mincnt=2,
        title="Field CMD + variability classes",
        xlim=(-0.5, 3.5),
        ylim=(-4, 14),
    )
    for fam, color in FAMILY_COLORS.items():
        sub = frame.loc[frame["var_family"] == fam]
        if sub.empty:
            continue
        ax.scatter(
            sub["bp_rp"],
            sub["absolute_g_mag"],
            s=10,
            c=color,
            alpha=0.55,
            label=f"{fam} (N={len(sub):,})",
            zorder=3,
        )
    ax.legend(loc="lower left", fontsize=8, frameon=True)
    fig.tight_layout()
    out1 = fig_dir / "cmd_variability_classes.png"
    fig.savefig(out1, dpi=160)
    plt.close(fig)
    figures.append(out1.name)

    # Class counts.
    counts = frame["var_family"].value_counts().reindex(list(FAMILY_COLORS), fill_value=0)
    fig, ax = plt.subplots(figsize=(8.0, 4.8))
    ax.bar(
        counts.index.astype(str),
        counts.values,
        color=[FAMILY_COLORS[k] for k in counts.index],
        alpha=0.85,
    )
    ax.set_ylabel("Stars in teaching join")
    ax.set_title("Variability class counts (teaching subsets)")
    ax.tick_params(axis="x", rotation=25)
    for i, v in enumerate(counts.values):
        ax.text(i, v + max(counts.values) * 0.02, f"{int(v):,}", ha="center", fontsize=8)
    fig.tight_layout()
    out2 = fig_dir / "variability_class_counts.png"
    fig.savefig(out2, dpi=160)
    plt.close(fig)
    figures.append(out2.name)

    # Period diverge: classes with periods occupy different P–L strips.
    fig, ax = plt.subplots(figsize=(8.0, 6.0))
    for fam, color, marker in [
        ("Cepheid", "C3", "o"),
        ("RRLyrae", "C1", "s"),
        ("EclipsingBinary", "C0", "^"),
    ]:
        sub = frame.loc[
            (frame["var_family"] == fam) & frame["period_day"].notna() & (frame["period_day"] > 0)
        ]
        if sub.empty:
            continue
        ax.scatter(
            sub["period_day"],
            sub["absolute_g_mag"],
            s=12,
            c=color,
            alpha=0.5,
            marker=marker,
            label=fam,
        )
    ax.set_xscale("log")
    ax.set_xlabel("Period (day)")
    ax.set_ylabel(r"$M_G$ (mag)")
    ax.invert_yaxis()
    ax.set_title("Period–luminosity sketch by class")
    ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    out3 = fig_dir / "period_luminosity_classes.png"
    fig.savefig(out3, dpi=160)
    plt.close(fig)
    figures.append(out3.name)

    (fig_dir / "export_meta.json").write_text(
        json.dumps(
            {
                "figures": figures,
                "n": int(len(frame)),
                "counts": {k: int(v) for k, v in counts.items()},
            },
            indent=2,
        )
        + "\n"
    )
    return figures


def main() -> None:
    print(f"=== {ANALYSIS_ID} ===", flush=True)
    paths = analysis_paths(ANALYSIS_ID, ensure_cache=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    parts: list[pd.DataFrame] = []
    query_meta: list[dict] = []
    for fam, adql in QUERIES.items():
        part = fetch_adql_cached(adql, cache_dir=paths.cache_dir, name=f"vari_{fam.lower()}")
        part = part.copy()
        part["var_family"] = fam
        if "period_day" not in part.columns:
            part["period_day"] = np.nan
        parts.append(part)
        query_meta.append({"name": f"vari_{fam.lower()}", "adql": adql, "n_rows": len(part)})
        print(f"  {fam}: {len(part)}", flush=True)

    frame = pd.concat(parts, ignore_index=True).drop_duplicates("source_id")
    frame = add_absolute_g_mag(frame)
    frame.to_parquet(paths.sample_parquet_path, index=False)
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.sample_parquet_path,
        frame=frame,
        queries=query_meta,
        notes=(
            "Expanded variability census: Cepheid, RR Lyrae, EB, YSO, flaring "
            "TOP joins to gaia_source; class loci diverge on the CMD."
        ),
        table="gaiadr4.vari_*⋈gaia_source",
    )

    figures = export_figures(frame, paths.img_dir)
    print(f"  wrote {', '.join(figures)} n={len(frame)}", flush=True)

    write_notebook(
        paths.notebook_path,
        [
            md_cell(
                """# Variability census (multi-class)

Several DR4 `vari_*` tables joined to `gaia_source`. Classes **diverge** on the
photometric CMD; periods (where published) are the specialised product that
photometry alone cannot invent.

| Family | Table | Period |
| --- | --- | --- |
| Cepheid / RR Lyrae | `vari_cepheid` / `vari_rrlyrae` | `pf` |
| Eclipsing binary | `vari_eclipsing_binary` | $1/\\mathrm{frequency}$ |
| YSO / Flaring | `vari_yso` / `vari_flaring_star` | (none in this join) |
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
display(Markdown(f"Census **{{len(frame):,}}** unique sources across classes."))
display(frame['var_family'].value_counts().to_frame('N'))
"""
            ),
            md_cell(
                "# Notes\n\n"
                "- Still TOP teaching subsets — not a full DR4 variability census.\n"
                "- DataLink epoch photometry (light curves) remains deferred while the "
                "archive DataLink endpoint is unavailable.\n"
                "- Selection ($\\\\varpi/\\\\sigma_\\\\varpi\\\\ge 5$) biases nearby / better-measured variables."
            ),
            md_cell("# Credits\n\nESA Gaia + DPAC."),
        ],
    )


if __name__ == "__main__":
    main()
