# 19-04-binary-xd-gmm

**Status:** exploration — not in the Gaia handbook.

## Avenue

2.2 binaries — heteroscedastic GMM / extreme deconvolution; hard cuts conflate $q$, noise, [Fe/H].

## Goal

Compare a stated RUWE + photometric-ridge binary proxy with a two-component GMM on CMD residuals.

## First principle

Hard labels: $\mathrm{RUWE}>1.4$ **or** star brighter than the MS ridge by $\geq 0.75\,\mathrm{mag}$ (equal-mass locus heuristic from `gaia_common.clustering`).

## Second estimator

`GaussianMixture` ($K=2$, full covariance) on standardized $(\Delta M_G, BP-RP)$, where $\Delta M_G = M_{G,\mathrm{ridge}}-M_G$ (positive = brighter than ridge). Soft membership of the “bright” component is the second score. Optional torch EM on CUDA after `resolve_device` — same features; used only if it finishes.

## Data

`01-poc-hr-diagram` cache. No new TAP fetch.

## Reading

Disagreement rate and CMD overlays of soft vs hard labels. A GMM that only redraws the hard cut → **cut**. Soft scores that light up a different CMD region → **support**.

## Notes

- Not a mass-ratio inference; proxy only.
- Photometric errors are not yet per-star XD weights — full-covariance GMM is the didactic heteroscedastic step.
