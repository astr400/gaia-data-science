# 02-01-interactive-cmd — plan

## Goal

Interactive colour–magnitude explorer: sliders over **selection / quality** parameters that reshape the Gaia CMD. Mass and radius ratios are not on `gaia_source`; useful knobs are $\varpi/\sigma_\varpi$, RUWE, parallax floor, $G$ limit, colour error, and $|b|$.

## Data

- Reuse `{GAIA_DS_CACHE_ROOT}/01-poc-hr-diagram/` filtered sample (~270k).
- Helper: `gaia_common.cmd_filters.apply_cmd_exploration_cuts`.

## Deliverables

1. Notebook `notebooks/02-01-interactive-cmd.ipynb` with `ipywidgets` + live density CMD.
2. Short LaTeX writeup documenting the slider physics / selection meaning.
3. Static export figure under `writeups/handbook/figures/` (default slider state).

## Sliders

| Control | Column / derived | Effect on CMD |
| --- | --- | --- |
| `parallax_over_error_min` | `parallax_over_error` | drops faint / distant / noisy $\varpi$ |
| `ruwe_max` | `ruwe` | removes likely blends / binaries |
| `parallax_min_mas` | `parallax` | volume limit ($d < 1000/\varpi$) |
| `g_mag_max` | `phot_g_mean_mag` | magnitude-limited bright end |
| `colour_error_max` | BP/RP flux S/N → $\sigma_{\mathrm{BP-RP}}$ | cleans red/faint end |
| `abs_b_min_deg` | `|b|` | high-latitude vs plane dust |
| `bp_rp` range | `bp_rp` | colour window |
| hexbin `gridsize` / `mincnt` | display only | density rendering |

## Out of scope

True $q=M_2/M_1$ or $R_2/R_1$ (needs NSS / AP products); extinction-corrected CMD.
