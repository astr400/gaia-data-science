#!/usr/bin/env python3
"""[Mg/Fe] = 0.15 cut versus a two-component mixture; nickel is the control."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler

from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

MG_CUT = 0.15


def _finite_pair(frame: pd.DataFrame, y_col: str) -> pd.DataFrame:
    out = frame[["mh_gspspec", y_col]].apply(pd.to_numeric, errors="coerce")
    return out.dropna()


def _high_mask(values: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Map mixture labels so the component with higher mean y is True."""
    means = {}
    for label in np.unique(values):
        means[int(label)] = float(np.mean(y[values == label]))
    high = max(means, key=means.get)
    return values == high


def _fit_mixture(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, float]:
    raw = np.column_stack([x, y])
    t0 = time.perf_counter()
    scaled = StandardScaler().fit_transform(raw)
    model = GaussianMixture(
        n_components=2,
        covariance_type="full",
        random_state=0,
        n_init=5,
    )
    labels = model.fit_predict(scaled)
    return labels, time.perf_counter() - t0


def main() -> None:
    paths = analysis_paths("18-02-abundance-mixture")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    paths.cache_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    parent = analysis_paths("17-01-ap-chem-multi-element")
    frame = load_sample(parent.sample_parquet_path)

    mg = _finite_pair(frame, "mgfe_gspspec")
    ni = _finite_pair(frame, "nife_gspspec")
    mg_labels, mg_elapsed = _fit_mixture(
        mg["mh_gspspec"].to_numpy(dtype=float),
        mg["mgfe_gspspec"].to_numpy(dtype=float),
    )
    ni_labels, ni_elapsed = _fit_mixture(
        ni["mh_gspspec"].to_numpy(dtype=float),
        ni["nife_gspspec"].to_numpy(dtype=float),
    )
    mg_y = mg["mgfe_gspspec"].to_numpy(dtype=float)
    ni_y = ni["nife_gspspec"].to_numpy(dtype=float)
    mg_high = _high_mask(mg_labels, mg_y)
    ni_high = _high_mask(ni_labels, ni_y)
    cut_high = mg_y >= MG_CUT

    n = int(len(mg))
    n_disagree = int(np.sum(mg_high != cut_high))
    disagree_frac = n_disagree / n
    mg_agree = 1.0 - disagree_frac

    # Nickel labels live on the nickel-finite rows. Score them against the Mg cut
    # on the intersection so the control uses the same stars.
    both = mg.merge(ni[["nife_gspspec"]], left_index=True, right_index=True)
    both_index = both.index
    mg_on_both = pd.Series(mg_high, index=mg.index).loc[both_index].to_numpy()
    cut_on_both = (both["mgfe_gspspec"].to_numpy(dtype=float) >= MG_CUT)
    ni_on_both = pd.Series(ni_high, index=ni.index).loc[both_index].to_numpy()
    ni_agrees_with_cut = float(np.mean(ni_on_both == cut_on_both))
    mg_agrees_on_both = float(np.mean(mg_on_both == cut_on_both))

    redraws_cut = disagree_frac < 0.05
    nickel_as_clean = ni_agrees_with_cut >= mg_agrees_on_both - 0.05
    verdict = "cut" if redraws_cut or nickel_as_clean else "support"

    summary = {
        "device": "cpu",
        "elapsed_s": {"mg_mixture": round(mg_elapsed, 3), "ni_mixture": round(ni_elapsed, 3)},
        "mg_cut_dex": MG_CUT,
        "n_mg": n,
        "n_ni": int(len(ni)),
        "n_disagree_mg": n_disagree,
        "mg_mixture_agrees_with_cut": round(mg_agree, 4),
        "ni_mixture_agrees_with_mg_cut": round(ni_agrees_with_cut, 4),
        "verdict": verdict,
        "cut_reason": (
            "mixture redraws the 0.15 cut"
            if redraws_cut
            else "nickel separates as cleanly as magnesium"
            if nickel_as_clean
            else ""
        ),
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    fig, axes = plt.subplots(1, 2, figsize=(11.2, 5.2), sharex=True)
    _panel(
        axes[0],
        mg["mh_gspspec"].to_numpy(dtype=float),
        mg_y,
        mg_high,
        ylabel=r"$[\mathrm{Mg/Fe}]$ (dex)",
        title=r"Magnesium mixture",
        show_cut=True,
    )
    _panel(
        axes[1],
        ni["mh_gspspec"].to_numpy(dtype=float),
        ni_y,
        ni_high,
        ylabel=r"$[\mathrm{Ni/Fe}]$ (dex)",
        title=r"Nickel control",
        show_cut=False,
    )
    fig.tight_layout()
    fig.savefig(paths.img_dir / "mixture_mg_vs_ni.png", dpi=160)
    plt.close(fig)
    print(json.dumps(summary, indent=2))


def _panel(ax, mh, y, high, *, ylabel, title, show_cut: bool) -> None:
    ax.scatter(mh[~high], y[~high], s=8, c="C0", alpha=0.45, linewidths=0, label="low component")
    ax.scatter(mh[high], y[high], s=8, c="C3", alpha=0.55, linewidths=0, label="high component")
    if show_cut:
        ax.axhline(MG_CUT, color="k", ls="--", lw=1.1, label=r"$[\mathrm{Mg/Fe}]=0.15$")
    ax.set_xlabel(r"$[\mathrm{M/H}]$ (dex)")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(loc="best", fontsize=8, frameon=False)


if __name__ == "__main__":
    main()
