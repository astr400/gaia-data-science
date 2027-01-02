#!/usr/bin/env python3
"""Composition of the two white dwarf branches: readings R1-R3 in ``plan.md``.

Reads ``branches.parquet`` (``01_branches.py``), ``23-03`` sampled XP spectra and the
published spectral types assembled by ``23-03/scripts/04_error_budget.py``.
"""

from __future__ import annotations

import importlib.util
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots

MIN_LABELS = 20
R1_A_DA, R1_B_NONDA, R2_AUC, R3_FRACTION = 0.85, 0.60, 0.80, 0.5


def load() -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """Branch table with spectral class and Hbeta depth; sampled flux rows in the same order."""
    paths = analysis_paths("23-04-wd-cooling-branches")
    source = analysis_paths("23-03-wd-chromaticity-oddballs")
    spec = importlib.util.spec_from_file_location("budget04", source.scripts_dir / "04_error_budget.py")
    budget = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(budget)
    df = pd.read_parquet(paths.cache_dir / "branches.parquet")
    lab = budget.labelled(source.cache_dir)[["source_id", "sptype"]]
    df = df.merge(lab, on="source_id", how="left")
    s = df["sptype"].fillna("").str.strip()
    uncertain = s.str.contains(":") | s.str.startswith("DX")
    df["cls"] = np.select([s.eq(""), uncertain, s.str.startswith("DA"), s.str.match(r"D[BCQZ]")],
                          ["untyped", "left_out", "DA", "nonDA"], "left_out")
    z = np.load(source.cache_dir / "xp_sampled.npz")
    rows = pd.Index(z["source_id"]).get_indexer(df["source_id"])
    assert (rows >= 0).all()
    wave, flux = z["wave"], z["flux"][rows]

    def band(lo: float, hi: float) -> np.ndarray:
        return np.nanmean(flux[:, (wave >= lo) & (wave <= hi)], axis=1)

    cont = band(440, 455) + (band(520, 540) - band(440, 455)) * (486.0 - 447.5) / (530.0 - 447.5)
    df["hbeta"] = np.where(cont > 0, 1 - band(474, 498) / cont, np.nan)
    return df, wave, flux


def matched_difference(a: pd.DataFrame, b: pd.DataFrame) -> float:
    """Median Hbeta(a) - median Hbeta(b) per color bin, weighted by min(n_a, n_b)."""
    num = den = 0.0
    for i in sorted(set(a["color_bin"]) & set(b["color_bin"])):
        x, y = a.loc[a["color_bin"] == i, "hbeta"], b.loc[b["color_bin"] == i, "hbeta"]
        n = min(x.count(), y.count())
        if n:
            num, den = num + n * (x.median() - y.median()), den + n
    return float(num / den) if den else float("nan")


def composition(sub: pd.DataFrame) -> dict:
    a = sub[(sub["branch"] == "A") & sub["cls"].isin(["DA", "nonDA"])]
    b = sub[(sub["branch"] == "B") & sub["cls"].isin(["DA", "nonDA"])]
    return {"n_a": len(a), "n_b": len(b), "da_fraction_a": float((a["cls"] == "DA").mean()) if len(a) else None,
            "nonda_fraction_b": float((b["cls"] == "nonDA").mean()) if len(b) else None}


def main() -> None:
    paths = analysis_paths("23-04-wd-cooling-branches")
    df, _, _ = load()
    ab = df[df["branch"].isin(["A", "B"])]
    out = {"n_assigned": ab["branch"].value_counts().to_dict(), "class_counts": ab["cls"].value_counts().to_dict()}

    r1 = composition(ab)
    enough = min(r1["n_a"], r1["n_b"]) >= MIN_LABELS
    r1["verdict"] = "not established" if not enough else (
        "support" if r1["da_fraction_a"] >= R1_A_DA and r1["nonda_fraction_b"] >= R1_B_NONDA else "cut")
    r1["per_bin"] = {int(i): composition(g) for i, g in ab.groupby("color_bin")}
    out["R1"] = r1

    good = ab[ab["hygiene_pass"] & (ab["snr_tier"] == "A") & ab["hbeta"].notna()]
    typed = good[good["cls"].isin(["DA", "nonDA"])]
    counts = typed["cls"].value_counts()
    enough = counts.get("DA", 0) >= MIN_LABELS and counts.get("nonDA", 0) >= MIN_LABELS
    auc = float(roc_auc_score(typed["cls"] == "DA", typed["hbeta"])) if enough else None
    r2 = {"n": counts.to_dict(), "auc": auc,
          "verdict": "not established" if not enough else ("support" if auc >= R2_AUC else "cut"),
          "per_bin_auc": {int(i): float(roc_auc_score(g["cls"] == "DA", g["hbeta"]))
                          for i, g in typed.groupby("color_bin") if g["cls"].nunique() == 2}}
    out["R2"] = r2

    if r2["verdict"] == "support":
        un = good[good["cls"] == "untyped"]
        diff_ab = matched_difference(un[un["branch"] == "A"], un[un["branch"] == "B"])
        diff_lab = matched_difference(typed[typed["cls"] == "DA"], typed[typed["cls"] == "nonDA"])
        out["R3"] = {"n": un["branch"].value_counts().to_dict(), "hbeta_a_minus_b": diff_ab,
                     "hbeta_da_minus_nonda": diff_lab, "ratio": diff_ab / diff_lab,
                     "verdict": "support" if diff_ab >= R3_FRACTION * diff_lab else "cut"}
    else:
        out["R3"] = {"verdict": "skipped (R2)"}
    (paths.img_dir / "composition.json").write_text(json.dumps(out, indent=2) + "\n")

    configure_plots()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    for ax, title, groups, key in [(axes[0], "Published types", ["DA", "nonDA"], "cls"),
                                   (axes[1], "Untyped, by branch", ["A", "B"], "branch")]:
        data = typed if key == "cls" else good[good["cls"] == "untyped"]
        for name in groups:
            g = data[data[key] == name]
            ax.scatter(g["bp_rp"], g["hbeta"], s=4, alpha=0.6, label=f"{name} (N={len(g):,})")
        ax.set_title(title)
        ax.set_xlabel("BP − RP (mag)")
        ax.legend()
    axes[0].set_ylabel("Hβ depth from XP")
    axes[0].set_ylim(-0.15, 0.35)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "hbeta_by_branch.png", dpi=150)
    plt.close(fig)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
