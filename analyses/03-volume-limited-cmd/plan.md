# 03-volume-limited-cmd — plan

## Learning goal

Volume limits select nearby MS/WD; giants are rare vs magnitude-limited field CMDs.

## Goal

Local volume CMD ($d < 100\,\mathrm{pc}$ ⇒ $\varpi > 10\,\mathrm{mas}$) versus the magnitude-limited feel of the POC sample.

## Data

- Prefer filter of POC cache first; if $N$ too small, dedicated Dec-strip TOP TAP (parallax floor) into `{GAIA_DS_CACHE_ROOT}/03-volume-limited-cmd/` — sparse $\varpi>10$ + large `random_index` windows abort on public TAP.
- Manifest every fetch.

## Sections

1. State volume cut and counts vs POC.
2. Density CMD of the volume-limited set.
3. Short contrast to POC morphology.
4. Notes: volume vs magnitude limit; residual quality-cut bias.

## Out of scope

Extinction-corrected CMD; full local luminosity function.

## Status

complete — exporter under `scripts/01_*.py`; figures gathered into course reader.
