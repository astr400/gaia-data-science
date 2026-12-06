# 18-02-abundance-mixture

**Status:** exploration — not in the Gaia handbook.

## Goal

Compare a fixed magnesium cut with a two-component mixture, and check whether nickel draws the same split.

## First principle

Horizontal cut $[\mathrm{Mg/Fe}] = 0.15\,\mathrm{dex}$ on the $[\mathrm{M/H}]$–$[\mathrm{Mg/Fe}]$ plane. The threshold is stated, not tuned.

## Second estimator

`GaussianMixture`, two components, full covariance, seed 0, on standardized $([\mathrm{M/H}], [\mathrm{Mg/Fe}])$. The component with the higher mean $[\mathrm{Mg/Fe}]$ is the high-magnesium label.

## Control

The same fit on $([\mathrm{M/H}], [\mathrm{Ni/Fe}])$.

## Data

`17-01-ap-chem-multi-element` cache (6,000 rows). No new TAP fetch.

## Reading

The result is the stars the cut and the mixture label differently, plus the nickel control. A mixture that only redraws 0.15, or a nickel fit that separates as cleanly as magnesium, is a cut.

## Notes

- CPU only.
- Published GSP-Spec abundances; the parent is a bright RVS selection.

## Result

The mixture and the cut disagree on 1,514 of 6,000 stars (agreement 0.75). The nickel mixture agrees with the magnesium cut only 0.63 of the time, so nickel does not draw the same split. Verdict: **support**. CPU, under $0.2\,\mathrm{s}$ per fit.
