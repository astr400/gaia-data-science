# 12-01-ap-rvs-gspspec — plan

**Status:** complete — Phase-5 GSP-Spec teaser via `gaiadr4.ap_rvs` (+ `ap_xp` compare).

## Goal

Show RVS-based GSP-Spec labels on the CMD / Kiel diagram, then where they
**diverge** from XP-based GSP-Phot on the same stars ($[\mathrm{M/H}]$,
$T_{\mathrm{eff}}$).

## Data

- `gaiadr4.ap_rvs` ⋈ `gaiadr4.gaia_source` ⋈ `gaiadr4.ap_xp` (optional
  `ap_chem`); TOP teaching subset in a `random_index` window.
- Cache under `{GAIA_DS_CACHE_ROOT}/12-01-ap-rvs-gspspec/`.

## Sections

1. Observe Spec $[\mathrm{M/H}]$ on the photometric CMD; Kiel by $[\alpha/\mathrm{Fe}]$.
2. Diverge: Phot vs Spec metallicity and $T_{\mathrm{eff}}$ off the 1:1 line.
3. Notes: requiring RVS+XP is a bright-star selection; not a full Spec census.

## Out of scope

Full RVS / XP DataLink spectra; full `ap_chem` abundance census; claiming either
pipeline as truth.
