#!/usr/bin/env python3
"""Two-sequence test on the high-velocity main sequence (``plan.md``, H0-H1)."""

from __future__ import annotations

import json
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.paths import analysis_paths, repo_root
from gaia_common.plotting import configure_plots

sys.path.insert(0, str(repo_root() / "analyses" / "23-04-wd-cooling-branches" / "scripts"))
from mixture import fit_mixture  # noqa: E402

HALF, SEED = 0.25, 20270102


def split(d: pd.DataFrame, color: str, mag: str) -> tuple[dict, pd.DataFrame]:
    d = d[d[mag].between(4, 7) & d[color].between(0.3, 1.6)].copy()
    coef = np.polyfit(d[mag], d[color], 2)
    d["resid"] = d[color] - np.polyval(coef, d[mag])
    d["resid"] -= d["resid"].median()
    d = d[d["resid"].abs() < HALF].copy()
    one, two = (fit_mixture(d["resid"].to_numpy(), k, HALF, min_sigma=0.01) for k in (1, 2))
    d["group"] = np.select([two["resp"][:, 0] >= 0.9, two["resp"][:, 1] >= 0.9], ["blue", "red"], "ambiguous")
    sep, dbic = float(two["mu"][1] - two["mu"][0]), float(one["bic"] - two["bic"])
    return {"n": len(d), "delta_bic": dbic, "separation_mag": sep, "sigma": two["sigma"].tolist(),
            "weights": two["weight"].tolist(), "passes": bool(dbic > 10 and sep >= 0.05)}, d


def main() -> None:
    paths = analysis_paths("24-03-halo-sequences")
    p = pd.read_parquet(analysis_paths("01-poc-hr-diagram").cache_dir / "gaia_source_sample.parquet")
    p["vtan"] = 4.74047 * np.hypot(p["pmra"], p["pmdec"]) / p["parallax"]
    p = p[(p["vtan"] > 200) & (p["parallax_over_error"] >= 20) & (p["ruwe"] < 1.4) & p["bp_rp"].notna()].copy()
    p["mg"] = p["phot_g_mean_mag"] + 5 * np.log10(p["parallax"]) - 10
    p["mg0"], p["color0"] = p["mg"] - p["ag"], p["bp_rp"] - p["ebpminrp"]

    dered, d = split(p[p["ebpminrp"] < 0.15], "color0", "mg0")
    highb, _ = split(p[p["b"].abs() > 30], "bp_rp", "mg")
    out = {"dereddened": dered, "high_latitude_raw": highb,
           "H0": "support" if dered["passes"] and highb["passes"] else "cut"}
    if out["H0"] == "support":
        rng = np.random.default_rng(SEED)
        blue, red = (d.loc[d["group"] == g, "vtan"].to_numpy() for g in ("blue", "red"))
        boot = [np.median(rng.choice(blue, len(blue))) - np.median(rng.choice(red, len(red))) for _ in range(2000)]
        ci = np.quantile(boot, [0.025, 0.975]).tolist()
        out["H1"] = {"n_blue": len(blue), "n_red": len(red), "median_vtan_blue": float(np.median(blue)),
                     "median_vtan_red": float(np.median(red)), "diff_ci": ci,
                     "verdict": "support" if ci[0] > 0 or ci[1] < 0 else "no difference detected"}
    (paths.img_dir / "summary.json").write_text(json.dumps(out, indent=2) + "\n")

    configure_plots()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].hist2d(d["color0"], d["mg0"], bins=90)
    axes[0].invert_yaxis()
    axes[0].set_xlabel("dereddened BP − RP (mag)")
    axes[0].set_ylabel("$M_{G,0}$ (mag)")
    axes[1].hist(d["resid"], bins=60)
    axes[1].set_xlabel("color residual from ridge (mag)")
    fig.suptitle(f"Main-sequence stars with $v_{{tan}}$ > 200 km/s (N = {len(d):,})")
    fig.tight_layout()
    fig.savefig(paths.img_dir / "halo_sequences.png", dpi=150)
    plt.close(fig)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
