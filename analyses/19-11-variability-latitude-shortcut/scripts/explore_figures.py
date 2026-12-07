#!/usr/bin/env python3
"""Ablate |b| / (l,b) from variability classifiers; rare-class recall."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, recall_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.ml_device import resolve_device
from gaia_common.ml_metrics import plot_reliability
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

CLASS_ORDER = ("Cepheid", "RRLyrae", "EclipsingBinary", "YSO", "Flaring")
SEED = 0
RARE = "Cepheid"


def _base_period_features(frame: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    period = pd.to_numeric(frame["period_day"], errors="coerce").to_numpy(dtype=float)
    missing = ~np.isfinite(period) | (period <= 0)
    log_period = np.zeros(len(frame), dtype=float)
    log_period[~missing] = np.log10(period[~missing])
    core = np.column_stack(
        [
            pd.to_numeric(frame["bp_rp"], errors="coerce").to_numpy(dtype=float),
            pd.to_numeric(frame["absolute_g_mag"], errors="coerce").to_numpy(dtype=float),
            log_period,
            missing.astype(float),
        ]
    )
    labels = frame["var_family"].astype(str).to_numpy()
    ok = np.isfinite(core).all(axis=1) & np.isin(labels, CLASS_ORDER)
    return core[ok], labels[ok], ok


def _fit_predict(x_train, y_train, x_test):
    scaler = StandardScaler().fit(x_train)
    model = LogisticRegression(max_iter=800, random_state=SEED)
    model.fit(scaler.transform(x_train), y_train)
    pred = model.predict(scaler.transform(x_test))
    # One-vs-rest Cepheid probability for reliability.
    rare_idx = CLASS_ORDER.index(RARE)
    prob = model.predict_proba(scaler.transform(x_test))[:, rare_idx]
    return pred, prob


def _train_net(x_train, y_train, x_val, y_val, n_classes: int, device: str):
    import torch
    import torch.nn as nn

    torch.manual_seed(SEED)
    model = nn.Sequential(
        nn.Linear(x_train.shape[1], 32),
        nn.ReLU(),
        nn.Linear(32, 16),
        nn.ReLU(),
        nn.Linear(16, n_classes),
    ).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=1e-2)
    loss_fn = nn.CrossEntropyLoss()
    xt = torch.as_tensor(x_train, dtype=torch.float32, device=device)
    yt = torch.as_tensor(y_train, dtype=torch.long, device=device)
    xv = torch.as_tensor(x_val, dtype=torch.float32, device=device)
    yv = torch.as_tensor(y_val, dtype=torch.long, device=device)
    best_state, best, stale = None, float("inf"), 0
    for _ in range(80):
        model.train()
        opt.zero_grad()
        loss = loss_fn(model(xt), yt)
        loss.backward()
        opt.step()
        model.eval()
        with torch.no_grad():
            val = float(loss_fn(model(xv), yv))
        if val + 1e-4 < best:
            best, best_state, stale = val, {k: v.detach().clone() for k, v in model.state_dict().items()}, 0
        else:
            stale += 1
            if stale >= 8:
                break
    if best_state is not None:
        model.load_state_dict(best_state)
    model.eval()
    return model


def main() -> None:
    paths = analysis_paths("19-11-variability-latitude-shortcut")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    frame = add_absolute_g_mag(
        load_sample(analysis_paths("15-01-variability-census").sample_parquet_path)
    )
    # Cap per class like 18-03 for stability.
    parts = []
    for name in CLASS_ORDER:
        sub = frame.loc[frame["var_family"] == name]
        parts.append(sub.sample(n=min(len(sub), 4000), random_state=SEED) if len(sub) > 4000 else sub)
    frame = pd.concat(parts, ignore_index=True)

    core, labels, ok = _base_period_features(frame)
    frame = frame.loc[ok].reset_index(drop=True)
    abs_b = np.abs(pd.to_numeric(frame["b"], errors="coerce").to_numpy(dtype=float))
    lon = pd.to_numeric(frame["l"], errors="coerce").to_numpy(dtype=float)
    y = np.array([CLASS_ORDER.index(n) for n in labels], dtype=int)

    feature_sets = {
        "with_|b|": np.column_stack([core, abs_b]),
        "no_sky": core,
        "with_(l,b)": np.column_stack([core, lon, abs_b]),
    }

    # Shared stratified split indices.
    idx = np.arange(len(y))
    i_tr, i_te = train_test_split(idx, test_size=0.30, random_state=SEED, stratify=y)

    t0 = time.perf_counter()
    results = {}
    for name, x in feature_sets.items():
        pred, prob = _fit_predict(x[i_tr], y[i_tr], x[i_te])
        recalls = {
            cls: float(recall_score(y[i_te] == i, pred == i, zero_division=0))
            for i, cls in enumerate(CLASS_ORDER)
        }
        results[name] = {
            "pred": pred,
            "prob_rare": prob,
            "recalls": recalls,
            "off_diagonal": int(np.sum(pred != y[i_te])),
        }
    elapsed = time.perf_counter() - t0

    device, device_note = resolve_device()
    net_recall = None
    if device == "cuda":
        x = feature_sets["no_sky"]
        scaler = StandardScaler().fit(x[i_tr])
        xs = scaler.transform(x)
        i_fit, i_val = train_test_split(i_tr, test_size=0.2, random_state=SEED, stratify=y[i_tr])
        model = _train_net(xs[i_fit], y[i_fit], xs[i_val], y[i_val], len(CLASS_ORDER), device)
        import torch

        with torch.no_grad():
            logits = model(torch.as_tensor(xs[i_te], dtype=torch.float32, device=device))
            net_pred = logits.argmax(1).cpu().numpy()
        net_recall = float(recall_score(y[i_te] == CLASS_ORDER.index(RARE), net_pred == CLASS_ORDER.index(RARE), zero_division=0))

    rare_with = results["with_|b|"]["recalls"][RARE]
    rare_no = results["no_sky"]["recalls"][RARE]
    rare_lb = results["with_(l,b)"]["recalls"][RARE]
    delta = rare_with - rare_no
    shortcut = rare_lb - rare_no

    # Geographic transfer: train at low |b|, test at high |b|.
    # A model that uses |b| as a prior can look good in-sample then fail off-plane.
    low = abs_b < 20
    high = abs_b > 40
    transfer = {}
    for name, x in (("with_|b|", feature_sets["with_|b|"]), ("no_sky", feature_sets["no_sky"])):
        if low.sum() < 200 or high.sum() < 50:
            transfer[name] = {"cepheid_recall": float("nan"), "n_train": int(low.sum()), "n_test": int(high.sum())}
            continue
        # Need both classes present
        if len(np.unique(y[low])) < 2 or (y[high] == CLASS_ORDER.index(RARE)).sum() == 0:
            transfer[name] = {"cepheid_recall": float("nan"), "n_train": int(low.sum()), "n_test": int(high.sum())}
            continue
        pred, _ = _fit_predict(x[low], y[low], x[high])
        transfer[name] = {
            "cepheid_recall": float(
                recall_score(
                    y[high] == CLASS_ORDER.index(RARE),
                    pred == CLASS_ORDER.index(RARE),
                    zero_division=0,
                )
            ),
            "n_train": int(low.sum()),
            "n_test": int(high.sum()),
            "n_cepheid_test": int((y[high] == CLASS_ORDER.index(RARE)).sum()),
        }
    transfer_drop = float(
        transfer.get("with_|b|", {}).get("cepheid_recall", 0)
        - transfer.get("no_sky", {}).get("cepheid_recall", 0)
    )
    # Support if in-sample sky features move rare recall, OR |b|-model is worse
    # than no-sky under geographic transfer (shortcut / prior failure).
    verdict = (
        "support"
        if abs(delta) > 0.05 or shortcut > 0.05 or transfer_drop < -0.05
        else "cut"
    )

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), constrained_layout=True)
    names = list(feature_sets)
    xpos = np.arange(len(CLASS_ORDER))
    width = 0.25
    for i, name in enumerate(names):
        vals = [results[name]["recalls"][c] for c in CLASS_ORDER]
        axes[0].bar(xpos + (i - 1) * width, vals, width, label=name)
    axes[0].set_xticks(xpos)
    axes[0].set_xticklabels(CLASS_ORDER, rotation=30, ha="right")
    axes[0].set_ylabel("Recall")
    axes[0].set_title("Per-class recall by sky features")
    axes[0].legend(fontsize=7, frameon=False)

    y_rare = (y[i_te] == CLASS_ORDER.index(RARE)).astype(int)
    plot_reliability(y_rare, results["with_|b|"]["prob_rare"], ax=axes[1], label="with |b|")
    plot_reliability(y_rare, results["no_sky"]["prob_rare"], ax=axes[1], label="no sky")
    axes[1].legend(frameon=False, fontsize=8)
    axes[1].set_title(f"{RARE} one-vs-rest reliability")

    # Mistake map: no-sky errors coloured on sky.
    wrong = results["no_sky"]["pred"] != y[i_te]
    axes[2].scatter(frame.loc[i_te, "l"], frame.loc[i_te, "b"], s=4, c="0.8", alpha=0.2, rasterized=True)
    axes[2].scatter(
        frame.loc[i_te[wrong], "l"],
        frame.loc[i_te[wrong], "b"],
        s=10,
        c="C3",
        alpha=0.7,
        label=rf"no-sky errors ($N={int(wrong.sum()):,}$)",
    )
    axes[2].set_xlabel(r"$\ell$")
    axes[2].set_ylabel(r"$b$")
    axes[2].set_title("Holdout mistakes without sky features")
    axes[2].legend(fontsize=7, frameon=False)
    fig.savefig(paths.img_dir / "latitude_ablation_recall.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # Confusion for with_|b| vs no_sky
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), constrained_layout=True)
    for ax, name in zip(axes, ("with_|b|", "no_sky"), strict=True):
        cm = confusion_matrix(y[i_te], results[name]["pred"], labels=list(range(len(CLASS_ORDER))))
        im = ax.imshow(cm, cmap="Blues")
        ax.set_xticks(range(len(CLASS_ORDER)))
        ax.set_yticks(range(len(CLASS_ORDER)))
        ax.set_xticklabels(CLASS_ORDER, rotation=40, ha="right", fontsize=7)
        ax.set_yticklabels(CLASS_ORDER, fontsize=7)
        ax.set_xlabel("Predicted")
        ax.set_ylabel("True")
        ax.set_title(name)
        for i in range(cm.shape[0]):
            for j in range(cm.shape[1]):
                ax.text(j, i, str(int(cm[i, j])), ha="center", va="center", fontsize=7)
        fig.colorbar(im, ax=ax, fraction=0.046)
    fig.savefig(paths.img_dir / "confusion_sky_ablation.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    summary = {
        "avenue": "5.1 latitude shortcut ablation",
        "device": device,
        "device_note": device_note,
        "elapsed_s": round(elapsed, 3),
        "n": int(len(y)),
        "n_holdout": int(len(i_te)),
        "rare_class": RARE,
        "recall_with_abs_b": rare_with,
        "recall_no_sky": rare_no,
        "recall_with_l_b": rare_lb,
        "delta_abs_b_minus_no_sky": float(delta),
        "delta_lb_minus_no_sky": float(shortcut),
        "recalls": {k: v["recalls"] for k, v in results.items()},
        "net_cepheid_recall_no_sky": net_recall,
        "transfer_low_to_high_abs_b": transfer,
        "transfer_cepheid_recall_with_abs_b_minus_no_sky": transfer_drop,
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
