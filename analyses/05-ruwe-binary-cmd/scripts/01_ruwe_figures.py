#!/usr/bin/env python3
"""Export RUWE-split CMD figures for the binary-proxy chapter."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample


def main() -> None:
    paths = analysis_paths("05-ruwe-binary-cmd")
    poc = analysis_paths("01-poc-hr-diagram")
    fig_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    paths.cache_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    threshold = 1.4
    sample = add_absolute_g_mag(load_sample(poc.sample_parquet_path))
    with_ruwe = sample.dropna(subset=["ruwe"]).copy()
    high = with_ruwe.loc[with_ruwe["ruwe"] > threshold]
    low = with_ruwe.loc[with_ruwe["ruwe"] <= threshold]

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), sharex=True, sharey=True)
    plot_cmd(
        low["bp_rp"],
        low["absolute_g_mag"],
        ax=axes[0],
        gridsize=80,
        title=f"RUWE ≤ {threshold} (N={len(low):,})",
    )
    plot_cmd(
        high["bp_rp"],
        high["absolute_g_mag"],
        ax=axes[1],
        gridsize=50,
        title=f"RUWE > {threshold} (N={len(high):,})",
    )
    fig.tight_layout()
    split = fig_dir / "cmd_ruwe_split.png"
    fig.savefig(split, dpi=160, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    plot_cmd(
        low["bp_rp"],
        low["absolute_g_mag"],
        ax=ax,
        gridsize=80,
        title="High RUWE over low-RUWE density",
    )
    ax.scatter(
        high["bp_rp"],
        high["absolute_g_mag"],
        s=2,
        c="tomato",
        alpha=0.25,
        label=f"RUWE>{threshold}",
    )
    ax.legend(loc="lower left")
    fig.tight_layout()
    overlay = fig_dir / "cmd_ruwe_overlay.png"
    fig.savefig(overlay, dpi=160, bbox_inches="tight")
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

    meta = {
        "figures": ["cmd_ruwe_split.png", "cmd_ruwe_overlay.png"],
        "threshold": threshold,
        "n_low": len(low),
        "n_high": len(high),
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Wrote {split.name}, {overlay.name}, ruwe_counts.csv")


if __name__ == "__main__":
    main()
