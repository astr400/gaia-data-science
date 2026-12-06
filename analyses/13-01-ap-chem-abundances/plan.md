# 13-01-ap-chem-abundances — plan

**Status:** complete — Phase-6 `ap_chem` abundance teaser.

## Goal

Show elemental GSP-Spec abundances ($[\mathrm{Mg/Fe}]$, $[\mathrm{Ca/Fe}]$)
on the CMD and chemical plane, then where they **diverge** from bulk
$[\alpha/\mathrm{Fe}]$ and from each other.

## Data

- `gaiadr4.ap_chem` ⋈ `gaiadr4.ap_rvs` ⋈ `gaiadr4.gaia_source` (TOP teaching
  subset requiring published Mg).
- Cache under `{GAIA_DS_CACHE_ROOT}/13-01-ap-chem-abundances/`.

## Sections

1. Observe $[\mathrm{Mg/Fe}]$ on the CMD; $[\mathrm{Mg/Fe}]$ vs $[\mathrm{M/H}]$.
2. Diverge: $[\mathrm{Mg/Fe}]$ vs $[\alpha/\mathrm{Fe}]$; $[\mathrm{Ca/Fe}]$ vs $[\mathrm{Mg/Fe}]$.
3. Notes: requiring abundances is a bright RVS selection; not a full census.

## Out of scope

Full multi-element census; DataLink RVS spectra; claiming true birth abundances.
