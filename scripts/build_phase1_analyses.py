#!/usr/bin/env python3
"""Build Phase-1 analysis caches, figures, and notebooks (idempotent)."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.notebook_io import code_cell, md_cell, write_notebook
from gaia_common.paths import analysis_paths, cache_root
from gaia_common.plotting import annotate_cmd_ridges, configure_plots, plot_cmd
from gaia_common.query_cache import fetch_adql_cached, write_simple_manifest
from gaia_common.sample import (
    SAMPLE_COLUMNS,
    SampleConfig,
    apply_local_quality_cuts,
    colour_uncertainty_mag,
    load_sample,
)

COLS = ",\n       ".join(SAMPLE_COLUMNS)


def _region_masks(frame: pd.DataFrame) -> dict[str, pd.Series]:
    mg = frame["absolute_g_mag"]
    colour = frame["bp_rp"]
    return {
        "faint_ms": (mg > 8) & (colour > 0.5) & (colour < 2.5),
        "red_dwarfs": (colour > 2.0) & (mg > 7),
        "giants": (mg < 2.5) & (colour > 0.8),
    }


def build_cmd_selection_bias() -> None:
    print("=== 02-02-cmd-selection-bias ===", flush=True)
    poc = analysis_paths("01-poc-hr-diagram")
    paths = analysis_paths("02-02-cmd-selection-bias", ensure_cache=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    # Rebuild from raw chunks without the POC local colour cut.
    chunk_paths = sorted(poc.chunks_dir.glob("chunk_*.parquet"))
    raw = pd.concat([pd.read_parquet(p) for p in chunk_paths], ignore_index=True)
    raw = raw.drop_duplicates(subset=["source_id"]).reset_index(drop=True)
    raw = add_absolute_g_mag(raw)

    bp = pd.to_numeric(raw["phot_bp_mean_flux_over_error"], errors="coerce")
    rp = pd.to_numeric(raw["phot_rp_mean_flux_over_error"], errors="coerce")
    colour_err = colour_uncertainty_mag(bp.to_numpy(), rp.to_numpy())
    poe = pd.to_numeric(raw["parallax_over_error"], errors="coerce")

    stacks = {
        "loose": raw.loc[(bp > 0) & (rp > 0) & np.isfinite(colour_err) & (colour_err <= 0.10)].copy(),
        "baseline": raw.loc[
            (bp > 0) & (rp > 0) & np.isfinite(colour_err) & (colour_err <= 0.05) & (poe >= 10)
        ].copy(),
        "strict": raw.loc[
            (bp > 0) & (rp > 0) & np.isfinite(colour_err) & (colour_err <= 0.02) & (poe >= 20)
        ].copy(),
    }
    for name, frame in stacks.items():
        stacks[name] = add_absolute_g_mag(frame)

    fig, axes = plt.subplots(1, 3, figsize=(15, 5), sharex=True, sharey=True)
    for ax, (name, frame) in zip(axes, stacks.items(), strict=True):
        plot_cmd(
            frame["bp_rp"],
            frame["absolute_g_mag"],
            ax=ax,
            gridsize=70,
            title=f"{name} (N={len(frame):,})",
        )
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_cut_stacks.png", dpi=150)
    plt.close(fig)

    baseline = stacks["baseline"]
    rows = []
    regions = _region_masks(baseline)
    for stack_name, frame in stacks.items():
        reg = _region_masks(frame)
        row = {"stack": stack_name, "N": len(frame), "frac_of_loose": len(frame) / max(len(stacks["loose"]), 1)}
        for region_name in regions:
            n_base = int(regions[region_name].sum())
            n_stack = int(reg[region_name].sum())
            row[f"N_{region_name}"] = n_stack
            row[f"frac_kept_{region_name}"] = n_stack / n_base if n_base else float("nan")
        rows.append(row)
    loss = pd.DataFrame(rows)
    loss_path = paths.cache_dir / "cut_stack_loss.csv"
    loss.to_csv(loss_path, index=False)
    stacks["baseline"].to_parquet(paths.cache_dir / "baseline_ref.parquet", index=False)
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.cache_dir / "baseline_ref.parquet",
        frame=stacks["baseline"],
        queries=[{"source": "01-poc-hr-diagram chunks", "note": "reused stratified sample"}],
        notes="Cut stacks on POC raw chunks: loose colour≤0.10; baseline colour≤0.05 & poe≥10; strict colour≤0.02 & poe≥20.",
    )

    write_notebook(
        paths.notebook_path,
        [
            md_cell(
                """# CMD selection bias

