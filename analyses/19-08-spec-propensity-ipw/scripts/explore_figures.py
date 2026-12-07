#!/usr/bin/env python3
"""Clean Spec-flag propensity and IPW Phot-Spec [M/H] residuals."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.gspspec_flags import flags_gspspec_clean
from gaia_common.ml_metrics import plot_reliability
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

SEED = 0
P_CLIP = (0.05, 0.95)


def main() -> None:
    paths = analysis_paths("19-08-spec-propensity-ipw")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    frame = add_absolute_g_mag(
        load_sample(analysis_paths("12-01-ap-rvs-gspspec").sample_parquet_path)
    )
    clean = flags_gspspec_clean(frame["flags_gspspec"]).to_numpy()
    features = np.column_stack(
        [
            pd.to_numeric(frame["phot_g_mean_mag"], errors="coerce"),
            pd.to_numeric(frame["bp_rp"], errors="coerce"),
            pd.to_numeric(frame["absolute_g_mag"], errors="coerce"),
            np.abs(pd.to_numeric(frame["b"], errors="coerce")),
            pd.to_numeric(frame["teff_gspphot"], errors="coerce"),
        ]
    )
    mh_phot = pd.to_numeric(frame["mh_gspphot"], errors="coerce").to_numpy(dtype=float)
    mh_spec = pd.to_numeric(frame["mh_gspspec"], errors="coerce").to_numpy(dtype=float)
    ok = np.isfinite(features).all(1) & np.isfinite(mh_phot) & np.isfinite(mh_spec)
    features, clean, mh_phot, mh_spec = features[ok], clean[ok], mh_phot[ok], mh_spec[ok]
    frame = frame.loc[ok].reset_index(drop=True)
    resid = mh_phot - mh_spec

    t0 = time.perf_counter()
    x_tr, x_te, y_tr, y_te, idx_tr, idx_te = train_test_split(
        features,
        clean.astype(int),
        np.arange(len(clean)),
        test_size=0.3,
        random_state=SEED,
        stratify=clean.astype(int),
    )
    scaler = StandardScaler().fit(x_tr)
    model = LogisticRegression(max_iter=2000, random_state=SEED)
    model.fit(scaler.transform(x_tr), y_tr)
    p_te = model.predict_proba(scaler.transform(x_te))[:, 1]
    p_all = model.predict_proba(scaler.transform(features))[:, 1]
    p_all = np.clip(p_all, P_CLIP[0], P_CLIP[1])
    elapsed = time.perf_counter() - t0

    # Unweighted vs IPW on clean stars only.
    clean_mask = clean
    w = np.where(clean_mask, 1.0 / p_all, 0.0)
    unweighted = float(np.mean(resid[clean_mask]))
    ipw = float(np.average(resid[clean_mask], weights=w[clean_mask]))
    unweighted_med = float(np.median(resid[clean_mask]))
    # Weighted median approximation via sorted cumulative weights.
    order = np.argsort(resid[clean_mask])
    rw = resid[clean_mask][order]
    ww = w[clean_mask][order]
    cdf = np.cumsum(ww) / ww.sum()
    ipw_med = float(rw[np.searchsorted(cdf, 0.5)])

    shift = abs(ipw - unweighted)
    prop_auc = float(roc_auc_score(y_te, p_te))
    # MNAR foil: clean-only residual vs all-star residual.
    all_mean = float(np.mean(resid))
    clean_vs_all = abs(unweighted - all_mean)
    # Structured propensity, IPW shift, or clean≠all → support.
    verdict = "support" if shift > 0.015 or prop_auc > 0.65 or clean_vs_all > 0.05 else "cut"

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), constrained_layout=True)
    plot_reliability(y_te, p_te, ax=axes[0], label="propensity")
    axes[0].legend(frameon=False)
    axes[0].set_title(rf"Clean-flag propensity (AUC={prop_auc:.2f})")

    sc = axes[1].scatter(
        frame["phot_g_mean_mag"],
        np.abs(frame["b"]),
        c=p_all,
        s=6,
        cmap="viridis",
        alpha=0.55,
        vmin=0,
        vmax=1,
    )
    axes[1].set_xlabel(r"$G$")
    axes[1].set_ylabel(r"$|b|$ (deg)")
    axes[1].set_title(r"$\hat{p}(\mathrm{clean})$")
    fig.colorbar(sc, ax=axes[1], fraction=0.046)

    axes[2].hist(resid[clean_mask], bins=40, alpha=0.55, density=True, label="clean unweighted")
    # Reweighted histogram via weight resampling display: show means as lines.
    axes[2].axvline(unweighted, color="C0", ls="-", label=rf"mean={unweighted:+.3f}")
    axes[2].axvline(ipw, color="C1", ls="--", label=rf"IPW mean={ipw:+.3f}")
    axes[2].set_xlabel(r"$[\mathrm{M/H}]_{\mathrm{Phot}}-[\mathrm{M/H}]_{\mathrm{Spec}}$")
    axes[2].set_ylabel("Density")
    axes[2].set_title(rf"Clean $N={int(clean_mask.sum()):,}$")
    axes[2].legend(frameon=False, fontsize=7)
    fig.savefig(paths.img_dir / "propensity_ipw_mh.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.5, 5), constrained_layout=True)
    ax.scatter(
        mh_spec[clean_mask],
        mh_phot[clean_mask],
        s=10,
        c=p_all[clean_mask],
        cmap="viridis",
        alpha=0.7,
    )
    lims = [-2.5, 1.0]
    ax.plot(lims, lims, "k--", lw=1)
    ax.set_xlim(*lims)
    ax.set_ylim(*lims)
    ax.set_xlabel(r"$[\mathrm{M/H}]_{\mathrm{Spec}}$")
    ax.set_ylabel(r"$[\mathrm{M/H}]_{\mathrm{Phot}}$")
    ax.set_title("Clean subset coloured by propensity")
    ax.set_aspect("equal")
    fig.savefig(paths.img_dir / "mh_phot_vs_spec_propensity.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    summary = {
        "avenue": "4.2 Spec propensity + IPW",
        "device": "cpu",
        "elapsed_s": round(elapsed, 3),
        "n": int(len(frame)),
        "n_clean": int(clean_mask.sum()),
        "propensity_auc_holdout": prop_auc,
        "mh_resid_unweighted_mean": unweighted,
        "mh_resid_ipw_mean": ipw,
        "mh_resid_unweighted_median": unweighted_med,
        "mh_resid_ipw_median": ipw_med,
        "ipw_minus_unweighted_mean": float(ipw - unweighted),
        "mh_resid_all_mean": all_mean,
        "clean_minus_all_mean": float(unweighted - all_mean),
        "p_clip": list(P_CLIP),
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
