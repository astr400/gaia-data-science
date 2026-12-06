# 16-01-nss-solution-census — plan

**Status:** complete — Phase-9 NSS solution-type census (TOP per type).

## Goal

Expand beyond a single NSS TOP join: sample major `solution_type` families
separately and show they **diverge** in CMD locus, period distribution, and
RUWE$>1.4$ overlap. Orbital solutions correct the RUWE proxy — they are not
identical to it.

## Data

- `gaiadr4.nss_two_body_orbit` ⋈ `gaia_source` for Orbital, EclipsingBinary,
  SB1, AstroSpectroSB1, OrbitalAlternative (TOP teaching joins each;
  `OrbitalPoorlyConstrained` omitted — public TAP aborts that cut).
- Cache under `{GAIA_DS_CACHE_ROOT}/16-01-nss-solution-census/`.

## Sections

1. Observe types on the field CMD.
2. Diverge: counts, period densities, RUWE fraction by type.
3. Notes: still TOP subsets; not a full NSS download; DataLink deferred.

## Out of scope

Dynamical masses; full multi-million-row NSS download; acceleration-only
tables as the primary demo.
