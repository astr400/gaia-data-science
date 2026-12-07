# 19-03-volume-vs-mag-lf

**Status:** exploration — not in the Gaia handbook.

## Avenue

Selection — volume-complete versus magnitude-complete luminosity-function questions the handbook refused on purpose (Section 2.3).

## Goal

State two estimators of the local $M_G$ distribution and show they diverge; refuse completeness claims.

## First principle

Volume-limited sample (`03-volume-limited-cmd`, $\varpi>10\,\mathrm{mas}$) — $M_G$ histogram as a volume proxy LF.

## Second estimator

Magnitude-limited cut on the field parent: $G < G_{\mathrm{lim}}$ chosen so $N$ matches the volume sample order of magnitude; same $M_G$ histogram. Optional S/N-limited foil (`parallax_over_error` floor).

## Data

`03-volume-limited-cmd` and `01-poc-hr-diagram`. No new TAP fetch.

## Reading

Shape / faint-end diverge between volume and magnitude views → **support** (honesty: neither is a true complete LF). Agreement at the bright end only is expected and not a completeness claim.

## Notes

- CPU only.
- No Malmquist correction applied — the point is the diverge, not a corrected LF.
