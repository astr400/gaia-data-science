#!/usr/bin/env python3
"""Compare the gap with Jao et al. 2018 (arXiv:1806.07792), Table 1, using their method.

Run after the readings; a comparison, not a new test. Per color bin: Gaussian fit to the
M_G histogram (0.051 mag bins, 9-11), then the bin with the largest fractional decrement.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

from gaia_common.paths import analysis_paths

# (color lo, color hi, M_G of largest decrement, percent, 0-100 pc). The paper prints the
# fifth bin as 2.50-2.60; 2.50-2.55 is what the sequence of bins implies.
JAO = [(2.30, 2.35, 10.04, 19), (2.35, 2.40, 10.09, 24), (2.40, 2.45, 10.14, 28), (2.45, 2.50, 10.19, 23),
       (2.50, 2.55, 10.24, 22), (2.55, 2.60, 10.24, 14), (2.60, 2.65, 10.29, 7), (2.65, 2.70, 10.34, 12)]
EDGES = np.arange(9.0, 11.001, 0.051)
MID = (EDGES[:-1] + EDGES[1:]) / 2


def gauss(x, a, mu, s):
    return a * np.exp(-0.5 * ((x - mu) / s) ** 2)


def main() -> None:
    paths = analysis_paths("24-01-mdwarf-gap")
    d = pd.read_parquet(analysis_paths("03-volume-limited-cmd").cache_dir / "gaia_source_sample.parquet")
    d = d[(d["parallax_over_error"] >= 20) & (d["ruwe"] < 1.4)]
    fit = json.loads((paths.img_dir / "summary.json").read_text())["best"]
    rows = []
    for lo, hi, mg_jao, pct in JAO:
        m = d.loc[(d["bp_rp"] >= lo) & (d["bp_rp"] < hi), "absolute_g_mag"].to_numpy()
        n = np.histogram(m, EDGES)[0]
        p, _ = curve_fit(gauss, MID, n, p0=[n.max(), 10.2, 0.6])
        frac = 1 - n / gauss(MID, *p)
        window = (MID > 9.9) & (MID < 10.5)
        k = np.flatnonzero(window)[frac[window].argmax()]
        centre = (lo + hi) / 2
        rows.append({"bp_rp": round(centre, 3), "n": int(len(m)), "jao_mg": mg_jao, "ours_mg": round(float(MID[k]), 3),
                     "strip_mg": round(fit["m0"] + fit["slope"] * (centre - 2.4), 3), "jao_percent": pct,
                     "ours_percent": round(float(100 * frac[k]), 1)})
    t = pd.DataFrame(rows)
    slope, at24 = np.polyfit(t["bp_rp"] - 2.4, t["jao_mg"], 1)
    out = {"jao_line": {"slope": float(slope), "m0": float(at24)}, "our_strip": {"slope": fit["slope"], "m0": fit["m0"]},
           "median_strip_minus_jao": float((t["strip_mg"] - t["jao_mg"]).median()),
           "median_bin_minus_jao": float((t["ours_mg"] - t["jao_mg"]).median()), "bins": rows}
    (paths.img_dir / "compare_jao.json").write_text(json.dumps(out, indent=2) + "\n")
    print(t.to_string(index=False))
    print({k: v for k, v in out.items() if k != "bins"})


if __name__ == "__main__":
    main()
