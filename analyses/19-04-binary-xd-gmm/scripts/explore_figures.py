#!/usr/bin/env python3
"""RUWE + ridge binary proxy versus 2-component GMM on CMD residuals."""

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

from gaia_common.clustering import cmd_ridge_track, interpolate_ridge_mg
from gaia_common.cmd import add_absolute_g_mag
from gaia_common.ml_device import resolve_device
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

SEED = 0
RUWE_CUT = 1.4
BINARY_OFFSET = 0.75
SOFT_THRESHOLD = 0.5


def _torch_em_soft(
    x: np.ndarray,
    device: str,
    *,
    n_iter: int = 40,
) -> np.ndarray | None:
    """Two-component diagonal GMM EM on CUDA; returns P(bright component)."""
    try:
        import torch
    except ImportError:
        return None
    torch.manual_seed(SEED)
    xt = torch.as_tensor(x, dtype=torch.float32, device=device)
    n, d = xt.shape
    # Init means at 25/75 percentiles along delta_mg (feature 0).
    q = torch.quantile(xt[:, 0], torch.tensor([0.25, 0.75], device=device))
    means = torch.stack([xt[xt[:, 0] <= q[0]].mean(0), xt[xt[:, 0] >= q[1]].mean(0)])
    vars_ = torch.ones(2, d, device=device)
    pi = torch.full((2,), 0.5, device=device)
    for _ in range(n_iter):
        # log N(x|mu, diag var)
        log_prob = []
        for k in range(2):
            diff = xt - means[k]
            lp = -0.5 * (
                torch.sum(diff * diff / vars_[k], dim=1)
                + torch.sum(torch.log(vars_[k]))
                + d * np.log(2 * np.pi)
            )
            log_prob.append(lp + torch.log(pi[k]))
        log_resp = torch.stack(log_prob, dim=1)
        log_norm = torch.logsumexp(log_resp, dim=1, keepdim=True)
        resp = torch.exp(log_resp - log_norm)
        nk = resp.sum(dim=0).clamp_min(1.0)
        pi = nk / n
        means = (resp.T @ xt) / nk[:, None]
        for k in range(2):
            diff = xt - means[k]
            vars_[k] = (resp[:, k : k + 1] * diff * diff).sum(0) / nk[k]
            vars_[k] = vars_[k].clamp_min(1e-4)
    # Bright component = higher mean delta_mg (feature 0).
    bright = int(torch.argmax(means[:, 0]).item())
    return resp[:, bright].detach().cpu().numpy()


