# 19-08-spec-propensity-ipw

**Status:** exploration — not in the Gaia handbook.

## Avenue

4.2 Spec flags — propensity + IPW; the clean sample is MNAR.

## Goal

Estimate the propensity of the GSP-Spec clean-flag cut, then compare unweighted vs IPW Phot−Spec $[\mathrm{M/H}]$ residuals.

## First principle

Unweighted mean / median $(\mathrm{[M/H]_{Phot}}-\mathrm{[M/H]_{Spec}})$ on the clean subset only (handbook-style).

## Second estimator

Logistic propensity of `flags_gspspec_clean` from $(G, BP-RP, M_G, |b|, T_{\mathrm{eff,Phot}})$; IPW mean residual on the clean subset with weight $1/\hat{p}$. Reliability of propensity on holdout.

## Data

`12-01-ap-rvs-gspspec` cache. No new TAP fetch.

## Reading

If IPW moves the Phot−Spec residual materially, or propensity is highly structured in $G$/latitude → **support** (MNAR). If IPW ≈ unweighted → **cut**.

## Notes

- Propensity clipped to $[0.05, 0.95]$ to avoid explosive weights.
