#!/usr/bin/env python3
"""Period-eccentricity circularization in Gaia NSS orbits (``plan.md``, T0-T2)."""

from __future__ import annotations

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression

from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots

TYPES = ["SB1", "AstroSpectroSB1", "Orbital", "OrbitalAlternative"]
E_CIRC, N_BOOT, SEED, MIN_N = 0.1, 1000, 20270102, 30


def p50(period: np.ndarray, circ: np.ndarray) -> float:
    """Period where the non-increasing fit of P(e < 0.1) crosses 0.5; NaN if it never does."""
    x = np.log10(period)
    fit = IsotonicRegression(increasing=False).fit(x, circ)
    grid = np.linspace(x.min(), x.max(), 600)
    y = fit.predict(grid)
    if y[0] < 0.5 or y[-1] >= 0.5:
        return float("nan")
    return float(10 ** grid[np.argmax(y < 0.5)])


def analyse(ms: pd.DataFrame, ev: pd.DataFrame) -> dict:
    rng = np.random.default_rng(SEED)
    short, long_ = ms[ms["period"] < 10], ms[ms["period"].between(20, 200)]
    out = {"n_ms": len(ms), "n_evolved": len(ev), "n_ms_short": len(short), "n_ms_long": len(long_),
           "frac_circ_short": float((short["eccentricity"] < E_CIRC).mean()),
           "frac_circ_long": float((long_["eccentricity"] < E_CIRC).mean())}
    out["T0"] = bool(min(len(short), len(long_)) >= MIN_N and out["frac_circ_short"] - out["frac_circ_long"] >= 0.3)
    boots = {}
    for name, frame in (("ms", ms), ("evolved", ev)):
        x, c = frame["period"].to_numpy(), (frame["eccentricity"] < E_CIRC).to_numpy(float)
        out[f"p50_{name}"] = p50(x, c)
        boots[name] = np.array([p50(x[i], c[i]) for i in (rng.integers(0, len(x), len(x)) for _ in range(N_BOOT))])
        finite = boots[name][np.isfinite(boots[name])]
        out[f"p50_{name}_ci"] = np.quantile(finite, [0.025, 0.975]).tolist() if len(finite) else None
        out[f"p50_{name}_boot_undefined"] = float(1 - len(finite) / N_BOOT)
    diff = boots["evolved"] - boots["ms"]
    diff = diff[np.isfinite(diff)]
    out["diff_ci"] = np.quantile(diff, [0.025, 0.975]).tolist() if len(diff) else None
    out["T1"] = bool(3 <= out["p50_ms"] <= 20)
    out["T2"] = bool(out["diff_ci"] is not None and out["diff_ci"][0] > 0)
    return out


def main() -> None:
    paths = analysis_paths("24-02-tidal-circularization")
    d = pd.read_parquet(analysis_paths("16-01-nss-solution-census").cache_dir / "nss_all_types.parquet")
    d = d[d["solution_type"].isin(TYPES) & d["period"].between(1, 1000) & d["eccentricity"].notna()]
    ms = d[(d["absolute_g_mag"] > 3.5) & (d["bp_rp"] >= 0.5) & (d["bp_rp"] < 1.5)]
    ev = d[(d["absolute_g_mag"] < 3.0) & (d["bp_rp"] >= 0.9)]
    out = {"n_exact_zero": {"ms": int((ms["eccentricity"] == 0).sum()), "evolved": int((ev["eccentricity"] == 0).sum())},
           "with_zeros": analyse(ms, ev),
           "without_zeros": analyse(ms[ms["eccentricity"] > 0], ev[ev["eccentricity"] > 0])}
    both = lambda k: "support" if out["with_zeros"][k] and out["without_zeros"][k] else "cut"
    out["verdicts"] = {k: both(k) for k in ("T0", "T1", "T2")}
    if out["verdicts"]["T0"] == "cut":
        out["verdicts"] |= {"T1": "not run (T0)", "T2": "not run (T0)"}
    (paths.img_dir / "summary.json").write_text(json.dumps(out, indent=2) + "\n")

    configure_plots()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    for ax, title, frame in ((axes[0], "Main sequence", ms), (axes[1], "Evolved", ev)):
        ax.scatter(frame["period"], frame["eccentricity"], s=3, alpha=0.5)
        ax.set_xscale("log")
        ax.set_xlabel("period (d)")
        ax.set_title(f"{title} (N={len(frame):,})")
    axes[0].set_ylabel("eccentricity")
    fig.tight_layout()
    fig.savefig(paths.img_dir / "period_eccentricity.png", dpi=150)
    plt.close(fig)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