def main() -> None:
    paths = analysis_paths("19-04-binary-xd-gmm")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    sample = add_absolute_g_mag(
        load_sample(analysis_paths("01-poc-hr-diagram").sample_parquet_path)
    )
    sample = sample.dropna(subset=["bp_rp", "absolute_g_mag", "ruwe"]).copy()

    ridge = cmd_ridge_track(sample["bp_rp"], sample["absolute_g_mag"], prefer="faint")
    ridge_mg = interpolate_ridge_mg(ridge, sample["bp_rp"])
    delta = ridge_mg - sample["absolute_g_mag"].to_numpy(dtype=float)
    ok = np.isfinite(delta)
    sample = sample.loc[ok].reset_index(drop=True)
    delta = delta[ok]
    ruwe = pd.to_numeric(sample["ruwe"], errors="coerce").to_numpy(dtype=float)
    hard = (ruwe > RUWE_CUT) | (delta >= BINARY_OFFSET)

    features = np.column_stack(
        [delta, pd.to_numeric(sample["bp_rp"], errors="coerce").to_numpy(dtype=float)]
    )
    finite = np.isfinite(features).all(axis=1)
    sample = sample.loc[finite].reset_index(drop=True)
    features = features[finite]
    hard = hard[finite]
    delta = delta[finite]

    t0 = time.perf_counter()
    scaler = StandardScaler().fit(features)
    xs = scaler.transform(features)
    gmm = GaussianMixture(n_components=2, covariance_type="full", random_state=SEED)
    gmm.fit(xs)
    soft = gmm.predict_proba(xs)
    bright_k = int(np.argmax(gmm.means_[:, 0]))  # higher standardized delta_mg
    gmm_prob = soft[:, bright_k]
    gmm_label = gmm_prob >= SOFT_THRESHOLD
    sklearn_s = time.perf_counter() - t0

    device, device_note = resolve_device()
    torch_prob = None
    torch_s = 0.0
    if device == "cuda":
        t1 = time.perf_counter()
        torch_prob = _torch_em_soft(xs, device)
        torch_s = time.perf_counter() - t1

    disagree = hard != gmm_label
    agree_frac = float((~disagree).mean())
    # Soft scores that disagree with hard cut on a substantial fraction → support.
    verdict = "support" if (1.0 - agree_frac) > 0.05 else "cut"

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.8), constrained_layout=True)
    plot_cmd(sample["bp_rp"], sample["absolute_g_mag"], ax=axes[0], gridsize=70, title="Field parent", mincnt=2)
    axes[0].plot(ridge.colour, ridge.absolute_g_mag, "w-", lw=1.5, label="MS ridge")
    axes[0].plot(ridge.colour, ridge.absolute_g_mag - BINARY_OFFSET, "w--", lw=1, label="binary offset")
    axes[0].legend(loc="lower left", fontsize=7, frameon=False)

    axes[1].scatter(
        sample.loc[~hard, "bp_rp"],
        sample.loc[~hard, "absolute_g_mag"],
        s=1,
        c="0.7",
        alpha=0.15,
        rasterized=True,
    )
    axes[1].scatter(
        sample.loc[hard, "bp_rp"],
        sample.loc[hard, "absolute_g_mag"],
        s=2,
        c="C1",
        alpha=0.35,
        rasterized=True,
        label=rf"hard ($N={int(hard.sum()):,}$)",
    )
    axes[1].set_xlim(-0.5, 3.5)
    axes[1].set_ylim(14, -2)
    axes[1].set_xlabel(r"$BP-RP$")
    axes[1].set_ylabel(r"$M_G$")
    axes[1].set_title("Hard RUWE or ridge proxy")
    axes[1].legend(loc="lower left", fontsize=7, frameon=False)

    sc = axes[2].scatter(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        c=gmm_prob,
        s=1,
        cmap="magma",
        alpha=0.35,
        rasterized=True,
        vmin=0,
        vmax=1,
    )
    axes[2].set_xlim(-0.5, 3.5)
    axes[2].set_ylim(14, -2)
    axes[2].set_xlabel(r"$BP-RP$")
    axes[2].set_ylabel(r"$M_G$")
    axes[2].set_title("GMM soft $P$(bright)")
    fig.colorbar(sc, ax=axes[2], fraction=0.046, label=r"$P$")
    fig.savefig(paths.img_dir / "cmd_hard_vs_gmm.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4.5), constrained_layout=True)
    ax.hist(gmm_prob[~hard], bins=40, alpha=0.55, density=True, label="hard=False")
    ax.hist(gmm_prob[hard], bins=40, alpha=0.55, density=True, label="hard=True")
    ax.axvline(SOFT_THRESHOLD, color="k", ls="--", lw=1)
    ax.set_xlabel(r"GMM $P$(bright component)")
    ax.set_ylabel("Density")
    ax.set_title(rf"Disagreement frac={1 - agree_frac:.3f}")
    ax.legend(frameon=False)
    fig.savefig(paths.img_dir / "gmm_prob_by_hard.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    summary = {
        "avenue": "2.2 heteroscedastic GMM / XD",
        "device": device,
        "device_note": device_note,
        "elapsed_s": {"sklearn_gmm": round(sklearn_s, 3), "torch_em": round(torch_s, 3)},
        "n": int(len(sample)),
        "n_hard": int(hard.sum()),
        "n_gmm_soft": int(gmm_label.sum()),
        "agree_frac": agree_frac,
        "disagree_frac": float(1.0 - agree_frac),
        "ruwe_cut": RUWE_CUT,
        "binary_offset_mag": BINARY_OFFSET,
        "soft_threshold": SOFT_THRESHOLD,
        "torch_em_ran": torch_prob is not None,
        "torch_sklearn_prob_mae": (
            None if torch_prob is None else float(np.mean(np.abs(torch_prob - gmm_prob)))
        ),
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
