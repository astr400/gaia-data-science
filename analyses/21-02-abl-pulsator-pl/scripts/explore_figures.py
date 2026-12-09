#!/usr/bin/env python3
"""Hard-cut M_G P–L versus astrometry-based luminosity (linear in parallax)."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

POE_HARD = 5.0
# ABL admits lower S/N stars (still require finite positive parallax).
POE_SOFT = 2.0


def _fit_mg_logp(logp: np.ndarray, mg: np.ndarray) -> tuple[float, float, float]:
    """Ordinary least squares M_G = a + b log10 P; return a, b, rms."""
    x = np.column_stack([np.ones(len(logp)), logp])
    coef, _, _, _ = np.linalg.lstsq(x, mg, rcond=None)
    pred = x @ coef
    rms = float(np.sqrt(np.mean((mg - pred) ** 2)))
    return float(coef[0]), float(coef[1]), rms


def _fit_abl(logp: np.ndarray, g: np.ndarray, plx: np.ndarray, plx_err: np.ndarray) -> dict:
    """ABL-style: ϖ = 10^{0.2(a+b logP - G)} roughly → fit ϖ * 10^{0.2 G} = 10^{0.2(a+b logP)}.

    Work in linearised form: y = ϖ * 10^{0.2 G}, log10 y = 0.2 (a + b logP),
    so fit log10(y) = A + B logP with weights from parallax S/N.
    """
    y = plx * 10 ** (0.2 * g)
    ok = np.isfinite(y) & (y > 0) & np.isfinite(logp)
    logp, y, plx, plx_err, g = logp[ok], y[ok], plx[ok], plx_err[ok], g[ok]
    logy = np.log10(y)
    # Weight by (ϖ/σ_ϖ)^2 clipped.
    poe = plx / np.clip(plx_err, 1e-6, None)
    w = np.clip(poe, 0.5, 50.0) ** 2
    x = np.column_stack([np.ones(len(logp)), logp])
    # Weighted least squares
    sw = np.sqrt(w)[:, None]
    coef, _, _, _ = np.linalg.lstsq(sw * x, sw[:, 0] * logy, rcond=None)
    A, B = float(coef[0]), float(coef[1])
    # Implied M_G = a + b logP with a=5A, wait: log10 y = 0.2(a+b logP) => a+b logP = 5 log10 y
    # So a = 5 A, b = 5 B.
    a, b = 5.0 * A, 5.0 * B
    mg_abl = a + b * logp
    mg_obs = g + 5 * np.log10(plx) - 10
    resid = mg_obs - mg_abl
    # Residual only where poe high enough for fair comparison
    return {
        "a": a,
        "b": b,
        "n": int(len(logp)),
        "rms_mg_all": float(np.sqrt(np.mean(resid**2))),
        "rms_mg_poe5": float(np.sqrt(np.mean(resid[poe >= POE_HARD] ** 2))) if (poe >= POE_HARD).any() else float("nan"),
    }


def main() -> None:
    paths = analysis_paths("21-02-abl-pulsator-pl")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    t0 = time.perf_counter()

    sample = add_absolute_g_mag(
        load_sample(analysis_paths("09-01-pulsators-cmd").sample_parquet_path)
    )
    sample = sample.dropna(subset=["period_day", "parallax", "parallax_over_error", "phot_g_mean_mag", "absolute_g_mag"])
    sample = sample.loc[sample["period_day"] > 0].copy()
    sample["logp"] = np.log10(sample["period_day"])
    # Reconstruct sigma_parallax
    sample["parallax_error"] = sample["parallax"] / sample["parallax_over_error"]

    results = {}
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 5.0), sharey=True)
    for ax, family, color in (
        (axes[0], "Cepheid", "C3"),
        (axes[1], "RRLyrae", "C0"),
    ):
        sub = sample.loc[sample["var_family"] == family].copy()
        hard = sub.loc[sub["parallax_over_error"] >= POE_HARD]
        soft = sub.loc[sub["parallax_over_error"] >= POE_SOFT]
        a_h, b_h, rms_h = _fit_mg_logp(
            hard["logp"].to_numpy(dtype=float),
            hard["absolute_g_mag"].to_numpy(dtype=float),
        )
        abl = _fit_abl(
            soft["logp"].to_numpy(dtype=float),
            soft["phot_g_mean_mag"].to_numpy(dtype=float),
            soft["parallax"].to_numpy(dtype=float),
            soft["parallax_error"].to_numpy(dtype=float),
        )
        results[family] = {
            "n_hard": int(len(hard)),
            "n_abl": abl["n"],
            "hard_intercept": a_h,
            "hard_slope": b_h,
            "hard_rms": rms_h,
            "abl_intercept": abl["a"],
            "abl_slope": abl["b"],
            "abl_rms_poe5": abl["rms_mg_poe5"],
            "abl_rms_all": abl["rms_mg_all"],
            "n_gain": int(abl["n"] - len(hard)),
        }
        ax.scatter(hard["logp"], hard["absolute_g_mag"], s=10, c=color, alpha=0.55, label=f"hard poe≥{POE_HARD:g}")
        low = soft.loc[soft["parallax_over_error"] < POE_HARD]
        if len(low):
            ax.scatter(low["logp"], low["absolute_g_mag"], s=12, c="0.5", marker="x", alpha=0.7, label="soft-only")
        xx = np.linspace(sub["logp"].min(), sub["logp"].max(), 50)
        ax.plot(xx, a_h + b_h * xx, "k-", lw=1.6, label=f"hard fit rms={rms_h:.2f}")
        ax.plot(xx, abl["a"] + abl["b"] * xx, "k--", lw=1.6, label=f"ABL fit (n={abl['n']})")
        ax.invert_yaxis()
        ax.set_xlabel(r"$\log_{10}(P/\mathrm{day})$")
        ax.set_title(family)
        ax.legend(fontsize=7, loc="best")
    axes[0].set_ylabel(r"$M_G$ (mag)")
    fig.suptitle("Pulsator P–L: hard $M_G$ cut vs ABL", y=1.02)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "pl_hard_vs_abl.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    # Summary bars: n gain and rms
    fig, ax = plt.subplots(figsize=(6.8, 4.4))
    fams = list(results)
    x = np.arange(len(fams))
    ax.bar(x - 0.15, [results[f]["n_hard"] for f in fams], width=0.3, label="hard N", color="0.45")
    ax.bar(x + 0.15, [results[f]["n_abl"] for f in fams], width=0.3, label="ABL N", color="C2")
    ax.set_xticks(x)
    ax.set_xticklabels(fams)
    ax.set_ylabel("stars in fit")
    ax.set_title("Sample size: hard cut vs ABL soft floor")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "pl_sample_sizes.png", dpi=160)
    plt.close(fig)

    # Teaching cache is often already poe-truncated (gain≈0). Support if ABL
    # slope diverges from hard M_G OLS or ABL rms on the common set improves.
    gains = [results[f]["n_gain"] for f in fams]
    diverge = []
    for f in fams:
        h_slope, a_slope = results[f]["hard_slope"], results[f]["abl_slope"]
        h_rms, a_rms = results[f]["hard_rms"], results[f]["abl_rms_poe5"]
        slope_shift = np.isfinite(h_slope) and np.isfinite(a_slope) and abs(a_slope - h_slope) >= 0.15
        rms_better = np.isfinite(a_rms) and np.isfinite(h_rms) and a_rms <= h_rms * 0.95
        diverge.append(slope_shift or rms_better)
    verdict = (
        "support"
        if any(diverge) or (max(gains) >= 50)
        else "cut"
    )

    summary = {
        "avenue": "ABL pulsator P–L",
        "device": "cpu",
        "elapsed_s": {"total": round(time.perf_counter() - t0, 3)},
        "n": int(len(sample)),
        "poe_hard": POE_HARD,
        "poe_soft": POE_SOFT,
        "by_family": results,
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"verdict": verdict, "results": {f: {"n_hard": results[f]["n_hard"], "n_abl": results[f]["n_abl"], "gain": results[f]["n_gain"]} for f in fams}}, indent=2))


if __name__ == "__main__":
    main()
