# 11-01-ap-xp-teaser — plan

**Status:** complete — Phase-4 AP/XP teaser via `gaiadr4.ap_xp`.

## Goal

Bridge the photometric CMD to GSP-Phot physical parameters ($T_{\mathrm{eff}}$, $\log g$, $[\mathrm{M/H}]$) derived from XP spectra.

## Data

- `gaiadr4.ap_xp` ⋈ `gaiadr4.gaia_source` (TOP teaching subset in a `random_index` window).
- Cache under `{GAIA_DS_CACHE_ROOT}/11-01-ap-xp-teaser/`.

## Sections

1. Load join; state that APs are model inferences.
2. CMD coloured by $T_{\mathrm{eff}}$; Kiel diagram; CMD coloured by $[\mathrm{M/H}]$.
3. Notes: not a complete AP census; priors/models matter.

## Out of scope

Full XP coefficient spectra / DataLink; GSP-Spec RVS abundances; claiming spectroscopic types as truth.