Compare quality-cut stacks on the stratified POC `gaia_source` sample family. Goal: show what disappears on the faint main sequence, red dwarfs, and giants when cuts tighten.

| Symbol | Code name | Content |
| --- | --- | --- |
| $\\varpi$ | `parallax` | parallax (mas) |
| $BP-RP$ | `bp_rp` | colour |
| $M_G$ | `absolute_g_mag` | absolute G |

**Notes**

- Never bind `pi` for parallax.
- Selection reshapes the diagram; this is **not** a luminosity function.
"""
            ),
            code_cell(
                """import json

import pandas as pd
from IPython.display import Markdown, display
from matplotlib import pyplot as plt

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths, cache_root
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import colour_uncertainty_mag, load_sample
import numpy as np

%matplotlib inline

paths = analysis_paths("02-02-cmd-selection-bias", namespace=globals())
poc = analysis_paths("01-poc-hr-diagram")
configure_plots()

chunk_paths = sorted(poc.chunks_dir.glob("chunk_*.parquet"))
raw = pd.concat([pd.read_parquet(p) for p in chunk_paths], ignore_index=True)
raw = raw.drop_duplicates(subset=["source_id"]).reset_index(drop=True)
raw = add_absolute_g_mag(raw)

bp = pd.to_numeric(raw["phot_bp_mean_flux_over_error"], errors="coerce")
rp = pd.to_numeric(raw["phot_rp_mean_flux_over_error"], errors="coerce")
colour_err = colour_uncertainty_mag(bp.to_numpy(), rp.to_numpy())
poe = pd.to_numeric(raw["parallax_over_error"], errors="coerce")

stacks = {
    "loose": raw.loc[(bp > 0) & (rp > 0) & np.isfinite(colour_err) & (colour_err <= 0.10)].copy(),
    "baseline": raw.loc[(bp > 0) & (rp > 0) & np.isfinite(colour_err) & (colour_err <= 0.05) & (poe >= 10)].copy(),
    "strict": raw.loc[(bp > 0) & (rp > 0) & np.isfinite(colour_err) & (colour_err <= 0.02) & (poe >= 20)].copy(),
}
display(Markdown(
    f"Cache root `{cache_root()}`. Raw chunks **{len(raw):,}** rows. "
    + ", ".join(f"**{k}**={len(v):,}" for k, v in stacks.items()) + "."
))
"""
            ),
            md_cell("# 1. Side-by-side CMDs"),
            code_cell(
                """fig, axes = plt.subplots(1, 3, figsize=(15, 5), sharex=True, sharey=True)
for ax, (name, frame) in zip(axes, stacks.items(), strict=True):
    plot_cmd(frame["bp_rp"], frame["absolute_g_mag"], ax=ax, gridsize=70, title=f"{name} (N={len(frame):,})")
fig.tight_layout()
out = paths.img_dir / "cmd_cut_stacks.png"
fig.savefig(out, dpi=150)
display(Markdown(f"Saved `{out.relative_to(paths.repo_root)}`."))
plt.show()
"""
            ),
            md_cell(
                """# 2. Loss by CMD region

Regions (baseline-defined): faint MS ($M_G>8$, $0.5<BP-RP<2.5$); red dwarfs ($BP-RP>2$, $M_G>7$); giants ($M_G<2.5$, $BP-RP>0.8$).
"""
            ),
            code_cell(
                """loss = pd.read_csv(paths.cache_dir / "cut_stack_loss.csv")
