# 23-01-kiel-gspphot-artefacts

**Status:** exploration — not in the Gaia handbook. Leaves `11-01-ap-xp-teaser` unchanged.

## Gap

The `11-01` Kiel diagram (GSP-Phot $T_{\mathrm{eff}}$ vs $\log g$, coloured by
$[\mathrm{M/H}]$) shows features that do not look like stellar evolution:

1. a hard-edged block at $T_{\mathrm{eff}}\approx 6000$–$7300$ K,
   $\log g\approx 2.5$–$3.5$, metal-rich;
2. a short streak at $\log g\approx 1.1$, $T_{\mathrm{eff}}\approx 6500$ K,
   $[\mathrm{M/H}]\approx -2$;
3. sharp edges and pile-ups at model-grid limits (a vertical wall at
   $6000$ K, a $\log g$ ceiling, the $[\mathrm{M/H}]$ upper bound).

The alpha-blended scatter also hides density: the last-drawn points set the colour.

## Baseline

Same selection and 1% level-8 HEALPix footprint as `11-01`, refetched with the
GSP-Phot best library (`libname_gspphot`), 16/84% posterior bounds, MCMC
diagnostics, $A_0$, $A_G$ and `absmag_g_gspphot`.

## Second view

Trace each feature to evidence that does not use the Kiel diagram itself:

- block → GSP-Phot $A_0$, Galactic latitude, observed CMD position, library;
- streak → observed CMD position (white-dwarf region $M_G>10$, $\mathrm{BP-RP}<1$);
- edges → best library and fine-binned marginals;
- all → posterior width (is the fit flagging its own failure?).

Then show the Kiel diagram as density and as median $[\mathrm{M/H}]$ per bin,
before and after stated cuts.

## Data

`gaiadr4.ap_xp` ⋈ `gaiadr4.gaia_source`, cached under
`{GAIA_DS_CACHE_ROOT}/23-01-kiel-gspphot-artefacts/` by `scripts/00_fetch_sample.py`.
Figures: `scripts/01_kiel_figures.py` → `img/` + `img/summary.json`.

## Reading (stated before the full fetch)

- **Block = extinction:** support if block median $A_0$ exceeds the same-$T_{\mathrm{eff}}$
  dwarf median by ≥2 mag and ≥75% of block stars lie at $|b|<10^\circ$.
- **Streak = white dwarfs:** support if ≥80% of streak stars sit in the CMD
  white-dwarf region.
- **Edges = library limits:** support if the $6000$ K wall is set by the `A`
  library's lower $T_{\mathrm{eff}}$ bound.
- **Posterior width as a filter:** cut if block / streak widths are not larger
  than the main-sequence median (narrow posteriors would not flag the failures).

## Follow-up: the $\log g\approx3.5$ edge for hot stars

`scripts/02_logg_edge.py` (6000–8000 K, $\varpi/\sigma_\varpi\geq10$). Neither library
has a bound at 3.5 (`A`: 2.5–4.5; MARCS: to 5.5). A comparison $\log g$ uses the
parallax luminosity ($M_G-A_G+BC_G$, Andrae et al. 2018) with GSP-Phot mass and
$T_{\mathrm{eff}}$. Shape is judged from the fine-binned marginals, not a bin ratio
(the counts rise steeply through 3.5 in both estimates).

## Follow-up: what the block and streak contain

`scripts/03_globs.py`. Block stars with GSP-Spec (RVS, from `12-01`, same footprint)
are compared star by star with their GSP-Phot solutions; the block is placed among
its observed-CMD neighbours at $|b|<10^\circ$; CMD white dwarfs are plotted as
GSP-Phot $T_{\mathrm{eff}}$ / $\log g$ against observed colour. The GSP-Spec subset
is brighter than the block as a whole (median $G$ 14.2 vs 15.8).

PARSEC isochrones ($\log\,$age 8.7–9.4, $[\mathrm{M/H}]=-0.5,0,+0.3$) are cached as
`parsec_isochrones.parquet`, fetched on the compute host with `ezpadova` (CMD web
service defaults; the PARSEC release was not pinned). `02_logg_edge.py` overlays them
when the file is present.

## Out of scope

Re-deriving parameters from XP spectra; GSP-Spec comparison (`12-01`); changing
`11-01` figures or handbook text.
