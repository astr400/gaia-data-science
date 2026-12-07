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

Compare plane fraction ($|b|<10^\circ$), colour median, and a localised “Hyades-like” proper-motion window recovery. Large moves under equal $N$ → **support**. Designs that only reshuffle noise → **cut**.

## Notes

- CPU only.
- True catalogue-window vs HEALPix cluster fetches remain a follow-on TAP exercise; this module isolates design effects inside the existing parent.
