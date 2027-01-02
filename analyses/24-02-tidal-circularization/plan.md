# 24-02-tidal-circularization

**Status:** complete. T0 support; T1 and T2 cut.

## Question

Do Gaia orbits show tidal circularization at short period, and do evolved stars circularize
out to longer periods than main-sequence stars, as their larger radii imply?

## Sample

`16-01` `nss_all_types.parquet` (solutions in the 1% parent; no new queries). Types `SB1`,
`AstroSpectroSB1`, `Orbital`, `OrbitalAlternative`. `EclipsingBinary` is excluded because its
eccentricity is usually fixed. Main sequence: $M_G$ > 3.5 and 0.5 ≤ BP−RP < 1.5. Evolved:
$M_G$ < 3.0 and BP−RP ≥ 0.9. No dereddening. Periods 1–1000 d.

Exact $e = 0$ may be a fixed circular solution rather than a measurement. The cache has no
eccentricity error, so every reading is run **with and without** exact zeros, and a verdict
needs both to pass.

## Readings (written 2027-01-02)

An exploratory period–eccentricity plot of all types had been seen.

| Id | Support if | Otherwise |
| --- | --- | --- |
| T0 | main sequence: fraction with e < 0.1 at P < 10 d exceeds that at 20–200 d by ≥ 0.3 (≥ 30 stars in each) | cut; stop |
| T1 | main-sequence transition $P_{50}$ lies at 3–20 d | cut |
| T2 | $P_{50}$(evolved) − $P_{50}$(main sequence) has a bootstrap 95% interval above zero | cut |

$P_{50}$: period where a non-increasing (isotonic) fit of the e < 0.1 indicator against
log P crosses 0.5; 1,000 bootstraps. Published field transition periods are of order 10 d
(from memory; check before quoting).

## Out of scope

Tidal dissipation constants, ages, masses.

## Results (2027-01-02)

| Id | Result | Verdict |
| --- | --- | --- |
| T0 | main sequence: e < 0.1 in 43% at P < 10 d, 6% at 20–200 d (382 and 1,769 stars) | support |
| T1 | $P_{50}$ = 1.1 d, and undefined in 36% of bootstraps | **cut** |
| T2 | evolved fit is undefined in 99.5% of bootstraps; with-zeros interval includes zero | **cut** |

Both cuts come from a poorly chosen statistic: the circular fraction barely reaches 0.5, and
it does not fall monotonically. Seen after the run, not a verdict:

- Main sequence: the circular fraction peaks at 4–7 d (57%) and is lower at 1–2 d (24%),
  which suggests poor or contaminated short-period solutions.
- Evolved: the fraction peaks at 10–20 d (55%) and stays at 22–38% out to 200 d, against
  6–7% for the main sequence at 20–200 d. That is the direction theory predicts.

A retest would need a new statistic (for example the circular fraction in a fixed window)
and should use orbits that were not used to choose it.
