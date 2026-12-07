# 19-09-delta-a0-physics

**Status:** exploration — not in the Gaia handbook.

## Avenue

4.4 $\Delta A_0$ — physics-informed residuals; $A_{0,\star}\lesssim A_{0,\mathrm{TGE}}$ as a soft constraint.

## Goal

Model $\Delta A_0 = A_{0,\star}-A_{0,\mathrm{TGE}}$ vs $|b|$ with and without a soft inequality penalty when $A_{0,\star}>A_{0,\mathrm{TGE}}$.

## First principle

Unconstrained linear residual vs $|b|$ (handbook scatter summary).

## Second estimator

Same features with a hinge penalty $\lambda\max(0, A_{0,\star}-A_{0,\mathrm{TGE}})$ in a small torch regressor (CUDA when available). Compare predicted $\Delta A_0$ curves and fraction of inequality violations.

## Data

`14-01-tge-vs-stellar-extinction` cache. No new TAP fetch.

## Reading

Constraint that reduces violations without erasing the $|b|$ trend → **support**. Constraint that only redraws the unconstrained fit → **cut**.

## Notes

- Soft constraint, not a hard physical proof.
