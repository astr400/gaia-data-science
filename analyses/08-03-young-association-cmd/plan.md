# 08-03-young-association-cmd — plan

**Status:** complete — exporter under `scripts/01_*.py`; figures gathered into `ch33_populations`.


## Goal

One young association (Upper Scorpius) cone: candidates at least $1\,\mathrm{mag}$ above the field main sequence. The cool faint majority can still meet a $\sim 10\,\mathrm{Myr}$ cool-boundary bend; the bright blue minority cannot. Bend ages live in the handbook section built from `ch34_young.tex`.

## Data

- Cone ADQL on `gaiadr4.gaia_source` around Upper Sco; cache under `{GAIA_DS_CACHE_ROOT}/08-03-young-association-cmd/`.
- Membership heuristic: parallax + proper-motion window (literature-scale values in Notes).

## Sections

1. Cone fetch + membership cuts.
2. CMD of candidates vs field cone; note stars above the MS.
3. Credits; no isochrone fit.

## Out of scope

Full membership lists; isochrone fitting; accretion diagnostics.