display(loss)
display(Markdown(
    "**Notes**\\n\\n"
    "- Strict cuts preferentially remove faint/red stars (lower S/N) and thin the giant end.\\n"
    "- Server-side POC fetch already required $\\varpi/\\sigma_\\varpi\\ge 10$; \"loose\" here mainly relaxes the local colour-error cut.\\n"
    "- Do not read these fractions as a luminosity function."
))
"""
            ),
            md_cell(
                """# Credits

ESA Gaia + DPAC. Cite the DR4 papers and follow [Gaia citation guidelines](https://www.cosmos.esa.int/web/gaia-users/credits).
"""
            ),
        ],
    )
    print(f"  wrote {paths.notebook_path}; loss:\\n{loss}", flush=True)


def build_volume_limited() -> None:
    print("=== 03-volume-limited-cmd ===", flush=True)
    paths = analysis_paths("03-volume-limited-cmd", ensure_cache=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    poc = analysis_paths("01-poc-hr-diagram")
    poc_sample = add_absolute_g_mag(load_sample(poc.sample_parquet_path))
    n_poc_vol = int((poc_sample["parallax"] > 10).sum())

    # Nearby stars are sparse: large random_index windows with parallax>10 abort on
    # public TAP. Use Dec-strip TOP early-stop (dense enough to finish ~10s).
    queries = []
    frames = []
    dec_strips = [(-90, -45), (-45, -15), (-15, 15), (15, 45), (45, 90)]
    for lo, hi in dec_strips:
        query = f"""
SELECT TOP 5000 {COLS}
FROM gaiadr4.gaia_source
WHERE parallax > 10
  AND parallax_over_error >= 10
  AND phot_g_mean_mag IS NOT NULL
  AND bp_rp IS NOT NULL
  AND phot_bp_mean_flux_over_error > 10
  AND phot_rp_mean_flux_over_error > 10
  AND dec >= {lo} AND dec < {hi}
""".strip()
        name = f"vol_dec_{lo}_{hi}".replace("-", "m")
        frame = fetch_adql_cached(query, cache_dir=paths.cache_dir, name=name)
        frames.append(frame)
        queries.append({"name": name, "adql": query, "n_rows": len(frame)})

    raw = pd.concat(frames, ignore_index=True).drop_duplicates(subset=["source_id"]).reset_index(drop=True)
    sample = add_absolute_g_mag(apply_local_quality_cuts(raw, SampleConfig()))
    out_parquet = paths.sample_parquet_path
    sample.to_parquet(out_parquet, index=False)
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=out_parquet,
        frame=sample,
        queries=queries,
        notes=(
            f"Volume-limited: parallax > 10 mas (d < 100 pc). "
            f"POC cache alone had only {n_poc_vol} such stars; dedicated Dec-strip TOP fetch "
            "(sparse parallax>10 + large random_index windows abort on public TAP)."
        ),
    )

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
    plot_cmd(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        ax=axes[0],
        gridsize=60,
        title=f"Volume-limited $\\varpi>10$ mas (N={len(sample):,})",
        ylim=(-1, 16),
    )
    annotate_cmd_ridges(axes[0])
    plot_cmd(
        poc_sample["bp_rp"],
        poc_sample["absolute_g_mag"],
        ax=axes[1],
        gridsize=80,
        title=f"POC magnitude-limited feel (N={len(poc_sample):,})",
    )
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_volume_vs_poc.png", dpi=150)
    plt.close(fig)

    write_notebook(
        paths.notebook_path,
        [
            md_cell(
                """# Volume-limited CMD

Local volume view: $\\varpi > 10\\,\\mathrm{mas}$ ($d < 100\\,\\mathrm{pc}$) with the same quality family as the POC. Contrasts the magnitude-limited feel of the stratified TOP sample.

| Symbol | Code name | Content |
| --- | --- | --- |
| $\\varpi$ | `parallax` | parallax (mas) |
| $M_G$ | `absolute_g_mag` | absolute G |
| $BP-RP$ | `bp_rp` | colour |

**Notes**

- Never bind `pi` for parallax.
- Volume limit ≠ unbiased LF; quality cuts remain.
"""
            ),
            code_cell(
                """import json

from IPython.display import Markdown, display
from matplotlib import pyplot as plt

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths, cache_root
from gaia_common.plotting import annotate_cmd_ridges, configure_plots, plot_cmd
from gaia_common.sample import load_sample

%matplotlib inline

paths = analysis_paths("03-volume-limited-cmd", namespace=globals())
poc = analysis_paths("01-poc-hr-diagram")
configure_plots()

manifest = json.loads(paths.manifest_path.read_text())
sample = add_absolute_g_mag(load_sample(paths.sample_parquet_path))
poc_sample = add_absolute_g_mag(load_sample(poc.sample_parquet_path))
display(Markdown(
    f"Volume-limited **{len(sample):,}** stars (`{paths.sample_parquet_path}`).\\n\\n"
    f"POC had only **{(poc_sample['parallax'] > 10).sum():,}** stars with $\\varpi>10$ mas — "
    f"dedicated Dec-strip TOP fetch under `{cache_root()}/03-volume-limited-cmd/`."
))
"""
            ),
            md_cell("# 1. CMD contrast"),
            code_cell(
                """fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
plot_cmd(sample["bp_rp"], sample["absolute_g_mag"], ax=axes[0], gridsize=60,
         title=f"Volume-limited (N={len(sample):,})", ylim=(-1, 16))
annotate_cmd_ridges(axes[0])
plot_cmd(poc_sample["bp_rp"], poc_sample["absolute_g_mag"], ax=axes[1], gridsize=80,
         title=f"POC sample (N={len(poc_sample):,})")
fig.tight_layout()
out = paths.img_dir / "cmd_volume_vs_poc.png"
fig.savefig(out, dpi=150)
display(Markdown(f"Saved `{out.relative_to(paths.repo_root)}`."))
plt.show()
display(Markdown(
    "**Notes**\\n\\n"
    "- Volume cut removes distant luminous giants that dominate a magnitude-limited CMD.\\n"
    "- Nearby M dwarfs become relatively more visible.\\n"
    "- Sampling: Dec-strip TOP early-stop (not random_index bands) — within-strip archive order can still imprint sky structure.\\n"
    "- Residual bias: $\\varpi/\\sigma_\\varpi$ and colour S/N cuts still favour cleaner photometry."
))
"""
            ),
            md_cell("# Credits\n\nESA Gaia + DPAC."),
        ],
    )
    print(f"  volume N={len(sample)} (poc had {n_poc_vol})", flush=True)


def build_ruwe_binary() -> None:
    print("=== 05-ruwe-binary-cmd ===", flush=True)
    paths = analysis_paths("05-ruwe-binary-cmd", ensure_cache=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    poc = analysis_paths("01-poc-hr-diagram")
    sample = add_absolute_g_mag(load_sample(poc.sample_parquet_path))
    threshold = 1.4
    with_ruwe = sample.dropna(subset=["ruwe"]).copy()
    high = with_ruwe.loc[with_ruwe["ruwe"] > threshold]
    low = with_ruwe.loc[with_ruwe["ruwe"] <= threshold]

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), sharex=True, sharey=True)
    plot_cmd(low["bp_rp"], low["absolute_g_mag"], ax=axes[0], gridsize=80, title=f"RUWE ≤ {threshold} (N={len(low):,})")
    plot_cmd(high["bp_rp"], high["absolute_g_mag"], ax=axes[1], gridsize=50, title=f"RUWE > {threshold} (N={len(high):,})")
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_ruwe_split.png", dpi=150)
    plt.close(fig)

    # Overlay: high-RUWE scatter on low density
    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    plot_cmd(low["bp_rp"], low["absolute_g_mag"], ax=ax, gridsize=80, title="High RUWE over low-RUWE density")
    ax.scatter(high["bp_rp"], high["absolute_g_mag"], s=2, c="tomato", alpha=0.25, label=f"RUWE>{threshold}")
    ax.legend(loc="lower left")
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_ruwe_overlay.png", dpi=150)
    plt.close(fig)

    summary = pd.DataFrame(
        [
            {"subset": "all POC", "N": len(sample)},
            {"subset": "RUWE missing", "N": int(sample["ruwe"].isna().sum())},
            {"subset": f"RUWE ≤ {threshold}", "N": len(low)},
            {"subset": f"RUWE > {threshold}", "N": len(high)},
        ]
    )
    summary.to_csv(paths.cache_dir / "ruwe_counts.csv", index=False)
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=poc.sample_parquet_path,
        frame=sample,
        queries=[{"source": "01-poc-hr-diagram", "threshold": threshold}],
        notes="RUWE split on POC filtered sample; threshold 1.4.",
    )

    write_notebook(
        paths.notebook_path,
        [
            md_cell(
                """# RUWE as a binary / blend proxy

Split the POC sample at RUWE = 1.4. High RUWE is an **observational proxy** for unresolved binaries or blends — not a dynamical mass.

| Symbol | Code name | Content |
| --- | --- | --- |
| RUWE | `ruwe` | renormalised unit weight error |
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

paths = analysis_paths("05-ruwe-binary-cmd", namespace=globals())
poc = analysis_paths("01-poc-hr-diagram")
configure_plots()
threshold = 1.4
sample = add_absolute_g_mag(load_sample(poc.sample_parquet_path))
with_ruwe = sample.dropna(subset=["ruwe"])
high = with_ruwe.loc[with_ruwe["ruwe"] > threshold]
low = with_ruwe.loc[with_ruwe["ruwe"] <= threshold]
display(pd.read_csv(paths.cache_dir / "ruwe_counts.csv"))
"""
            ),
            md_cell("# 1. Split CMDs"),
            code_cell(
                """fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), sharex=True, sharey=True)
