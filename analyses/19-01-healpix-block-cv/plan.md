# 19-01-healpix-block-cv

**Status:** exploration — not in the Gaia handbook.

## Avenue

1.1 jackknife / HEALPix block CV — random splits leak scanning-law / dust structure.

## Goal

Compare random row folds with HEALPix level-8 block folds on the same supervised task.

## First principle

Multinomial / binary logistic regression predicting high RUWE ($\mathrm{RUWE}>1.4$) from $(BP-RP, M_G)$, random 5-fold CV (seed 0).

## Second estimator

Same model and features with `gaia_common.ml_splits.healpix_block_folds` (level 8). Report fold-wise ROC-AUC and Brier; map test residuals on the sky.

## Data

`01-poc-hr-diagram` cache. No new TAP fetch.

## Reading

If block-CV metrics are systematically worse or more variable than random CV, spatial leakage is real — verdict **support**. If both protocols agree within noise, the comparison is a **cut** for this weak binary proxy.

## Notes

- CPU only.
- Rates are inside the HEALPix field parent, not catalogue abundances.
