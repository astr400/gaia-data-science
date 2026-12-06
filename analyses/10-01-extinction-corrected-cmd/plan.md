# 10-01-extinction-corrected-cmd — plan

**Status:** complete — Phase-4 extinction correction using catalogue `ag` / `ebpminrp`.

## Goal

Compare observed vs extinction-corrected CMDs using published Gaia $A_G$ and $E(\mathrm{BP}-\mathrm{RP})$.

## Data

- Dedicated TAP strips from `gaiadr4.gaia_source` requiring `ag` and `ebpminrp` non-null.
- Cache under `{GAIA_DS_CACHE_ROOT}/10-01-extinction-corrected-cmd/`.

## Sections

1. Load sample; define $M_{G,0}=M_G-A_G$ and $(\mathrm{BP}-\mathrm{RP})_0$.
2. Side-by-side observed vs corrected density CMDs; $A_G$ / excess histograms.
3. Notes: published values only; requiring them is a selection.

## Out of scope

External 3D dust maps; XP/AP spectral fits; claiming a unique true $A_V$.