plot_cmd(low["bp_rp"], low["absolute_g_mag"], ax=axes[0], gridsize=80, title=f"RUWE ≤ {threshold} (N={len(low):,})")
plot_cmd(high["bp_rp"], high["absolute_g_mag"], ax=axes[1], gridsize=50, title=f"RUWE > {threshold} (N={len(high):,})")
fig.tight_layout()
fig.savefig(paths.img_dir / "cmd_ruwe_split.png", dpi=150)
plt.show()

fig, ax = plt.subplots(figsize=(7.5, 6.5))
plot_cmd(low["bp_rp"], low["absolute_g_mag"], ax=ax, gridsize=80, title="High RUWE over low-RUWE density")
ax.scatter(high["bp_rp"], high["absolute_g_mag"], s=2, c="tomato", alpha=0.25, label=f"RUWE>{threshold}")
ax.legend(loc="lower left")
fig.tight_layout()
fig.savefig(paths.img_dir / "cmd_ruwe_overlay.png", dpi=150)
plt.show()
display(Markdown(
    "**Notes**\\n\\n"
    "- High-RUWE stars often sit above the single-star main sequence (overluminous / blends).\\n"
    "- RUWE is not a membership or mass measurement; NSS products are out of Phase-1 scope.\\n"
    "- Course vocabulary: Week 3 binaries / MS width — observational only."
))
"""
            ),
            md_cell("# Credits\n\nESA Gaia + DPAC."),
        ],
    )
    print(f"  low={len(low)} high={len(high)}", flush=True)


def build_extinction_sightlines() -> None:
    print("=== 06-extinction-sightlines ===", flush=True)
    paths = analysis_paths("06-extinction-sightlines", ensure_cache=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    def sightline_query(name: str, b_clause: str, l_lo: float, l_hi: float) -> tuple[str, pd.DataFrame]:
        # Longitude strips + |b| cut: TOP early-stop without sparse random_index scans.
        query = f"""
