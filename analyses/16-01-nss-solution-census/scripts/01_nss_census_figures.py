#!/usr/bin/env python3
"""Export NSS solution-type census figures from cached parquet(s)."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

TYPE_COLORS = {
    "Orbital": "C0",
    "EclipsingBinary": "C3",
    "SB1": "C1",
    "AstroSpectroSB1": "C2",
    "OrbitalAlternative": "C4",
}


def main() -> None:
    paths = analysis_paths("16-01-nss-solution-census")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    full_path = paths.cache_dir / "nss_all_types.parquet"
    if full_path.is_file():
        frame = add_absolute_g_mag(load_sample(full_path))
    elif paths.sample_parquet_path.is_file():
        frame = add_absolute_g_mag(load_sample(paths.sample_parquet_path))
    else:
        raise FileNotFoundError(
            f"Missing NSS census cache; run scripts/build_nss_census.py"
        )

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
    ax.set_ylabel("Stars in teaching join")
    ax.set_title(r"NSS solution\_type counts (HEALPix target$_n\approx 2500$)")
    for i, v in enumerate(counts.values):
        ax.text(i, v + max(counts.values) * 0.02, f"{int(v):,}", ha="center", fontsize=7)
    fig.tight_layout()
    out2 = fig_dir / "nss_solution_type_counts.png"
    fig.savefig(out2, dpi=160)
    plt.close(fig)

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

    fig, ax = plt.subplots(figsize=(9.0, 4.8), constrained_layout=True)
    fracs = []
    n_ruwe = []
    ruwe_frac_meta: dict[str, float] = {}
    for stype in TYPE_COLORS:
        sub = frame.loc[frame["solution_type"] == stype]
        if sub.empty or "ruwe" not in sub.columns:
            fracs.append(0.0)
            n_ruwe.append(0)
            ruwe_frac_meta[stype] = 0.0
        else:
            ruwe = sub["ruwe"].dropna()
            n_ruwe.append(int(len(ruwe)))
            frac = float((ruwe > 1.4).mean()) if len(ruwe) else 0.0
            fracs.append(frac)
            ruwe_frac_meta[stype] = round(frac, 3)
    ax.bar(
        range(len(TYPE_COLORS)),
        fracs,
        color=[TYPE_COLORS[k] for k in TYPE_COLORS],
        alpha=0.85,
    )
    for i, (frac, n) in enumerate(zip(fracs, n_ruwe)):
        if n == 0:
            ax.text(
                i,
                0.08,
                "no published\nRUWE",
                ha="center",
                va="bottom",
                fontsize=7,
            )
        else:
            ax.text(i, frac + 0.02, f"{frac:.0%}\n(n={n})", ha="center", va="bottom", fontsize=6)
    ax.set_xticks(range(len(TYPE_COLORS)))
    ax.set_xticklabels(list(TYPE_COLORS), rotation=30, ha="right", fontsize=8)
    ax.set_ylabel(r"Fraction with RUWE $> 1.4$ (published RUWE)")
    ax.set_ylim(0, 1.15)
    ax.set_title("NSS solutions vs RUWE proxy (diverge)")
    ax.axhline(0.5, color="k", ls="--", lw=0.8, alpha=0.5)
    out4 = fig_dir / "nss_ruwe_fraction_by_type.png"
    fig.savefig(out4, dpi=160, bbox_inches="tight")
    plt.close(fig)

    # Capped teaching mix vs manifest n_total abundance mix.
    manifest_path = paths.manifest_path
    n_total: dict[str, float] = {}
    if manifest_path.is_file():
        raw = json.loads(manifest_path.read_text())
        queries = raw if isinstance(raw, list) else raw.get("queries", [])
        for q in queries:
            st = q.get("solution_type")
            if st and q.get("n_total"):
                n_total[st] = float(q["n_total"])
    types = [t for t in TYPE_COLORS if t in n_total and n_total[t] > 0]
    if not types:
        types = [t for t in TYPE_COLORS if counts.get(t, 0) > 0]
    capped_counts = frame["solution_type"].value_counts()
    capped_frac = {
        t: float(capped_counts.get(t, 0) / max(len(frame), 1)) for t in types
    }
    total_sum = sum(n_total.get(t, 0) for t in types) or 1.0
    abund_frac = {t: float(n_total.get(t, 0) / total_sum) for t in types}
    tv = 0.5 * sum(abs(capped_frac[t] - abund_frac[t]) for t in types)

    fig, ax = plt.subplots(figsize=(9.0, 4.8), constrained_layout=True)
    xpos = np.arange(len(types))
    ax.bar(xpos - 0.2, [capped_frac[t] for t in types], 0.4, label="capped sample mix")
    ax.bar(
        xpos + 0.2,
        [abund_frac[t] for t in types],
        0.4,
        label=r"manifest $n_{\mathrm{total}}$ mix",
    )
    ax.set_xticks(xpos)
    ax.set_xticklabels(types, rotation=30, ha="right", fontsize=8)
    ax.set_ylabel("Fraction")
    ax.set_title(rf"Teaching cap vs catalogue abundance (TV$={tv:.2f}$)")
    ax.legend(fontsize=8, frameon=False)
    out5 = fig_dir / "nss_capped_vs_abundance.png"
    fig.savefig(out5, dpi=160, bbox_inches="tight")
    plt.close(fig)

    figures = [out1.name, out2.name, out3.name, out4.name, out5.name]
    (fig_dir / "export_meta.json").write_text(
        json.dumps(
            {
                "figures": figures,
                "n": int(len(frame)),
                "counts": {k: int(v) for k, v in counts.items()},
                "ruwe_gt_1p4_frac": ruwe_frac_meta,
                "capped_frac": {t: round(capped_frac[t], 4) for t in types},
                "abundance_frac": {t: round(abund_frac[t], 4) for t in types},
                "tv_capped_vs_abundance": round(float(tv), 4),
                "n_total_by_type": {t: int(n_total.get(t, 0)) for t in types},
            },
            indent=2,
        )
        + "\n"
    )
    print(f"Wrote {', '.join(figures)}")


if __name__ == "__main__":
    main()
