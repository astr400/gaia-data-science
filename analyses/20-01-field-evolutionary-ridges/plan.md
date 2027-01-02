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

## Binary cuts on the same stars (reading written before running, 2027-01-02)

The published spread (162,105 to 442,174) mixes two samples. Apply all three cuts
to one sample, each with the ridge fitted to that sample:

- **label:** the `assign_known_sequences` binary/blend label;
- **band:** within 0.30 mag of the 0.75 mag offset;
- **one-sided:** offset of 0.75 mag or more.

Primary sample: the quality-cut sample (N = 1,187,637). The label and band counts
on it are already known; the one-sided count is not.

| Id | Support if | Otherwise |
| --- | --- | --- |
| D1 | largest / smallest of the three counts is at least 1.5 | the published spread is mostly sample filtering |
| D2 | still at least 1.5 after removing the giant, red clump and white dwarf boxes from the one-sided cut | the spread is mostly evolved stars, not a binary definition |

Also reported: the same counts on the unfiltered sample, and with the 0.10 mag
smoothed ridge. Script: `scripts/03_binary_same_sample.py`.

### Result: D1 and D2 support

On the quality-cut sample: label 162,105, band 194,808, one-sided 464,397
(ratio 2.9; 2.3 without the evolved boxes). Sample filtering is not the cause of
the published spread: the one-sided count is higher on the filtered stars than on
the unfiltered ones (442,174). The smoothed ridge changes each count by about 2%
or less.

Seen after the run: 381,695 of the one-sided stars (82%) lie more than 1.05 mag
above the ridge, above the band and beyond the 0.75 mag that two equal stars
give. The readings did not ask whether each cut is a sensible binary definition.
The one-sided cut is a poor one, so the spread mainly shows what a missing upper
bound does. The two bounded cuts differ by 20%.
