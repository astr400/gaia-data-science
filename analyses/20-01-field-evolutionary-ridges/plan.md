# 20-01-field-evolutionary-ridges

**Status:** exploration — not in the Gaia handbook.

## Week / theme

astro-study Week 13 (low-mass evolution) → handbook Part 2.1 sequences / ridges.

## Goal

Test whether the denser 1% field parent tightens MS / RGB / RC ridge peaks and
reduces HEALPix-block scatter versus the published 1 400-pixel prefix.

## Baseline

Part 2.1 ridge / CMD population boxes from `04-cmd-population-clusters`
(`CMD_POPULATION_BOXES`; MS ridge via `cmd_ridge_track(..., prefer="faint")`,
giant/RC via `prefer="bright"`).

## Second view

Hex density CMD with ridge tracks; jackknife of ridge $M_G$ at fixed colour
bins across HEALPix blocks on the full 1% vs the prefix subsample.

## Data

`01-poc-hr-diagram` cache. Prefix = `pixel_order(20261205)[:1400]`. No new TAP.

## Reading

**Support** if 1% reduces block rms of ridge $M_G$ (or sharpens colour-bin peak
width) relative to the prefix. **Cut** if figures only redraw Part 2.1 with no
design-variance diverge.
