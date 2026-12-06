# 09-01-pulsators-cmd — plan

**Status:** complete — exporter wired; Part IV chapter — variability tables ⋈ `gaia_source`.

## Goal

Place Cepheids and RR Lyrae on the absolute-magnitude CMD and sketch a period–luminosity diagram using DR4 `vari_*` periods.

## Data

- `gaiadr4.vari_cepheid` and `gaiadr4.vari_rrlyrae` joined to `gaiadr4.gaia_source`.
- Cache under `{GAIA_DS_CACHE_ROOT}/09-01-pulsators-cmd/`.
- Cuts: $\varpi/\sigma_\varpi \ge 5$, $\varpi > 0.2$ mas, finite `pf`.

## Sections

1. Fetch / load joined pulsator sample; state cuts.
2. Overlay on POC field CMD; $M_G$ vs $\log P$.
3. Notes: not a fitted P–L; selection bias.

## Out of scope

Calibrated P–L fits; full light curves / DataLink time series; all variability classes.
