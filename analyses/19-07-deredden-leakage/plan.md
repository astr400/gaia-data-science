# 19-07-deredden-leakage

**Status:** exploration — not in the Gaia handbook.

## Avenue

4.1 dereddening — circularity / leakage audit; GSP-Phot $A_G$ / $A_0$ already used isochrones.

## Goal

Show that predicting GSP-Phot $A_0$ from other GSP-Phot labels inflates scores relative to photometry-only features.

## First principle

Photometry-only logistic model for large distance diverge
($|d_{\mathrm{GSP}}-d_{\varpi}|/d_{\varpi}>0.25$): features $(BP-RP, M_G, G, \varpi)$.

## Second estimator

Same task with leaky extras $(T_{\mathrm{eff}}, \log g, [\mathrm{M/H}], A_{0,\star})_{\mathrm{GSP-Phot}}$
from the same isochrone-informed pipeline. Report ROC-AUC and Brier on HEALPix block folds.

## Data

`11-01-ap-xp-teaser` cache. No new TAP fetch.

## Reading

Pipeline extras inflate AUC over photometry → **support** (leakage / circularity risk). No gain → **cut**.

## Notes

- CPU logistic; CUDA unused.
- Does not claim a correct dereddening; only the leakage foil.
