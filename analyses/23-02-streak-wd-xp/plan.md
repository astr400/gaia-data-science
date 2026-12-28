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
- **Streak spectra = other hot WDs at fixed colour** (added after 650 spectra, before
  the new figure was drawn; the all-colour medians mix in a colour difference, as
  streak median BP−RP is 0.13 vs −0.04): in BP−RP bins of 0.15 mag from −0.45 to 0.60,
  support if, in every bin with ≥5 spectra per group, ≥90% of 400–900 nm pixels have
  |streak median − other median| ≤ 2σ (bootstrap of the medians). Figure
  `xp_colour_matched.png`.
- **Balmer strength and the streak fraction** (added after 850 spectra, before the
  test was run; motivated by the streak fraction peaking at BP−RP 0–0.3). Sample:
  `streak_wd` + `hot_wd` with BP−RP < 0.7. Logistic models of streak membership, all
  with $G$ and $G^2$; colour as 7 BP−RP bins (edges −0.3, −0.15, 0, 0.15, 0.3, 0.45).
  - *Q1, Hβ predicts membership at fixed colour and $G$:* support if adding Hβ depth
    to (G + colour bins) passes a likelihood-ratio test at p < 0.01 **and** its
    coefficient is positive with a 95% bootstrap interval excluding 0.
  - *Q2, Hβ explains the colour peak:* compare the spread (max − min) of the colour-bin
    log-odds with and without Hβ. Explains if the spread shrinks ≥ 50%; partly if
    20–50%; no if < 20%. Report the LR test of colour bins given (G + Hβ) alongside.
  - Sensitivity: repeat on S/N > 5 (Hβ depth noise biases the Hβ coefficient toward 0)
    and with Hα depth in place of Hβ. Script `02_balmer_streak_test.py`.

## Verdicts (full sample, 2,943 of 2,943 spectra, 2026-12-23)

- **Calibration sane:** support. $r=0.985$ for the 1,771 spectra with S/N > 5.
- **Streak ≠ 6500 K dwarfs:** support. The streak median lies outside the control's
  16–84% band over 98% of 400–900 nm.
- **Hydrogen white dwarfs present:** support. 73% of the 133 `hot_wd` with S/N > 20
  exceed Hβ depth 0.10.
- **Streak is a noise attractor:** mixed. Streak S/N is lower than `hot_wd` in the four
  bins with BP−RP < 0.15 (5–6 against 10–15), but higher in the three redder bins.
- **Streak spectra = other hot WDs at fixed colour:** no support as stated. Five of
  seven bins pass (90–96% of pixels within 2σ); BP−RP 0.30–0.45 (76%) and 0.45–0.60
  (71%) fail, with the streak median fainter beyond ~650 nm. The first 400 spectra had
  passed every bin tested. The `hot_wd` spectra in the failing bins are also noisier.
- **Q1, Hβ predicts membership:** support by the stated test (p = 1e-4, 95% interval
  0.005 to 0.043 per 0.1 depth), but not robust: no support at S/N > 5 (p = 0.69) or
  with Hα (p = 0.007, negative coefficient).
- **Q2, Hβ explains the colour peak:** no. The spread shrinks by 1%.

## Out of scope

Fitting white-dwarf model atmospheres; external white-dwarf catalogue cross-match
(possible next step); RVS spectra.
