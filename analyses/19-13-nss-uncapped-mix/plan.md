# 19-13-nss-uncapped-mix

**Status:** exploration — not in the Gaia handbook.

## Avenue

NSS without fixed-$N$ caps — relative abundances vs equal-target panels.

## Goal

Reweight the capped per-type census by manifest `n_total` estimates so family sizes speak as relative abundances.

## First principle

Equal-target / capped counts from `16-01` (near-equal bars per `solution_type`).

## Second estimator

Estimated catalogue mix $n_{\mathrm{total},t}/\sum n_{\mathrm{total}}$ and inverse-fraction weights on the cached rows. Compare RUWE$>1.4$ and period summaries under capped vs abundance-weighted views.

## Data

`16-01-nss-solution-census` sample + manifest `n_total`. No new TAP fetch (still not a full NSS download).

## Reading

If Orbital (or another family) dominates the weighted mix while capped panels look equal → **support**.

## Notes

- `n_total` values may be HEALPix estimates; disclose that.