SELECT TOP 5000 {COLS}
FROM gaiadr4.gaia_source
WHERE {b_clause}
  AND l >= {l_lo} AND l < {l_hi}
  AND parallax_over_error >= 10
  AND parallax > 0
  AND phot_g_mean_mag IS NOT NULL
  AND bp_rp IS NOT NULL
  AND phot_bp_mean_flux_over_error > 10
  AND phot_rp_mean_flux_over_error > 10
""".strip()
        frame = fetch_adql_cached(query, cache_dir=paths.cache_dir, name=name)
        return query, frame

    plane_parts = []
    pole_parts = []
    queries = []
    l_strips = [(0, 120), (120, 240), (240, 360)]
    for l_lo, l_hi in l_strips:
        name = f"plane_l_{l_lo}_{l_hi}"
        q, f = sightline_query(name, "ABS(b) < 10", l_lo, l_hi)
        plane_parts.append(f)
        queries.append({"name": name, "adql": q, "n_rows": len(f)})
        name = f"pole_l_{l_lo}_{l_hi}"
        q, f = sightline_query(name, "ABS(b) > 50", l_lo, l_hi)
        pole_parts.append(f)
        queries.append({"name": name, "adql": q, "n_rows": len(f)})

    plane = add_absolute_g_mag(
        apply_local_quality_cuts(
            pd.concat(plane_parts, ignore_index=True).drop_duplicates("source_id"),
            SampleConfig(),
        )
    )
    pole = add_absolute_g_mag(
        apply_local_quality_cuts(
            pd.concat(pole_parts, ignore_index=True).drop_duplicates("source_id"),
            SampleConfig(),
        )
    )
    plane.to_parquet(paths.cache_dir / "plane_sample.parquet", index=False)
    pole.to_parquet(paths.cache_dir / "pole_sample.parquet", index=False)
    combined = pd.concat([plane.assign(sightline="plane"), pole.assign(sightline="pole")], ignore_index=True)
    combined.to_parquet(paths.sample_parquet_path, index=False)
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.sample_parquet_path,
        frame=combined,
        queries=queries,
        notes="Plane |b|<10 vs high latitude |b|>50; stratified TOP; observational reddening only.",
    )

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), sharex=True, sharey=True)
    plot_cmd(plane["bp_rp"], plane["absolute_g_mag"], ax=axes[0], gridsize=60, title=f"Plane $|b|<10$ (N={len(plane):,})")
    plot_cmd(pole["bp_rp"], pole["absolute_g_mag"], ax=axes[1], gridsize=60, title=f"High lat. $|b|>50$ (N={len(pole):,})")
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_plane_vs_pole.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.hist(plane["bp_rp"], bins=60, range=(-0.5, 4), histtype="step", density=True, label="plane", lw=1.8)
    ax.hist(pole["bp_rp"], bins=60, range=(-0.5, 4), histtype="step", density=True, label="|b|>50", lw=1.8)
    ax.set_xlabel(r"$BP-RP$ (mag)")
    ax.set_ylabel("density")
    ax.set_title("Colour distributions")
    ax.legend()
    fig.tight_layout()
    fig.savefig(paths.img_dir / "colour_hist_plane_vs_pole.png", dpi=150)
    plt.close(fig)

    write_notebook(
        paths.notebook_path,
        [
            md_cell(
                """# Extinction sightlines

