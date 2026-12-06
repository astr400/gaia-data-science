# 09-02-nss-orbits-cmd — plan

**Status:** complete — exporter wired; Part IV chapter — NSS orbits vs RUWE proxy.

## Goal

Contrast DR4 `nss_two_body_orbit` solutions on the CMD with the Phase-1 RUWE$>1.4$ binary proxy.

## Data

- `gaiadr4.nss_two_body_orbit` ⋈ `gaiadr4.gaia_source`.
- Cache under `{GAIA_DS_CACHE_ROOT}/09-02-nss-orbits-cmd/`.
- POC sample for RUWE contrast.

## Sections

1. Fetch / load NSS join; period histogram.
2. Side-by-side CMD: high RUWE vs NSS orbits.
3. Notes: orbits ≠ RUWE; teaching TOP subset.

## Out of scope

Mass derivation from orbits; full NSS census; acceleration-only solutions as the primary demo.
