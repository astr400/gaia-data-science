"""Build Phase-9 NSS solution-type census on the shared field-parent sky footprint."""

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
from gaia_common.query_cache import (
    ONE_PERCENT_SKY_FRACTION,
    fetch_selection,
    write_simple_manifest,
)
from gaia_common.sample import load_sample


ANALYSIS_ID = "16-01-nss-solution-census"
PARENT_ID = "01-poc-hr-diagram"

# Major families on the shared 1% sky fraction (not per-type target_n quotas).
# OrbitalPoorlyConstrained aborts on public TAP with period cuts — omit.
SOLUTION_TYPES = (
    "Orbital",
    "EclipsingBinary",
    "SB1",
    "AstroSpectroSB1",
    "OrbitalAlternative",
)

TYPE_COLORS = {
    "Orbital": "C0",
    "EclipsingBinary": "C3",
    "SB1": "C1",
    "AstroSpectroSB1": "C2",
    "OrbitalAlternative": "C4",
}

SKY_FRACTION = ONE_PERCENT_SKY_FRACTION

_NSS_SELECT = (
    "n.source_id, n.solution_type, n.period, n.eccentricity, n.significance"
)
_PARENT_COLS = (
    "source_id",
    "ra",
    "dec",
    "l",
    "b",
    "parallax",
    "parallax_over_error",
    "phot_g_mean_mag",
    "bp_rp",
    "ruwe",
)


def _from_where_nss_only(solution_type: str) -> str:
    """HEALPix on NSS alone (no gaia_source join — avoids TAP ABORTs)."""
    return f"""
FROM gaiadr4.nss_two_body_orbit AS n
WHERE n.solution_type = '{solution_type}'
  AND n.period > 0
""".strip()