Galactic plane ($|b|<10^\\circ$) versus high latitude ($|b|>50^\\circ$) CMDs from dedicated stratified TAP draws. Dust appears as reddening and dimming — **not** an extinction-corrected map.

| Symbol | Code name | Content |
| --- | --- | --- |
| $b$ | `b` | Galactic latitude (deg) |
| $BP-RP$ | `bp_rp` | colour |
| $M_G$ | `absolute_g_mag` | absolute G |
"""
            ),
            code_cell(
                """import json

import pandas as pd
from IPython.display import Markdown, display
from matplotlib import pyplot as plt

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths, cache_root
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

%matplotlib inline

paths = analysis_paths("06-extinction-sightlines", namespace=globals())
configure_plots()
plane = add_absolute_g_mag(pd.read_parquet(paths.cache_dir / "plane_sample.parquet"))
pole = add_absolute_g_mag(pd.read_parquet(paths.cache_dir / "pole_sample.parquet"))
display(Markdown(
    f"Plane **{len(plane):,}**, high-latitude **{len(pole):,}** under `{cache_root()}/06-extinction-sightlines/`."
))
"""
            ),
            md_cell("# 1. CMD and colour shift"),
            code_cell(
                """fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), sharex=True, sharey=True)
plot_cmd(plane["bp_rp"], plane["absolute_g_mag"], ax=axes[0], gridsize=60, title=f"Plane (N={len(plane):,})")
plot_cmd(pole["bp_rp"], pole["absolute_g_mag"], ax=axes[1], gridsize=60, title=f"|b|>50 (N={len(pole):,})")
fig.tight_layout()
fig.savefig(paths.img_dir / "cmd_plane_vs_pole.png", dpi=150)
plt.show()

