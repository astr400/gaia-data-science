# 14-01-tge-vs-stellar-extinction — plan

**Status:** complete — Phase-7 TGE map vs stellar $A_0$ teaser.

## Goal

Compare Gaia Total Galactic Extinction (TGE) map $A_0$ (total column) to
GSP-Phot stellar $A_{0,\star}$. Show where they **diverge**: dust beyond the
star, and why TGE must not silently replace $A_G$ / $A_{0,\star}$ for nearby
disk stars.

## Data

- Two-step: `gaiadr4.gaia_source` ⋈ `gaiadr4.ap_xp`, then
  `total_galactic_extinction_map_opt` HEALPix-9 chunks joined locally
  (`source_id // 2**35 // 64`). Archive aborts heavy 3-way TOP joins.
- Cache under `{GAIA_DS_CACHE_ROOT}/14-01-tge-vs-stellar-extinction/`.

## Sections

1. Observe map vs stellar $A_0$ on the sky.
2. Diverge: $A_{0,\star}$ vs $A_{0,\mathrm{TGE}}$ off 1:1; residual vs $b$.
3. Notes: TGE is 2D total-column (extragalactic use case); not a 3D dust cube.

## Out of scope

External Bayestar / SFD 3D cubes; DataLink spectra; claiming $A_G \equiv A_0$.
