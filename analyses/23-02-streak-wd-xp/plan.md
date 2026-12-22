# 23-02-streak-wd-xp

**Status:** exploration — not in the Gaia handbook. Follows `23-01-kiel-gspphot-artefacts`.

## Gap

`23-01` found a thin streak in the GSP-Phot Kiel diagram ($T_{\mathrm{eff}}$ 6495–6500 K,
$\log g\approx1.1$, $[\mathrm{M/H}]\approx-2.2$): 96% of its 1,450 stars are CMD white
dwarfs, pinned to the same solution whatever their colour. The share of hot white
dwarfs (BP−RP < 0.7) that land in the streak rises with $G$: 6% below $G=17$, 22% at
17–18, 52% at 18–19, ~81% at 19–20. GSP-Phot has no white-dwarf models, so the
question is what the XP spectra themselves show.

## Baseline

GSP-Phot labels and observed colour from the `23-01` sample.

## Second view

XP mean spectra (DataLink `MEAN_SPECTRUM_XP`, DR4) converted to sampled,
flux-calibrated spectra (336–1020 nm) with GaiaXPy, for four groups:
`streak_wd`, `hot_wd` (BP−RP < 0.7, outside the streak), `cool_wd` (0.7–1.0),
and `ms_6500`, a control of 6500 K dwarfs (the solution the streak was given;
not magnitude-matched, since no such dwarf fainter than $G\approx17$ passes the
parallax cut).

## Data

`scripts/00_fetch_xp.py` (compute host) → `{GAIA_DS_CACHE_ROOT}/23-02-streak-wd-xp/`
(`groups.parquet`, `xp_coefficients.parquet`, per-batch cache). Figures:
`scripts/01_xp_figures.py` (`uv sync --group xp`) → `img/` + `img/summary.json`.

## Reading (stated before the spectra)

- **Calibration sane:** support if XP blue/red colour correlates with observed BP−RP
  at $r\geq0.9$ across groups (GaiaXPy 3.0 was built for DR3 bases).
  Judged on spectra with S/N > 5; first 50 spectra showed the outliers are all S/N ≈ 1.
  (Amended after the first batch, before the full download.)
- **Streak ≠ 6500 K dwarfs:** support if the streak median spectrum differs from the
  control beyond the control's 16–84% band over most of 400–900 nm.
- **Hydrogen white dwarfs present:** support if ≥30% of `hot_wd` with
  $\mathrm{S/N}>20$ exceed H$\beta$ depth 0.10.
- **Streak is a noise attractor:** support if streak spectra have lower median S/N
  than `hot_wd` at matched colour.

## Out of scope

Fitting white-dwarf model atmospheres; external white-dwarf catalogue cross-match
(possible next step); RVS spectra.
