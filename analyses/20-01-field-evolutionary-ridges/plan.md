# 20-01-field-evolutionary-ridges

**Status:** in the Gaia handbook, Part 2.1.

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

Hex density CMD with ridge tracks; scatter of ridge $M_G$ at fixed colors
across five disjoint HEALPix folds, on the full 1% vs the prefix subsample.

## Data

`01-poc-hr-diagram` cache. Prefix = `pixel_order(20261205)[:1400]`. No new TAP.

## Reading

**Support** if 1% reduces block rms of ridge $M_G$ (or sharpens color-bin peak
width) relative to the prefix. **Cut** if figures only redraw Part 2.1 with no
design-variance diverge.

## Correction: ridge estimator (2027-01-02)

The first version reported a scatter ratio of 0.20. It did not hold up:

- the ridge came from 0.2 mag histogram bins, so identical folds gave exactly zero;
- it used one fold assignment (over 40 assignments the 5-95% range is 0.04-0.54);
- it was called a jackknife but is the spread across five disjoint folds.

The scatter now uses a smoothed peak (Gaussian width 0.10 mag, searched within
0.6 mag of the 0.2 mag ridge) averaged over 40 fold assignments. The width was
chosen after seeing the problem, so widths 0.05 and 0.20 mag are reported too.
The plotted ridge tracks are unchanged.

## Binary counts: sensitivity to the ridge (reading written before running)

`04` and `05` measure binary candidates from the 0.2 mag modal ridge. Replace it
in all 40 color bins with the smoothed peak (0.10 mag; also 0.05 and 0.20),
searched within 0.6 mag of the old ridge, and recount with the same cuts.

**Robust** if a published count moves by less than 10% at 0.10 mag. **Not
robust** otherwise. The baseline run must reproduce the published counts first.
Script: `scripts/02_binary_sensitivity.py`.

### Result: robust

The baseline reproduced the published counts. At 0.10 mag (range over all three
widths in brackets):

| Count | Published | Smoothed ridge | Change |
| --- | --- | --- | --- |
| Band within 0.30 mag | 194,808 | 199,208 | +2.3% (-0.2 to +2.5%) |
| Labelled binary/blend | 162,105 | 165,521 | +2.1% (-0.4 to +2.3%) |
| Offset of 0.75 mag or more | 442,174 | 447,251 | +1.1% (-1.1 to +1.4%) |

Overlap with RUWE > 1.4 stays near chance (13,897 against 12,684 expected).
Published numbers are left as they are.

Found on the way: the 162,105 "geometric box" is not a box. 161,528 of those
stars lie within 0.25 mag of the 0.75 mag offset from the same ridge; the rest
come from a RUWE >= 1.35 allowance. `19-04` was not recounted.
