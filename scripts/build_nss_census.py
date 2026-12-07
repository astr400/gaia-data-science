#!/usr/bin/env python3
"""Build Phase-9 NSS solution-type census (one capped selection per major solution_type)."""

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
from gaia_common.query_cache import fetch_selection, write_simple_manifest
from gaia_common.sample import load_sample


ANALYSIS_ID = "16-01-nss-solution-census"

# Major families, each capped near TARGET_PER_TYPE — not a full NSS download.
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


TARGET_PER_TYPE = 2500

_SELECT = (
    "s.source_id, s.ra, s.dec, s.l, s.b,\n"
    "  s.parallax, s.parallax_over_error,\n"
    "  s.phot_g_mean_mag, s.bp_rp, s.ruwe,\n"
    "  n.solution_type, n.period, n.eccentricity, n.significance"
)


def _from_where_for(solution_type: str) -> str:
    return f"""
FROM gaiadr4.nss_two_body_orbit AS n
JOIN gaiadr4.gaia_source AS s USING (source_id)
WHERE n.solution_type = '{solution_type}'
  AND s.parallax_over_error >= 10
  AND s.parallax > 0
  AND s.bp_rp IS NOT NULL
  AND s.phot_g_mean_mag IS NOT NULL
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
    ax.set_title(f"NSS solution_type counts (capped near N={TARGET_PER_TYPE})")
    for i, v in enumerate(counts.values):
        ax.text(i, v + max(counts.values) * 0.02, f"{int(v):,}", ha="center", fontsize=7)
    fig.tight_layout()
    out2 = fig_dir / "nss_solution_type_counts.png"
    fig.savefig(out2, dpi=160)
    plt.close(fig)
    figures.append(out2.name)

    # Period histograms by type — density per log10(P) so long-P families stay visible.
    fig, ax = plt.subplots(figsize=(8.5, 5.5))
    bins = np.logspace(-1, 4, 40)
    log_widths = np.diff(np.log10(bins))
    for stype, color in TYPE_COLORS.items():
        sub = frame.loc[
            (frame["solution_type"] == stype)
            & frame["period"].notna()
            & (frame["period"] > 0)
        ]
        if len(sub) < 20:
            continue
        hist_counts, _ = np.histogram(sub["period"].to_numpy(dtype=float), bins=bins)
        dens = hist_counts / (hist_counts.sum() * log_widths)
        ax.stairs(dens, bins, color=color, lw=1.6, label=stype, alpha=0.9)
    ax.set_xscale("log")
    ax.set_xlabel("Orbital period (day)")
    ax.set_ylabel(r"Density per $\log_{10}(P/\mathrm{day})$")
    ax.set_title("Period distributions by NSS solution_type")
    ax.legend(loc="upper right", fontsize=7)
    fig.tight_layout()
    out3 = fig_dir / "nss_period_by_type.png"
    fig.savefig(out3, dpi=160)
    plt.close(fig)
    figures.append(out3.name)

    # RUWE diverge: fraction with RUWE>1.4 by solution type.
    fig, ax = plt.subplots(figsize=(9.0, 4.8))
    fracs = []
    for stype in TYPE_COLORS:
        sub = frame.loc[frame["solution_type"] == stype]
        if sub.empty or "ruwe" not in sub.columns:
            fracs.append(0.0)
            continue
        fracs.append(float((sub["ruwe"] > 1.4).mean()))
    ax.bar(
        range(len(TYPE_COLORS)),
        fracs,
        color=[TYPE_COLORS[k] for k in TYPE_COLORS],
        alpha=0.85,
    )
    ax.set_xticks(range(len(TYPE_COLORS)))
    ax.set_xticklabels(list(TYPE_COLORS), rotation=30, ha="right", fontsize=8)
    ax.set_ylabel(r"Fraction with RUWE $> 1.4$")
    ax.set_ylim(0, 1.05)
    ax.set_title("NSS solutions vs RUWE proxy (diverge)")
    ax.axhline(0.5, color="k", ls="--", lw=0.8, alpha=0.5)
    fig.tight_layout()
    out4 = fig_dir / "nss_ruwe_fraction_by_type.png"
    fig.savefig(out4, dpi=160)
    plt.close(fig)
    figures.append(out4.name)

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
    for stype in SOLUTION_TYPES:
        safe = stype.lower().replace(" ", "_")
        try:
            fetched = fetch_selection(
                _SELECT,
                _from_where_for(stype),
                name=f"nss_{safe}",
                cache_dir=paths.cache_dir,
                target_n=TARGET_PER_TYPE,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"  SKIP {stype}: {exc}", flush=True)
            continue
        parts.append(fetched.frame)
        query_meta.append(fetched.meta(f"nss_{safe}") | {"solution_type": stype})
        print(f"  {stype}: {len(fetched.frame)} ({fetched.sampling_mode}, total {fetched.n_total})", flush=True)
    if not parts:
        raise RuntimeError("No NSS solution-type joins succeeded")

    frame = pd.concat(parts, ignore_index=True)
    # Keep first solution_type per source for unique CMD overlay; retain all for counts/hist.
    frame_unique = frame.drop_duplicates("source_id", keep="first")
    frame_unique = add_absolute_g_mag(frame_unique)
    frame = add_absolute_g_mag(frame)
    # Prefer unique for CMD export sample parquet (cleaner); store full in quests.
    frame_unique.to_parquet(paths.sample_parquet_path, index=False)
    # Also cache full multi-type frame for period/RUWE panels.
    full_path = paths.cache_dir / "nss_all_types.parquet"
    frame.to_parquet(full_path, index=False)

    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.sample_parquet_path,
        frame=frame_unique,
        queries=query_meta,
        notes=(
            "NSS census by solution_type (complete or HEALPix pixel sample per type); "
            "CMD/period/RUWE diverge; "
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

Major `nss_two_body_orbit.solution_type` families joined to `gaia_source`.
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
                "- Per `solution_type`: complete if small, else every row in a uniform "
                "random HEALPix pixel sample — not a full NSS download.\\n"
                "- RUWE is a proxy; orbital solutions are the correction path — they are not identical.\\n"
                "- DataLink epoch products remain deferred while the archive endpoint is down."
            ),
            md_cell("# Credits\n\nESA Gaia + DPAC."),
        ],
    )


if __name__ == "__main__":
    main()