fig, ax = plt.subplots(figsize=(7, 4.5))
ax.hist(plane["bp_rp"], bins=60, range=(-0.5, 4), histtype="step", density=True, label="plane", lw=1.8)
ax.hist(pole["bp_rp"], bins=60, range=(-0.5, 4), histtype="step", density=True, label="|b|>50", lw=1.8)
ax.set_xlabel(r"$BP-RP$"); ax.set_ylabel("density"); ax.legend()
fig.tight_layout()
fig.savefig(paths.img_dir / "colour_hist_plane_vs_pole.png", dpi=150)
plt.show()
display(Markdown(
    "**Notes**\\n\\n"
    "- Plane sightlines look redder / more extinguished; blue stars are harder to recover.\\n"
    "- No $A_G$ or dust-map correction in Phase 1.\\n"
    "- POC northern bias forced a dedicated $|b|$-selected TAP fetch."
))
"""
            ),
            md_cell("# Credits\n\nESA Gaia + DPAC."),
        ],
    )
    print(f"  plane={len(plane)} pole={len(pole)}", flush=True)


def build_open_cluster() -> None:
    print("=== 07-open-cluster-cmd ===", flush=True)
    paths = analysis_paths("07-open-cluster-cmd", ensure_cache=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    # Pleiades: RA≈56.75°, Dec≈24.12°, d≈136 pc, ϖ≈7.4 mas; pmra≈20, pmdec≈−45
    # Public TAP aborts large soft cones; keep radius modest and pre-filter parallax.
    ra0, dec0, radius_deg = 56.75, 24.12, 2.0
    query = f"""
SELECT TOP 5000 {COLS}
FROM gaiadr4.gaia_source
WHERE 1 = CONTAINS(
        POINT('ICRS', ra, dec),
        CIRCLE('ICRS', {ra0}, {dec0}, {radius_deg})
      )
  AND parallax BETWEEN 4 AND 12
  AND parallax_over_error >= 5
  AND phot_g_mean_mag IS NOT NULL
  AND bp_rp IS NOT NULL
""".strip()
    cone = fetch_adql_cached(query, cache_dir=paths.cache_dir, name="pleiades_cone_r2")
    cone = add_absolute_g_mag(cone)

    # Membership window (literature-ish; stated in Notes)
    members = cone.loc[
        (cone["parallax"] > 5.5)
        & (cone["parallax"] < 9.5)
        & (cone["pmra"] > 10)
        & (cone["pmra"] < 30)
        & (cone["pmdec"] > -55)
        & (cone["pmdec"] < -35)
    ].copy()

    cone.to_parquet(paths.cache_dir / "pleiades_cone.parquet", index=False)
    members.to_parquet(paths.sample_parquet_path, index=False)
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.sample_parquet_path,
        frame=members,
        queries=[{"name": "pleiades_cone", "adql": query, "n_cone": len(cone), "n_members": len(members)}],
        notes=(
            "Pleiades cone 2° around (56.75, 24.12) with TAP parallax 4–12 mas. "
            "Membership: 5.5<parallax<9.5 mas, 10<pmra<30, -55<pmdec<-35 mas/yr. Heuristic only."
        ),
    )

    fig, ax = plt.subplots(figsize=(7, 6.5))
    ax.scatter(cone["bp_rp"], cone["absolute_g_mag"], s=3, c="0.75", alpha=0.3, label=f"cone (N={len(cone):,})")
    ax.scatter(members["bp_rp"], members["absolute_g_mag"], s=10, c="C0", alpha=0.7, label=f"members (N={len(members):,})")
    ax.set_xlabel(r"$BP-RP$ (mag)")
    ax.set_ylabel(r"$M_G$ (mag)")
    ax.set_xlim(-0.3, 3.5)
    ax.set_ylim(-2, 14)
    ax.invert_yaxis()
    ax.set_title("Pleiades: cone vs membership window")
    ax.legend(loc="lower left")
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_pleiades.png", dpi=150)
    plt.close(fig)

    write_notebook(
        paths.notebook_path,
        [
            md_cell(
                """# Open cluster CMD — Pleiades

