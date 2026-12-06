#!/usr/bin/env python3
"""Logistic regression versus a small network on the capped variability sample."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

CLASS_ORDER = ("Cepheid", "RRLyrae", "EclipsingBinary", "YSO", "Flaring")
SEED = 0


def resolve_device() -> tuple[str, str]:
    """Use CUDA only after a finite matmul on compute capability 12.0 or newer."""
    try:
        import torch
    except ImportError as exc:
        return "cpu-numpy", f"torch is not importable ({exc})"
    if not torch.cuda.is_available():
        return "cpu", "torch.cuda.is_available() is false"
    major, minor = torch.cuda.get_device_capability(0)
    name = torch.cuda.get_device_name(0)
    if (major, minor) < (12, 0):
        return "cpu", f"{name} capability {major}.{minor} is below 12.0"
    try:
        ones = torch.ones(8, 8, device="cuda")
        product = ones @ ones
        torch.cuda.synchronize()
        if not torch.isfinite(product).all():
            raise RuntimeError("non-finite CUDA matmul")
    except Exception as exc:
        return "cpu", f"CUDA matmul failed on {name}: {exc}"
    return "cuda", name


def _features(frame: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    period = pd.to_numeric(frame["period_day"], errors="coerce").to_numpy(dtype=float)
    missing = ~np.isfinite(period) | (period <= 0)
    log_period = np.zeros(len(frame), dtype=float)
    log_period[~missing] = np.log10(period[~missing])
    raw = np.column_stack(
        [
            pd.to_numeric(frame["bp_rp"], errors="coerce").to_numpy(dtype=float),
            pd.to_numeric(frame["absolute_g_mag"], errors="coerce").to_numpy(dtype=float),
            log_period,
            missing.astype(float),
            np.abs(pd.to_numeric(frame["b"], errors="coerce").to_numpy(dtype=float)),
        ]
    )
    labels = frame["var_family"].astype(str).to_numpy()
    ok = np.isfinite(raw).all(axis=1) & np.isin(labels, CLASS_ORDER)
    return raw[ok], labels[ok]


def _train_torch(x_train, y_train, x_val, y_val, n_classes: int, device: str) -> None:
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
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-2)
    loss_fn = nn.CrossEntropyLoss()
    xt = torch.as_tensor(x_train, dtype=torch.float32, device=device)
    yt = torch.as_tensor(y_train, dtype=torch.long, device=device)
    xv = torch.as_tensor(x_val, dtype=torch.float32, device=device)
    yv = torch.as_tensor(y_val, dtype=torch.long, device=device)
    best_state = None
    best_loss = float("inf")
    stale = 0
    for _ in range(80):
        model.train()
        optimizer.zero_grad()
        loss = loss_fn(model(xt), yt)
        loss.backward()
        optimizer.step()
        model.eval()
        with torch.no_grad():
            val_loss = float(loss_fn(model(xv), yv))
        if val_loss + 1e-4 < best_loss:
            best_loss = val_loss
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
            stale = 0
        else:
            stale += 1
            if stale >= 8:
                break
    if best_state is not None:
        model.load_state_dict(best_state)
    model.eval()
    _train_torch.model = model  # type: ignore[attr-defined]
    _train_torch.device = device  # type: ignore[attr-defined]


def _predict_torch(x: np.ndarray) -> np.ndarray:
    import torch

    model = _train_torch.model  # type: ignore[attr-defined]
    device = _train_torch.device  # type: ignore[attr-defined]
    model.eval()
    with torch.no_grad():
        logits = model(torch.as_tensor(x, dtype=torch.float32, device=device))
    return logits.argmax(dim=1).detach().cpu().numpy()


def _train_numpy(x_train, y_train, x_val, y_val, n_classes: int) -> None:
    """Same widths as the torch net, used only when torch itself is missing."""
    rng = np.random.default_rng(SEED)
    w1 = rng.normal(0, 0.1, size=(x_train.shape[1], 32))
    b1 = np.zeros(32)
    w2 = rng.normal(0, 0.1, size=(32, 16))
    b2 = np.zeros(16)
    w3 = rng.normal(0, 0.1, size=(16, n_classes))
    b3 = np.zeros(n_classes)
    best = (w1, b1, w2, b2, w3, b3)
    best_loss = float("inf")
    stale = 0
    lr = 1e-2

    def forward(x, weights):
        a, b, c, d, e, f = weights
        h1 = np.maximum(0, x @ a + b)
        h2 = np.maximum(0, h1 @ c + d)
        return h2 @ e + f, h1, h2

    def loss_of(logits, y):
        shifted = logits - logits.max(axis=1, keepdims=True)
        exp = np.exp(shifted)
        prob = exp / exp.sum(axis=1, keepdims=True)
        picked = prob[np.arange(len(y)), y]
        return -np.mean(np.log(np.clip(picked, 1e-12, 1))), prob

    for _ in range(80):
        logits, h1, h2 = forward(x_train, (w1, b1, w2, b2, w3, b3))
        _, prob = loss_of(logits, y_train)
        grad = prob
        grad[np.arange(len(y_train)), y_train] -= 1
        grad /= len(y_train)
        dh2 = grad @ w3.T
        dh2 *= h2 > 0
        dw3 = h2.T @ grad
        db3 = grad.sum(axis=0)
        dw2 = h1.T @ dh2
        db2 = dh2.sum(axis=0)
        dh1 = dh2 @ w2.T
        dh1 *= h1 > 0
        dw1 = x_train.T @ dh1
        db1 = dh1.sum(axis=0)
        w3 -= lr * dw3
        b3 -= lr * db3
        w2 -= lr * dw2
        b2 -= lr * db2
        w1 -= lr * dw1
        b1 -= lr * db1
        val_logits, _, _ = forward(x_val, (w1, b1, w2, b2, w3, b3))
        val_loss, _ = loss_of(val_logits, y_val)
        if val_loss + 1e-4 < best_loss:
            best_loss = val_loss
            best = (w1.copy(), b1.copy(), w2.copy(), b2.copy(), w3.copy(), b3.copy())
            stale = 0
        else:
            stale += 1
            if stale >= 8:
                break
    _train_numpy.weights = best  # type: ignore[attr-defined]


def _predict_numpy(x: np.ndarray) -> np.ndarray:
    w1, b1, w2, b2, w3, b3 = _train_numpy.weights  # type: ignore[attr-defined]
    h1 = np.maximum(0, x @ w1 + b1)
    h2 = np.maximum(0, h1 @ w2 + b2)
    return (h2 @ w3 + b3).argmax(axis=1)


def _draw_confusion(ax, matrix: np.ndarray, title: str) -> None:
    im = ax.imshow(matrix, cmap="Blues")
    ax.set_xticks(range(len(CLASS_ORDER)), list(CLASS_ORDER), rotation=30, ha="right")
    ax.set_yticks(range(len(CLASS_ORDER)), list(CLASS_ORDER))
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Published class")
    ax.set_title(title)
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            ax.text(j, i, str(int(matrix[i, j])), ha="center", va="center", fontsize=8)
    ax.figure.colorbar(im, ax=ax, fraction=0.046)


def main() -> None:
    paths = analysis_paths("18-03-variability-separator")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    paths.cache_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    parent = analysis_paths("15-01-variability-census")
    frame = add_absolute_g_mag(load_sample(parent.sample_parquet_path))
    raw, names = _features(frame)
    y = np.array([CLASS_ORDER.index(name) for name in names], dtype=int)

    x_train, x_test, y_train, y_test = train_test_split(
        raw,
        y,
        test_size=0.30,
        random_state=SEED,
        stratify=y,
    )
    scaler = StandardScaler().fit(x_train)
    x_train_s = scaler.transform(x_train)
    x_test_s = scaler.transform(x_test)
    x_fit, x_val, y_fit, y_val = train_test_split(
        x_train_s,
        y_train,
        test_size=0.20,
        random_state=SEED,
        stratify=y_train,
    )

    t0 = time.perf_counter()
    logistic = LogisticRegression(max_iter=500, random_state=SEED)
    logistic.fit(x_train_s, y_train)
    logistic_pred = logistic.predict(x_test_s)
    logistic_s = time.perf_counter() - t0

    device, device_note = resolve_device()
    t1 = time.perf_counter()
    if device == "cpu-numpy":
        _train_numpy(x_fit, y_fit, x_val, y_val, len(CLASS_ORDER))
        net_pred = _predict_numpy(x_test_s)
        fit_device = "cpu"
    else:
        _train_torch(x_fit, y_fit, x_val, y_val, len(CLASS_ORDER), device)
        net_pred = _predict_torch(x_test_s)
        fit_device = device
    net_s = time.perf_counter() - t1

    labels = list(range(len(CLASS_ORDER)))
    cm_log = confusion_matrix(y_test, logistic_pred, labels=labels)
    cm_net = confusion_matrix(y_test, net_pred, labels=labels)
    differ_frac = float(np.mean(logistic_pred != net_pred))
    off_log = int(cm_log.sum() - np.trace(cm_log))
    off_net = int(cm_net.sum() - np.trace(cm_net))
    verdict = "cut" if differ_frac < 0.05 else "support"

    summary = {
        "device": fit_device,
        "device_note": device_note,
        "elapsed_s": {"logistic": round(logistic_s, 3), "network": round(net_s, 3)},
        "n": int(len(y)),
        "n_train": int(len(y_train)),
        "n_holdout": int(len(y_test)),
        "class_counts": {name: int(np.sum(names == name)) for name in CLASS_ORDER},
        "off_diagonal_logistic": off_log,
        "off_diagonal_network": off_net,
        "prediction_differ_frac": round(differ_frac, 4),
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    pd.DataFrame(cm_log, index=CLASS_ORDER, columns=CLASS_ORDER).to_csv(
        paths.img_dir / "confusion_logistic.csv"
    )
    pd.DataFrame(cm_net, index=CLASS_ORDER, columns=CLASS_ORDER).to_csv(
        paths.img_dir / "confusion_network.csv"
    )

    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.4))
    _draw_confusion(axes[0], cm_log, "Logistic holdout")
    _draw_confusion(axes[1], cm_net, f"Network holdout ({fit_device})")
    fig.tight_layout()
    fig.savefig(paths.img_dir / "confusion_holdout.png", dpi=160)
    plt.close(fig)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
