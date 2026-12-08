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
from gaia_common.query_cache import ONE_PERCENT_SKY_FRACTION, fetch_selection, write_simple_manifest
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

_COLS = (
    "s.source_id, s.ra, s.dec, s.l, s.b,\n"
    "  s.parallax, s.parallax_over_error, s.phot_g_mean_mag, s.bp_rp"
)

# family -> (select, from_where, target_n | None, sky_fraction | None).
# Cepheid / RR Lyrae stay complete; EB / YSO share the 1% sky footprint;
# Flaring keeps a modest target_n HEALPix draw (not in the 1% product list).
QUERIES: dict[str, tuple[str, str, int | None, float | None]] = {
    "Cepheid": (
        f"{_COLS},\n  c.pf AS period_day",
        f"FROM gaiadr4.vari_cepheid AS c\n{_JOIN}\n  AND c.pf IS NOT NULL",
        2000,
        None,
    ),
    "RRLyrae": (
        f"{_COLS},\n  r.pf AS period_day",
        f"FROM gaiadr4.vari_rrlyrae AS r\n{_JOIN}\n  AND r.pf IS NOT NULL",
        4000,
        None,
    ),
    "EclipsingBinary": (
        f"{_COLS},\n  1.0 / e.frequency AS period_day",
        f"FROM gaiadr4.vari_eclipsing_binary AS e\n{_JOIN}\n  AND e.frequency > 0",
        None,
        ONE_PERCENT_SKY_FRACTION,
    ),
    "YSO": (_COLS, f"FROM gaiadr4.vari_yso AS y\n{_JOIN}", None, ONE_PERCENT_SKY_FRACTION),
    "Flaring": (_COLS, f"FROM gaiadr4.vari_flaring_star AS f\n{_JOIN}", 3000, None),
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
        ylim=(-4.5, 14),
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
    for fam, (select, from_where, target_n, sky_fraction) in QUERIES.items():
        name = f"vari_{fam.lower()}"
        fetched = fetch_selection(
            select,
            from_where,
            name=name,
            cache_dir=paths.cache_dir,
            target_n=target_n,
            sky_fraction=sky_fraction,
            max_pixels_per_query=50,
        )
        part = fetched.frame.copy()
        part["var_family"] = fam
        if "period_day" not in part.columns:
            part["period_day"] = np.nan
        parts.append(part)
        query_meta.append(fetched.meta(name) | {"var_family": fam})
        print(f"  {fam}: {len(part)} ({fetched.sampling_mode}, total {fetched.n_total})", flush=True)

    frame = pd.concat(parts, ignore_index=True).drop_duplicates("source_id")
    frame = add_absolute_g_mag(frame)
    frame.to_parquet(paths.sample_parquet_path, index=False)
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.sample_parquet_path,
        frame=frame,
        queries=query_meta,
        notes=(
            "Variability census: Cepheid and RR Lyrae complete; EB and YSO share the "
            f"{ONE_PERCENT_SKY_FRACTION:.0%} level-8 sky footprint with the field parent; "
            "flaring keeps a modest target_n HEALPix draw."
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
                "- Cepheid / RR Lyrae are complete for the stated cuts; EB, YSO and flaring are "
                "random HEALPix pixel samples, so class counts are not relative abundances.\n"
                "- DataLink epoch photometry (light curves) remains deferred while the "
                "archive DataLink endpoint is unavailable.\n"
                "- EB/YSO class mix is one shared sky fraction; Cepheid/RR Lyrae remain complete.\\n"
                "- Selection ($\\\\varpi/\\\\sigma_\\\\varpi\\\\ge 5$) biases nearby / better-measured variables."
            ),
            md_cell("# Credits\n\nESA Gaia + DPAC."),
        ],
    )


if __name__ == "__main__":
    main()
