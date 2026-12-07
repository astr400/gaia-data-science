#!/usr/bin/env python3
"""Complete-case vs median-imputed RUWE on NSS solution types (MNAR foil)."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots

SEED = 0
RUWE_CUT = 1.4


def main() -> None:
    paths = analysis_paths("19-12-nss-mnar-tabular")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    parent = analysis_paths("16-01-nss-solution-census")
    frame = add_absolute_g_mag(pd.read_parquet(parent.cache_dir / "nss_all_types.parquet"))
    types = sorted(frame["solution_type"].dropna().unique())
    ruwe = pd.to_numeric(frame["ruwe"], errors="coerce")
    missing = ruwe.isna().to_numpy()
    miss_by_type = {
        t: float(ruwe[frame["solution_type"] == t].isna().mean()) for t in types
    }

    t0 = time.perf_counter()
    # Complete-case RUWE>1.4 fraction by type.
    complete = frame.loc[~missing].copy()
    frac_complete = {
        t: float((pd.to_numeric(complete.loc[complete["solution_type"] == t, "ruwe"], errors="coerce") > RUWE_CUT).mean())
        if (complete["solution_type"] == t).any()
        else float("nan")
        for t in types
    }

    # Median impute (global median of observed RUWE) — fabricates values for Orbital etc.
    med = float(ruwe.dropna().median())
    imputed = ruwe.fillna(med)
    frame_imp = frame.copy()
    frame_imp["ruwe_imputed"] = imputed
    frac_imputed = {
        t: float((imputed[frame["solution_type"] == t] > RUWE_CUT).mean()) for t in types
    }

    # Classifier: predict solution_type from (bp_rp, MG, log period, ruwe)
    period = pd.to_numeric(frame["period"], errors="coerce").to_numpy(dtype=float)
    logp = np.where(np.isfinite(period) & (period > 0), np.log10(period), 0.0)
    x_base = np.column_stack(
        [
            pd.to_numeric(frame["bp_rp"], errors="coerce"),
            pd.to_numeric(frame["absolute_g_mag"], errors="coerce"),
            logp,
        ]
    )
    y = frame["solution_type"].astype(str).to_numpy()
    ok = np.isfinite(x_base).all(1) & np.isin(y, types)

    # Complete-case model (has RUWE)
    cc = ok & ~missing
    x_cc = np.column_stack([x_base[cc], ruwe.to_numpy(dtype=float)[cc]])
    y_cc = y[cc]
    # Imputed model on all ok rows
    x_imp = np.column_stack([x_base[ok], imputed.to_numpy(dtype=float)[ok]])
    y_imp = y[ok]

    def train_acc(x, labels):
        xtr, xte, ytr, yte = train_test_split(
            x, labels, test_size=0.3, random_state=SEED, stratify=labels
        )
        scaler = StandardScaler().fit(xtr)
        model = LogisticRegression(max_iter=1000, random_state=SEED)
        model.fit(scaler.transform(xtr), ytr)
        pred = model.predict(scaler.transform(xte))
        # Coefficient on RUWE feature (last column) — magnitude of reliance.
        # Multiclass: mean abs coef on last feature.
        ruwe_coef = float(np.mean(np.abs(model.coef_[:, -1])))
        return float(accuracy_score(yte, pred)), ruwe_coef, len(ytr), len(yte)

    acc_cc, coef_cc, ntr_cc, nte_cc = train_acc(x_cc, y_cc)
    acc_imp, coef_imp, ntr_imp, nte_imp = train_acc(x_imp, y_imp)
    elapsed = time.perf_counter() - t0

    # Biggest fabricated change among high-missing types.
    high_miss = [t for t in types if miss_by_type[t] > 0.5]
    fabricated_shift = max(
        (abs(frac_imputed[t] - (frac_complete[t] if np.isfinite(frac_complete[t]) else 0.0)) for t in high_miss),
        default=0.0,
    )
    # Orbital complete-case N may be tiny — also flag if imputed gives a confident fraction on near-empty RUWE.
    orbital_miss = miss_by_type.get("Orbital", 0.0)
    verdict = (
        "support"
        if fabricated_shift > 0.05 or (orbital_miss > 0.9 and abs(frac_imputed.get("Orbital", 0) - 0.5) > 0.1)
        else "cut"
    )

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), constrained_layout=True)
    xpos = np.arange(len(types))
    axes[0].bar(xpos - 0.2, [miss_by_type[t] for t in types], 0.4, label="RUWE missing")
    axes[0].set_xticks(xpos)
    axes[0].set_xticklabels(types, rotation=30, ha="right", fontsize=7)
    axes[0].set_ylabel("Fraction")
    axes[0].set_title("RUWE missingness by solution_type")
    axes[0].set_ylim(0, 1.05)

    axes[1].bar(xpos - 0.2, [frac_complete[t] if np.isfinite(frac_complete[t]) else 0 for t in types], 0.4, label="complete-case")
    axes[1].bar(xpos + 0.2, [frac_imputed[t] for t in types], 0.4, label="median-imputed")
    axes[1].set_xticks(xpos)
    axes[1].set_xticklabels(types, rotation=30, ha="right", fontsize=7)
    axes[1].set_ylabel(rf"Fraction RUWE$>{RUWE_CUT}$")
    axes[1].set_title("Fabricated RUWE fractions")
    axes[1].legend(fontsize=7, frameon=False)

    axes[2].bar(["complete-case", "imputed"], [acc_cc, acc_imp], color=["C0", "C1"])
    axes[2].set_ylabel("Holdout accuracy")
    axes[2].set_title(rf"Type classifier (RUWE coef {coef_cc:.2f} vs {coef_imp:.2f})")
    fig.savefig(paths.img_dir / "nss_ruwe_mnar.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # Sky / CMD of imputed Orbital stars that were missing RUWE.
    orbital_miss_mask = (frame["solution_type"] == "Orbital") & missing
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), constrained_layout=True)
    axes[0].scatter(frame["bp_rp"], frame["absolute_g_mag"], s=3, c="0.85", alpha=0.2, rasterized=True)
    axes[0].scatter(
        frame.loc[orbital_miss_mask, "bp_rp"],
        frame.loc[orbital_miss_mask, "absolute_g_mag"],
        s=8,
        c="C3",
        alpha=0.6,
        label=rf"Orbital missing RUWE ($N={int(orbital_miss_mask.sum()):,}$)",
    )
    axes[0].set_xlim(-0.5, 3.5)
    axes[0].set_ylim(10, -2)
    axes[0].set_xlabel(r"$BP-RP$")
    axes[0].set_ylabel(r"$M_G$")
    axes[0].set_title("Where RUWE is absent")
    axes[0].legend(fontsize=7, frameon=False)
    axes[1].hist(ruwe.dropna(), bins=40, alpha=0.6, density=True, label="observed RUWE")
    axes[1].axvline(med, color="C1", ls="--", label=rf"impute median={med:.2f}")
    axes[1].set_xlabel("RUWE")
    axes[1].set_ylabel("Density")
    axes[1].set_title("Imputation value vs observed")
    axes[1].legend(fontsize=7, frameon=False)
    fig.savefig(paths.img_dir / "nss_missing_ruwe_cmd.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    summary = {
        "avenue": "5.3 NSS MNAR tabular",
        "device": "cpu",
        "elapsed_s": round(elapsed, 3),
        "n": int(len(frame)),
        "n_complete_ruwe": int((~missing).sum()),
        "ruwe_missing_by_type": miss_by_type,
        "ruwe_gt_cut_complete": frac_complete,
        "ruwe_gt_cut_imputed": frac_imputed,
        "impute_median": med,
        "max_fabricated_shift_high_miss": float(fabricated_shift),
        "classifier_acc_complete": acc_cc,
        "classifier_acc_imputed": acc_imp,
        "ruwe_coef_complete": coef_cc,
        "ruwe_coef_imputed": coef_imp,
        "n_train_complete": ntr_cc,
        "n_train_imputed": ntr_imp,
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
