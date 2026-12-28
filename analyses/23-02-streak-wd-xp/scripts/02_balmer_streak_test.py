#!/usr/bin/env python3
"""Does Balmer-line strength explain which hot white dwarfs GSP-Phot sends into the streak?

Reads ``xp_features.parquet`` (written by ``01_xp_figures.py``). Fits logistic models of
streak membership among hot WDs (``streak_wd`` + ``hot_wd``, BP−RP < 0.7), all with G and
G^2, and asks (criteria stated in ``plan.md`` before the run):

- Q1: does Hβ depth add to (G + colour bins)? LR test + bootstrap interval on its coefficient.
- Q2: does Hβ remove the colour dependence? Spread of colour-bin log-odds with vs without Hβ.

Sensitivity: S/N > 5, and Hα in place of Hβ. Writes ``img/balmer_streak_test.png`` and
``img/summary_balmer_test.json``.
"""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import chi2
from sklearn.linear_model import LogisticRegression

from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots

ANALYSIS_ID = "23-02-streak-wd-xp"
EDGES = [-np.inf, -0.30, -0.15, 0.0, 0.15, 0.30, 0.45, 0.70]  # BP−RP bins (plan.md)
SNR_MIN = 5.0
N_BOOT = 400
SEED = 20261222


def design(d: pd.DataFrame, colour: bool, line: str | None) -> np.ndarray:
    g = d["phot_g_mean_mag"].to_numpy() - 19.0
    cols = [g, g**2]
    if colour:
        b = pd.cut(d["bp_rp"], EDGES, labels=False).to_numpy()
        cols += [(b == k).astype(float) for k in range(1, len(EDGES) - 1)]  # bin 0 = reference
    if line:
        cols.append(d[f"depth_{line}"].to_numpy())
    return np.column_stack(cols)


def fit(x: np.ndarray, y: np.ndarray) -> tuple[LogisticRegression, float]:
    m = LogisticRegression(penalty=None, max_iter=5000).fit(x, y)
    p = np.clip(m.predict_proba(x)[:, 1], 1e-12, 1 - 1e-12)
    return m, float(np.sum(y * np.log(p) + (1 - y) * np.log(1 - p)))


def colour_logodds(m: LogisticRegression, line: bool) -> np.ndarray:
    """Log-odds of each colour bin relative to the bluest bin (which is 0)."""
    c = m.coef_[0][2 : 2 + len(EDGES) - 2]
    return np.concatenate([[0.0], c])


def run(d: pd.DataFrame, line: str, rng: np.random.Generator, boot: bool) -> dict:
    y = (d["group"] == "streak_wd").to_numpy().astype(int)
    m_c, ll_c = fit(design(d, True, None), y)
    m_h, ll_h = fit(design(d, False, line), y)
    m_ch, ll_ch = fit(design(d, True, line), y)
    k_col = len(EDGES) - 2
    lo_c, lo_ch = colour_logodds(m_c, False), colour_logodds(m_ch, True)
    spread_c, spread_ch = float(np.ptp(lo_c)), float(np.ptp(lo_ch))
    out = {
        "n": int(len(d)),
        "n_streak": int(y.sum()),
        "line_coef_per_0p1_depth": round(float(m_ch.coef_[0][-1]) * 0.1, 3),
        "q1_lr_stat": round(2 * (ll_ch - ll_c), 2),
        "q1_p": float(chi2.sf(2 * (ll_ch - ll_c), 1)),
        "q2_colour_spread_without_line": round(spread_c, 3),
        "q2_colour_spread_with_line": round(spread_ch, 3),
        "q2_spread_shrink": round(1 - spread_ch / spread_c, 3) if spread_c > 0 else None,
        "q2_lr_colour_given_line_stat": round(2 * (ll_ch - ll_h), 2),
        "q2_lr_colour_given_line_p": float(chi2.sf(2 * (ll_ch - ll_h), k_col)),
        "colour_logodds_without_line": [round(float(v), 3) for v in lo_c],
        "colour_logodds_with_line": [round(float(v), 3) for v in lo_ch],
    }
    if boot:
        coefs, shrinks, lo_c_b, lo_ch_b = [], [], [], []
        for _ in range(N_BOOT):
            i = rng.integers(0, len(d), len(d))
            db, yb = d.iloc[i], y[i]
            mc, _ = fit(design(db, True, None), yb)
            mch, _ = fit(design(db, True, line), yb)
            a, b = colour_logodds(mc, False), colour_logodds(mch, True)
            coefs.append(mch.coef_[0][-1] * 0.1)
            shrinks.append(1 - np.ptp(b) / np.ptp(a))
            lo_c_b.append(a)
            lo_ch_b.append(b)
        out["line_coef_ci95"] = [round(float(v), 3) for v in np.percentile(coefs, [2.5, 97.5])]
        out["q2_spread_shrink_ci95"] = [round(float(v), 3) for v in np.percentile(shrinks, [2.5, 97.5])]
        out["_lo_c_band"] = np.percentile(lo_c_b, [16, 84], axis=0)
        out["_lo_ch_band"] = np.percentile(lo_ch_b, [16, 84], axis=0)
    q1 = out["q1_p"] < 0.01 and out["line_coef_per_0p1_depth"] > 0 and (
        not boot or out["line_coef_ci95"][0] > 0)
    s = out["q2_spread_shrink"]
    out["verdict_q1"] = "support" if q1 else "no support"
    out["verdict_q2"] = "explains" if s is not None and s >= 0.5 else (
        "partly" if s is not None and s >= 0.2 else "no")
    return out


