# 19-02-parent-design-variance

**Status:** exploration — not in the Gaia handbook.

## Avenue

Selection and representation — how the field parent is drawn changes design variance for localised populations.

## Goal

Hold target $N$ fixed and compare three draw designs built from the handbook HEALPix parent (offline; discloses that the pool is already a cluster sample).

## First principle

HEALPix cluster design: all stars in a random subset of the parent's level-8 pixels (same inclusion structure as the handbook parent).

## Second estimators

1. Contiguous `source_id` window of equal $N$ (archive-order strip).
2. $|b|$-stratified draw of equal $N$ (equal counts in latitude bands).

## Data

`01-poc-hr-diagram` cache. No new TAP fetch.

## Reading

Repeat each equal-$N$ draw over 50 seeds and compare across-seed spread of plane fraction ($|b|<10^\circ$, a plane-locked tracer) and RUWE $>1.4$ fraction (a near-isotropic flag). Report design effects against simple random sampling of the same $N$. A non-engineered design with plane-fraction design effect $>4$ → **support**; otherwise **cut**.

- `latitude_strata` fixes the plane fraction at $0.25$ by construction; it is excluded from the verdict.
- The Hyades-like window (30 stars in the parent, $\approx 1$ expected per draw) is Poisson noise, not a design diagnostic; counts stay in `summary.json` only.
- Representative CMDs use seed 0.

## Notes

- CPU only.
- True catalogue-window vs HEALPix cluster fetches remain a follow-on TAP exercise; this module isolates design effects inside the existing parent.
