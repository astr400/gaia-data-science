# 19-05-blended-anomaly

**Status:** exploration — not in the Gaia handbook.

## Avenue

2.3 `blended` — anomaly detection post-flag; artifacts dominate unless audited.

## Goal

Train a reconstruction model on stars that are **not** flagged `blended`, then score the full volume-limited sample and audit high-score stars that lack the flag.

## First principle

Catalogue `blended` flag alone (stated cut).

## Second estimator

Small autoencoder on standardized $(BP-RP, M_G, \mathrm{RUWE}, \varpi, \mu_{\alpha*}, \mu_\delta)$, fit on non-blended stars only. Reconstruction MSE ranks anomalies. Prefer CUDA via `resolve_device`.

## Data

`03-volume-limited-cmd` cache. No new TAP fetch.

## Reading

Top unflagged anomalies on the CMD and sky. If they are mostly obvious artifacts / WD / extreme colours → **support** (audit needed). If the AE only rediscovers the flag → **cut**.

## Notes

- Scores are exploratory; no claim that high MSE means astrophysical blends.