def main() -> None:
    paths = analysis_paths(ANALYSIS_ID)
    out = paths.img_dir
    configure_plots()
    rng = np.random.default_rng(SEED)

    f = pd.read_parquet(paths.cache_dir / "xp_features.parquet")
    d = f[f["group"].isin(["streak_wd", "hot_wd"]) & (f["bp_rp"] < 0.7)]
    d = d.dropna(subset=["bp_rp", "phot_g_mean_mag", "depth_Hbeta", "depth_Halpha"]).reset_index(drop=True)
    hi = d[d["snr"] > SNR_MIN].reset_index(drop=True)

    res = {
        "main_Hbeta": run(d, "Hbeta", rng, boot=True),
        "snr_gt_5_Hbeta": run(hi, "Hbeta", rng, boot=True),
        "main_Halpha": run(d, "Halpha", rng, boot=False),
    }

    # Figure: (a) streak fraction vs Hβ depth in three colour ranges;
    # (b) colour-bin log-odds with and without Hβ; (c) Hβ depth vs colour per group.
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))
    ax = axes[0]
    dbins = [-np.inf, 0.0, 0.1, 0.2, 0.3, 0.4, np.inf]
    dmid = [-0.05, 0.05, 0.15, 0.25, 0.35, 0.45]
    for (a, b), c in zip(((-np.inf, 0.0), (0.0, 0.3), (0.3, 0.7)), ("#257de0", "#f47230", "#6a4ce2")):
        s = d[(d["bp_rp"] >= a) & (d["bp_rp"] < b)]
        k = pd.cut(s["depth_Hbeta"], dbins, labels=False)
        frac = s.groupby(k)["group"].apply(lambda v: (v == "streak_wd").mean())
        n = s.groupby(k).size()
        keep = n >= 8
        x = np.array(dmid)[frac.index[keep].astype(int)]
        ax.plot(x, frac[keep], "o-", color=c, ms=6,
                label=f"BP−RP {'<' if a == -np.inf else f'{a:.1f}–'}{b:.1f}  (N={len(s)})")
    ax.set_xlabel(r"H$\beta$ depth (binned; ends open)")
    ax.set_ylabel("fraction in Kiel streak")
    ax.set_ylim(0, 1)
    ax.set_title(r"(a) Streak fraction vs H$\beta$ depth")
    ax.legend(frameon=False, fontsize=8)

    ax = axes[1]
    r = res["main_Hbeta"]
    labels = ["<−0.30", "−0.30", "−0.15", "0.00", "0.15", "0.30", "0.45"]
    xs = np.arange(len(labels))
    for key, band, c, lab, off in (("colour_logodds_without_line", "_lo_c_band", "0.35", "G + colour", -0.1),
                                   ("colour_logodds_with_line", "_lo_ch_band", "#f47230", r"G + colour + H$\beta$", 0.1)):
        v = np.array(r[key])
        lo, hi_ = r[band]
        ax.errorbar(xs + off, v, yerr=[v - lo, hi_ - v], fmt="o", color=c, capsize=2, ms=6, label=lab)
    ax.axhline(0, color="0.5", lw=0.6)
    ax.set_xticks(xs, labels)
    ax.set_xlabel("BP−RP bin (lower edge)")
    ax.set_ylabel("log-odds of streak vs bluest bin")
    ax.set_title(f"(b) Colour effect, with/without Hβ  (shrink {r['q2_spread_shrink']:.0%})")
    ax.legend(frameon=False, fontsize=8)

    ax = axes[2]
    b = pd.cut(d["bp_rp"], EDGES, labels=False)
    for g, c, lab in (("streak_wd", "#f47230", "in streak"), ("hot_wd", "#257de0", "outside streak")):
        s = d[d["group"] == g]
        med = s.groupby(b[s.index])["depth_Hbeta"].median()
        n = s.groupby(b[s.index]).size()
        keep = n >= 5
        ax.plot(med.index[keep], med[keep], "o-", color=c, ms=6, label=lab)
    ax.set_xticks(xs, labels)
    ax.set_xlabel("BP−RP bin (lower edge)")
    ax.set_ylabel(r"median H$\beta$ depth")
    ax.set_title(r"(c) H$\beta$ depth vs colour")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "balmer_streak_test.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    for v in res.values():
        for k in [k for k in v if k.startswith("_")]:
            v.pop(k)
    res["partial_download"] = bool(not (paths.cache_dir / "xp_coefficients.parquet").is_file())
    res["n_spectra_total"] = int(len(f))
    (out / "summary_balmer_test.json").write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
