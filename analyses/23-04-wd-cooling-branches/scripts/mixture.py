"""One-dimensional Gaussians plus a flat background, fitted by EM."""

from __future__ import annotations

import numpy as np


def fit_mixture(x: np.ndarray, k: int, half_width: float, n_init: int = 12, seed: int = 20270102,
                min_sigma: float = 0.03) -> dict:
    """Fit ``k`` Gaussians plus a uniform on [-half_width, half_width]; components sorted by mean."""
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    flat = 1.0 / (2 * half_width)
    best = None
    for _ in range(n_init):
        mu = np.sort(rng.choice(x, k, replace=False))
        sd = np.full(k, x.std() / k)
        w = np.full(k + 1, 0.95 / k)
        w[-1] = 0.05
        last = -np.inf
        for _ in range(500):
            dens = np.empty((len(x), k + 1))
            dens[:, :k] = w[:k] * np.exp(-0.5 * ((x[:, None] - mu) / sd) ** 2) / (sd * np.sqrt(2 * np.pi))
            dens[:, k] = w[k] * flat
            tot = dens.sum(1)
            ll = float(np.log(tot).sum())
            resp = dens / tot[:, None]
            if ll - last < 1e-7:
                break
            last = ll
            n = resp.sum(0)
            w = n / len(x)
            mu = (resp[:, :k] * x[:, None]).sum(0) / n[:k]
            sd = np.maximum(np.sqrt((resp[:, :k] * (x[:, None] - mu) ** 2).sum(0) / n[:k]), min_sigma)
        if best is None or ll > best["loglike"]:
            order = np.argsort(mu)
            best = {"loglike": ll, "mu": mu[order], "sigma": sd[order], "weight": np.r_[w[:k][order], w[k]],
                    "resp": resp[:, np.r_[order, k]]}
    best["bic"] = (3 * k) * np.log(len(x)) - 2 * best["loglike"]  # k means, k widths, k free weights
    return best
