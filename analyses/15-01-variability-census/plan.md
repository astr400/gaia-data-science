# 15-01-variability-census — plan

**Status:** complete — Phase-8 multi-class variability census (TOP teaching joins).

## Goal

Expand beyond Cepheid + RR Lyrae: place eclipsing binaries, YSOs, and flaring
stars on the same absolute-magnitude CMD. Classes **diverge** in locus; periods
(where published) are the specialised product.

## Data

- `vari_cepheid`, `vari_rrlyrae`, `vari_eclipsing_binary`, `vari_yso`,
  `vari_flaring_star` ⋈ `gaia_source` (TOP subsets).
- Cache under `{GAIA_DS_CACHE_ROOT}/15-01-variability-census/`.

## Sections

1. Observe field CMD; overlay class selections.
2. Diverge: class counts and distinct CMD loci; P–L sketch for periodic classes.
3. Notes: still TOP subsets; DataLink epoch light curves deferred (endpoint down).

## Out of scope

Full DR4 variability census; DataLink epoch photometry / XP spectra while the
archive DataLink service is unreachable; calibrated multi-class P–L fits.
