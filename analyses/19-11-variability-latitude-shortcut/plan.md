# 19-11-variability-latitude-shortcut

**Status:** exploration — not in the Gaia handbook.

## Avenue

5.1 variables — shortcut $(l,b)$ benchmarks; latitude priors destroy rare-class recall.

## Goal

Ablate $|b|$ / $(l,b)$ from the `18-03` feature set and measure rare-class (Cepheid) recall.

## First principle

Multinomial logistic with features $(BP-RP, M_G, \log_{10}P, \mathrm{missing\text{-}P}, |b|)$ as in `18-03`.

## Second estimator

Same model without $|b|$; a third with $(l,b)$ instead of $|b|$. Stratified holdout; per-class recall + reliability for one-vs-rest Cepheid probability. Optional CUDA net without $|b|$.

## Data

`15-01-variability-census` cache. No new TAP fetch.

## Reading

If dropping $|b|$ hurts Cepheid recall, adding $\ell$ helps via sky shortcuts, or a low-$|b|$→high-$|b|$ transfer hurts the $|b|$ model relative to no-sky → **support**. No change → **cut**.

## Notes

- Rates inside the capped `vari_*` join, not catalogue abundances.

## Result

In-sample Cepheid recall is identical with/without $|b|$ (0.876); $(l,b)$ does not help. Geographic transfer also ties. Verdict: **cut** — on this capped CMD+period feature set, latitude is not a shortcut.