Cone search around the Pleiades with a simple parallax + proper-motion membership window. Discuss turnoff / MS morphology in isochrone language **without** fitting models.

| Symbol | Code name | Content |
| --- | --- | --- |
| $\\varpi$ | `parallax` | parallax (mas) |
| $\\mu_\\alpha*$ | `pmra` | proper motion in RA |
| $\\mu_\\delta$ | `pmdec` | proper motion in Dec |
| $M_G$ | `absolute_g_mag` | absolute G |

**Notes**

- Membership is a heuristic window, not Bayesian.
- Literature-scale values: $\\varpi \\sim 7.4\\,\\mathrm{mas}$, $(\\mu_\\alpha*,\\mu_\\delta)\\sim(20,-45)\\,\\mathrm{mas\\,yr^{-1}}$.
"""
            ),
            code_cell(
                """import json

import pandas as pd
from IPython.display import Markdown, display
from matplotlib import pyplot as plt

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots

%matplotlib inline

paths = analysis_paths("07-open-cluster-cmd", namespace=globals())
configure_plots()
manifest = json.loads(paths.manifest_path.read_text())
cone = add_absolute_g_mag(pd.read_parquet(paths.cache_dir / "pleiades_cone.parquet"))
members = add_absolute_g_mag(pd.read_parquet(paths.sample_parquet_path))
display(Markdown(
    f"Cone **{len(cone):,}** sources; membership window **{len(members):,}** "
    f"(parallax 5.5–9.5 mas; pmra 10–30; pmdec −55…−35 mas/yr)."
))
"""
            ),
            md_cell("# 1. Cluster sequence"),
            code_cell(
                """fig, ax = plt.subplots(figsize=(7, 6.5))
ax.scatter(cone["bp_rp"], cone["absolute_g_mag"], s=3, c="0.75", alpha=0.3, label=f"cone (N={len(cone):,})")
ax.scatter(members["bp_rp"], members["absolute_g_mag"], s=10, c="C0", alpha=0.7, label=f"members (N={len(members):,})")
ax.set_xlabel(r"$BP-RP$ (mag)"); ax.set_ylabel(r"$M_G$ (mag)")
ax.set_xlim(-0.3, 3.5); ax.set_ylim(-2, 14); ax.invert_yaxis()
ax.set_title("Pleiades: cone vs membership window"); ax.legend(loc="lower left")
fig.tight_layout()
fig.savefig(paths.img_dir / "cmd_pleiades.png", dpi=150)
plt.show()
display(Markdown(
    "**Notes**\\n\\n"
    "- Young open-cluster MS with a visible bright turnoff region relative to a field CMD.\\n"
    "- Schematic isochrone language only — no model fit in Phase 1.\\n"
    "- Field contaminants remain; tighten windows or add RUWE cuts for cleaner sequences later."
))
"""
            ),
            md_cell(
                """# Credits

This work has made use of data from the European Space Agency (ESA) mission *Gaia*
([https://www.cosmos.esa.int/gaia](https://www.cosmos.esa.int/gaia)), processed by the *Gaia*
Data Processing and Analysis Consortium (DPAC,
[https://www.cosmos.esa.int/web/gaia/dpac/consortium](https://www.cosmos.esa.int/web/gaia/dpac/consortium)).
"""
            ),
        ],
    )
    print(f"  cone={len(cone)} members={len(members)}", flush=True)


def main() -> None:
    print(f"cache_root={cache_root()}", flush=True)
    build_cmd_selection_bias()
    build_volume_limited()
    build_ruwe_binary()
    build_extinction_sightlines()
    build_open_cluster()
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