def export_figures(frame: pd.DataFrame, fig_dir) -> list[str]:
    fig_dir.mkdir(parents=True, exist_ok=True)
    figures: list[str] = []
    poc = add_absolute_g_mag(
        load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    )

    fig, ax = plt.subplots(figsize=(8.5, 7.0))
    plot_cmd(
        poc["bp_rp"],
        poc["absolute_g_mag"],
        ax=ax,
        gridsize=80,
        mincnt=2,
        title="Field CMD + NSS solution types",
        xlim=(-0.5, 3.5),
        ylim=(-4, 14),
    )
    for stype, color in TYPE_COLORS.items():
        sub = frame.loc[frame["solution_type"] == stype]
        if sub.empty:
            continue
        ax.scatter(
            sub["bp_rp"],
            sub["absolute_g_mag"],
            s=8,
            c=color,
            alpha=0.45,
            label=f"{stype} (N={len(sub):,})",
            zorder=3,
        )
    ax.legend(loc="lower left", fontsize=7, frameon=True)
    fig.tight_layout()
    out1 = fig_dir / "cmd_nss_solution_types.png"
    fig.savefig(out1, dpi=160)
    plt.close(fig)
    figures.append(out1.name)

    counts = frame["solution_type"].value_counts().reindex(list(TYPE_COLORS), fill_value=0)
    fig, ax = plt.subplots(figsize=(9.0, 4.8))
    ax.bar(
        range(len(counts)),
        counts.values,
        color=[TYPE_COLORS[k] for k in counts.index],
        alpha=0.85,
    )
    ax.set_xticks(range(len(counts)))
    ax.set_xticklabels(list(counts.index), rotation=30, ha="right", fontsize=8)
    ax.set_ylabel("Stars retained")
    ax.set_title("NSS solution_type counts (shared parent sky footprint)")
    for i, v in enumerate(counts.values):
        ax.text(i, v + max(counts.values) * 0.02, f"{int(v):,}", ha="center", fontsize=7)
    fig.tight_layout()
    out2 = fig_dir / "nss_solution_type_counts.png"
    fig.savefig(out2, dpi=160)
    plt.close(fig)
    figures.append(out2.name)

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

    parent_paths = analysis_paths(PARENT_ID)
    parent = load_sample(parent_paths.sample_parquet_path)
    missing = [c for c in _PARENT_COLS if c not in parent.columns]
    if missing:
        raise RuntimeError(f"Parent sample missing columns: {missing}")
    parent_by_id = parent.loc[:, list(_PARENT_COLS)].drop_duplicates("source_id")
    print(f"  parent {PARENT_ID}: {len(parent_by_id):,} source_ids", flush=True)

    parts: list[pd.DataFrame] = []
    query_meta: list[dict] = []
    for stype in SOLUTION_TYPES:
        safe = stype.lower().replace(" ", "_")
        try:
            # Shared level-8 sky fraction on NSS alone; photometry from parent merge.
            fetched = fetch_selection(
                _NSS_SELECT,
                _from_where_nss_only(stype),
                name=f"nss_{safe}",
                cache_dir=paths.cache_dir,
                sky_fraction=SKY_FRACTION,
                source_id_column="n.source_id",
                try_count=False,
                max_pixels_per_query=50,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"  SKIP {stype}: {exc}", flush=True)
            continue
        nss = fetched.frame
        if nss.empty:
            print(f"  {stype}: 0 NSS rows in sky footprint", flush=True)
            query_meta.append(fetched.meta(f"nss_{safe}") | {"solution_type": stype})
            continue
        merged = nss.merge(parent_by_id, on="source_id", how="inner")
        parts.append(merged)
        meta = fetched.meta(f"nss_{safe}") | {
            "solution_type": stype,
            "n_rows_nss_sky": int(len(nss)),
            "n_rows_parent_overlap": int(len(merged)),
            "sampling_mode": "derived",
        }
        query_meta.append(meta)
        print(
            f"  {stype}: NSS sky={len(nss):,} ∩ parent={len(merged):,} "
            f"(level-{fetched.healpix_level} K={fetched.n_pixels})",
            flush=True,
        )
    if not parts:
        raise RuntimeError("No NSS solution-type joins succeeded")

    frame = pd.concat(parts, ignore_index=True)
    frame_unique = frame.drop_duplicates("source_id", keep="first")
    frame_unique = add_absolute_g_mag(frame_unique)
    frame = add_absolute_g_mag(frame)
    frame_unique.to_parquet(paths.sample_parquet_path, index=False)
    full_path = paths.cache_dir / "nss_all_types.parquet"
    frame.to_parquet(full_path, index=False)

    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.sample_parquet_path,
        frame=frame_unique,
        queries=query_meta,
        notes=(
            f"NSS census: shared {SKY_FRACTION:.0%} level-8 sky draw on "
            "nss_two_body_orbit, then inner-merge to field parent photometry "
            "(class mix = one sky fraction; avoids nss⋈gaia_source TAP joins); "
            f"full stacked frame also at {full_path.name}."
        ),
        table="gaiadr4.nss_two_body_orbit⋈gaia_source",
    )

    figures = export_figures(frame, paths.img_dir)
    print(f"  wrote {', '.join(figures)} unique={len(frame_unique)} rows={len(frame)}", flush=True)

    write_notebook(
        paths.notebook_path,
        [
            md_cell(
                """# NSS solution-type census

Major `nss_two_body_orbit.solution_type` families on the shared field-parent
sky footprint, with photometry merged locally from the parent.
Types **diverge** in CMD locus, period distribution, and overlap with the
RUWE$>1.4$ proxy.

| Type | Role |
| --- | --- |
| Orbital / OrbitalAlternative / OrbitalPoorlyConstrained | Astrometric orbits |
| EclipsingBinary | Photometric eclipses |
| SB1 / AstroSpectroSB1 | Spectroscopic / combined |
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
display(Markdown(f"Unique sources **{{len(frame):,}}** (first solution_type kept)."))
display(frame['solution_type'].value_counts().to_frame('N'))
"""
            ),
            md_cell(
                "# Notes\n\n"
                "- Per `solution_type`: HEALPix sky cluster on NSS alone, then "
                "inner-merge to the shared field parent (avoids heavy TAP joins).\\n"
                "- RUWE is a proxy; orbital solutions are the correction path — they are not identical.\\n"
                "- DataLink epoch products remain deferred while the archive endpoint is down."
            ),
            md_cell("# Credits\n\nESA Gaia + DPAC."),
        ],
    )


if __name__ == "__main__":
    main()
