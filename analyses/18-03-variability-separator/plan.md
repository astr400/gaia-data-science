# 18-03-variability-separator

**Status:** exploration — not in the Gaia handbook.

## Goal

Compare a multinomial logistic model with a small neural net on the same capped variability sample.

## Features

Both models use `bp_rp`, `absolute_g_mag`, $\log_{10}$ of `period_day` (0 when the period is missing), a missing-period indicator, and $|b|$. The scaler is fit on the training fold only.

## First principle

Multinomial logistic regression.

## Second estimator

Two-hidden-layer network, widths 32 and 16, early stopping on a slice of the training fold. This is the only fit that may use the GPU, and only after a CUDA matmul on compute capability 12.0 succeeds.

## Split

Stratified 70/30 by `var_family`, seed 0. Rates are rates inside the capped `vari_*` join, not catalogue abundances.

## Data

`15-01-variability-census` cache. No new TAP fetch.

## Reading

The off-diagonal of the holdout confusion matrix is the result. If the network and the logistic model make the same mistakes, the extra model is a cut.

## Notes

- Class order: Cepheid, RRLyrae, EclipsingBinary, YSO, Flaring.

## Result

The network ran on the RTX 5060 Ti after the capability-12 matmul. It took $3.7\,\mathrm{s}$; the logistic fit took $0.08\,\mathrm{s}$. Holdout predictions differ on 9.7% of stars (off-diagonal 575 logistic, 331 network). Both models mix RR Lyrae with eclipsing binaries, and YSOs with flaring stars. Verdict: **support**.
