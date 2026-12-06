# 06-extinction-sightlines — plan

## Learning goal

Plane vs high-|b| sightlines show dust as colour/magnitude shifts (no full extinction correction).

## Goal

Observational dust signature: Galactic plane vs high-latitude sightlines as colour/magnitude shifts on the CMD.

## Data

- POC northern bias blocks a fair plane/pole contrast → dedicated TAP subsets with $|b|$ cuts into `{GAIA_DS_CACHE_ROOT}/06-extinction-sightlines/`.
- Phase-1 rule: no extinction-corrected CMD / dust-map joins.

## Sections

1. Fetch/load plane vs high-$|b|$ samples; state cuts.
2. Compare CMDs and colour histograms.
3. Notes: reddening/dimming observational only.

## Out of scope

Extinction maps; $A_G$ / $E(BP-RP)$ corrected CMDs; AP joins.

## Status

complete — exporter under `scripts/01_*.py`; figures gathered into course reader.
