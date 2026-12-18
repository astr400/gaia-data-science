#!/usr/bin/env python3
"""Export cut-stack CMD figures for the selection-bias chapter."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import colour_uncertainty_mag


def _region_masks(frame: pd.DataFrame) -> dict[str, pd.Series]:
    mg = frame["absolute_g_mag"]
    colour = frame["bp_rp"]
    return {
        "faint_ms": (mg > 8) & (colour > 0.5) & (colour < 2.5),
        "red_dwarfs": (colour > 2.0) & (mg > 7),
        "giants": (mg < 2.5) & (colour > 0.8),
    }


def main() -> None:
    paths = analysis_paths("02-02-cmd-selection-bias")
    poc = analysis_paths("01-poc-hr-diagram")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    paths.cache_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    chunk_paths = sorted(poc.chunks_dir.glob("chunk_*.parquet"))
    if not chunk_paths:
        raise FileNotFoundError(f"No POC chunks under {poc.chunks_dir}")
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
    out = fig_dir / "cmd_cut_stacks.png"
    fig.savefig(out, dpi=160, bbox_inches="tight")
    plt.close(fig)

    baseline = stacks["baseline"]
    regions = _region_masks(baseline)
    rows = []
    for stack_name, frame in stacks.items():
        reg = _region_masks(frame)
        row = {
            "stack": stack_name,
            "N": len(frame),
            "frac_of_loose": len(frame) / max(len(stacks["loose"]), 1),
        }
        for region_name in regions:
            n_base = int(regions[region_name].sum())
            n_stack = int(reg[region_name].sum())
            row[f"N_{region_name}"] = n_stack
            row[f"frac_kept_{region_name}"] = n_stack / n_base if n_base else float("nan")
        rows.append(row)
    loss = pd.DataFrame(rows)
    loss.to_csv(paths.cache_dir / "cut_stack_loss.csv", index=False)

    # Share of baseline stars that survive the strict stack, by M_G bin.
    mg_edges = [-5.0, 0.0, 2.5, 4.0, 6.0, 8.0, 10.0, 12.0, 20.0]
    strict_ids = pd.Index(stacks["strict"]["source_id"])
    in_strict = baseline["source_id"].isin(strict_ids)
    mg_bin = pd.cut(baseline["absolute_g_mag"], mg_edges)
    keep_by_mg = in_strict.groupby(mg_bin, observed=True).mean()

    meta = {
        "figures": ["cmd_cut_stacks.png"],
        "n_raw": len(raw),
        "n_stacks": {k: len(v) for k, v in stacks.items()},
        "strict_keep_frac_of_baseline": float(in_strict.mean()),
        "strict_keep_frac_by_mg_bin": {
            f"({iv.left:g},{iv.right:g}]": round(float(v), 4) for iv, v in keep_by_mg.items()
        },
        "strict_keep_frac_giants_by_distance_pc": {
            f"({iv.left:g},{iv.right:g}]": round(float(v), 4)
            for iv, v in in_strict[regions["giants"]]
            .groupby(
                pd.cut(1000.0 / baseline.loc[regions["giants"], "parallax"], [0, 2000, 4000, 1e5]),
                observed=True,
            )
            .mean()
            .items()
        },
        "strict_keep_frac_by_region": {
            name: round(float(in_strict[mask].mean()), 4) for name, mask in regions.items()
        },
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Wrote {out} and cut_stack_loss.csv")


if __name__ == "__main__":
    main()
