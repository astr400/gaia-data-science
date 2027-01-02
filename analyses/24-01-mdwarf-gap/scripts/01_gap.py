#!/usr/bin/env python3
"""Search the 100 pc M dwarf sequence for a narrow diagonal gap (``plan.md``, G0-G2)."""

from __future__ import annotations

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots

M0 = np.arange(9.9, 10.601, 0.01)
SLOPES = np.arange(0.0, 2.001, 0.05)
HALF, FLANK = 0.05, (0.08, 0.18)
N_NULL, JITTER, SEED = 500, 0.12, 20270102


def scan(color: np.ndarray, mg: np.ndarray, slopes=SLOPES) -> np.ndarray:
    """Z on the (slope, m0) grid."""
    use = (color >= 2.15) & (color < 2.65)
    c, m = color[use] - 2.4, mg[use]
    z = np.zeros((len(slopes), len(M0)))
    for i, s in enumerate(slopes):
        t = np.sort(m - s * c)

        def count(lo, hi):
            return np.searchsorted(t, M0 + hi) - np.searchsorted(t, M0 + lo)

        inside = count(-HALF, HALF)
        flanks = count(-FLANK[1], -FLANK[0]) + count(FLANK[0], FLANK[1])
        expect = flanks * (2 * HALF) / (2 * (FLANK[1] - FLANK[0]))
        z[i] = (expect - inside) / np.sqrt(np.maximum(expect, 1))
    return z


def best(color, mg, slopes=SLOPES) -> dict:
    z = scan(color, mg, slopes)
    i, j = np.unravel_index(z.argmax(), z.shape)
    return {"z": float(z[i, j]), "slope": float(slopes[i]), "m0": float(M0[j]),
            "at_grid_edge": bool(j in (0, len(M0) - 1) or (len(slopes) > 1 and i in (0, len(slopes) - 1)))}


def main() -> None:
    paths = analysis_paths("24-01-mdwarf-gap")
    d = pd.read_parquet(analysis_paths("03-volume-limited-cmd").cache_dir / "gaia_source_sample.parquet")
    d = d[(d["parallax_over_error"] >= 20) & (d["ruwe"] < 1.4) & (d["bp_rp"] >= 2.0) & (d["bp_rp"] < 2.8)]
    c, m = d["bp_rp"].to_numpy(), d["absolute_g_mag"].to_numpy()
    rng = np.random.default_rng(SEED)
    fit = best(c, m)
    null = np.empty(N_NULL)
    for k in range(N_NULL):
        idx = rng.integers(0, len(c), len(c))
        null[k] = scan(c[idx], m[idx] + rng.normal(0, JITTER, len(c))).max()
    p = float((1 + (null >= fit["z"]).sum()) / (1 + N_NULL))
    out = {"n": int(len(d)), "best": fit, "null_max_z_99": float(np.quantile(null, 0.99)), "p": p,
           "G0": "support" if p < 0.01 else "cut"}
    if p < 0.01:
        halves = [best(c[sel], m[sel]) for sel in ((d["random_index"] % 2 == k).to_numpy() for k in (0, 1))]
        out["G1"] = {"halves": halves, "delta_m0": abs(halves[0]["m0"] - halves[1]["m0"])}
        out["G1"]["verdict"] = "support" if out["G1"]["delta_m0"] <= 0.05 + 1e-9 else "not reproducible"
        vtan = (4.74047 * np.hypot(d["pmra"], d["pmdec"]) / d["parallax"]).to_numpy()
        slope = np.array([fit["slope"]])
        groups = {}
        for name, sel in (("slow", vtan < 30), ("fast", vtan > 50)):
            cs, ms = c[sel], m[sel]
            boot = []
            for _ in range(500):
                idx = rng.integers(0, len(cs), len(cs))
                boot.append(best(cs[idx], ms[idx], slope)["m0"])
            groups[name] = {"n": int(sel.sum()), **best(cs, ms, slope), "m0_sigma": float(np.std(boot))}
        diff = groups["fast"]["m0"] - groups["slow"]["m0"]
        err = float(np.hypot(groups["fast"]["m0_sigma"], groups["slow"]["m0_sigma"]))
        out["G2"] = {**groups, "fast_minus_slow": diff, "sigma": err,
                     "verdict": "support" if abs(diff) > 2 * err else "no difference detected"}
    (paths.img_dir / "summary.json").write_text(json.dumps(out, indent=2) + "\n")

    configure_plots()
    fig, (ax, side) = plt.subplots(1, 2, figsize=(11, 4.8))
    *_, image = ax.hist2d(c, m, bins=(160, 220), range=[[2.05, 2.75], [9.2, 11.4]], cmap="viridis")
    fig.colorbar(image, ax=ax, label="stars per cell")
    x = np.array([2.15, 2.65])
    for off in (-HALF, HALF):
        ax.plot(x, fit["m0"] + off + fit["slope"] * (x - 2.4), color="w", lw=0.8)
    ax.invert_yaxis()
    ax.set_xlabel("BP − RP (mag)")
    ax.set_ylabel("$M_G$ (mag)")
    ax.set_title("Best strip (white lines)")
    use = (c >= 2.15) & (c < 2.65)
    offset = m[use] - fit["slope"] * (c[use] - 2.4) - fit["m0"]
    side.hist(offset, bins=np.arange(-0.62, 0.621, 0.04), histtype="step", color="C0")
    side.axvspan(-HALF, HALF, color="0.85", zorder=0)
    side.set_xlabel("$M_G$ offset from strip center (mag)")
    side.set_ylabel("stars per 0.04 mag")
    side.set_title(f"Counts across the strip (Z = {fit['z']:.1f})")
    fig.tight_layout()
    fig.savefig(paths.img_dir / "mdwarf_gap.png", dpi=150)
    plt.close(fig)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
