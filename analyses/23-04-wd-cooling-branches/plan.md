# 23-04-wd-cooling-branches

**Status:** complete. R0 cut, then R0b and R2–R3 support, **R1 cut**, R4 not detected.
Exploration, not in the Gaia handbook. Follows `23-03-wd-chromaticity-oddballs`.

## Prompt

Within 100 pc the white dwarf cooling sequence splits into two branches (A, brighter;
B, fainter at the same BP−RP), first shown with Gaia DR2
([Gaia Collaboration 2018](https://arxiv.org/abs/1804.09378)). Hydrogen atmospheres
dominate A. The B branch is linked to helium-rich atmospheres, but pure-helium models do
not reproduce it. [Bergeron et al. 2019](https://arxiv.org/abs/1904.02022) showed that
extra electron donors in helium atmospheres (hydrogen, carbon or metals) give more
reasonable masses for cool non-DA stars. Carbon dredged up below the optical detection
limit is proposed to explain the split by
[Blouin et al. 2023](https://arxiv.org/abs/2305.02827), who argue that hydrogen cannot be
the dominant cause, and by [Camisassa et al. 2023](https://arxiv.org/abs/2305.02110).

## Question

Does the composition of the two branches, as XP sees it, match the helium-rich
explanation of branch B? Is there a C2 signal in B-branch stars that show none one by one?

**This cannot decide between trace hydrogen and trace carbon.** Both are expected to be
mostly invisible at XP resolution. A carbon non-detection is the expected result and is
not evidence against carbon.

## Sample

From `23-03` `features.parquet` (no new queries): `in_volume` (100 pc), parallax S/N ≥ 20,
RUWE < 1.4, 9 < $M_G$ < 16. Branches are fitted over 0.1 ≤ BP−RP < 0.7 in six bins of
0.1 mag. Spectral tests also require `hygiene_pass` and XP S/N tier A (≥ 10). No
extinction correction. This is not a complete census.

## Baseline and second view

- **Baseline:** branch from CMD position. In each color bin, a two-component Gaussian
  mixture in $M_G$, after removing the linear color trend inside the bin. A star is `A` or
  `B` if its posterior is ≥ 0.9, otherwise `ambiguous`.
- **Second view:** XP line features and published spectral types (O'Brien et al. 2024,
  Hollands et al. 2026).

BP−RP and $M_G$ come from the same BP/RP light as the XP spectra, so the two views are not
independent. Published types are the only independent check. A and B stars at the same
BP−RP do not have the same effective temperature.

## Readings (stated before any spectral test)

Written on 2027-01-02, after seeing the CMD of this sample (the split is why the analysis
exists), so R0 is not blind. No spectra or spectral types had been compared by branch.
`23-03` results on XP quality and population colors were known.

| Id | Test | Support if | Otherwise |
| --- | --- | --- | --- |
| R0 | Two branches exist | two components beat one by $\Delta$BIC > 10, with means ≥ 0.2 mag apart, in ≥ 4 of 6 bins | stop |
| R1 | Labeled composition (all assigned stars with a type) | DA fraction of A ≥ 0.85 **and** non-DA fraction of B ≥ 0.60 | cut; report both fractions |
| R2 | XP Hβ depth separates DA from non-DA (labeled, tier A) | ROC AUC ≥ 0.80 | XP cannot type unlabeled stars; skip R3 |
| R3 | Unlabeled tier A stars | median Hβ depth (A − B), matched in color, ≥ half the labeled (DA − non-DA) difference | cut |
| R4 | Stacked C2 (470, 516 nm) in B stars that are not DQ and have no individual C2 dip | stacked deficit ≥ 5 bootstrap σ **and** deeper than in control windows (620, 690 nm) | report an upper limit; no conclusion on carbon |

- `DA`: type starts with `DA`, including `DAZ`. `non-DA`: `DB`, `DC`, `DQ`, `DZ`.
  `DX` and uncertain (`:`) types are left out and counted.
- R1 and R2 need ≥ 20 labeled stars on each side; otherwise `not established`.
- Report R1–R4 per color bin as well as pooled. The verdicts use the pooled values.
- Changes made after seeing results are listed as such and do not change a verdict.

## Results (2027-01-02, `01_branches.py`)

| Bin (BP−RP) | N | ΔBIC | Separation (mag) | R0 bin |
| --- | --- | --- | --- | --- |
| 0.1–0.2 | 628 | 155.9 | 0.43 | pass |
| 0.2–0.3 | 718 | 29.9 | 0.57 | pass |
| 0.3–0.4 | 813 | 71.0 | 0.53 | pass |
| 0.4–0.5 | 984 | 0.3 | 0.51 | fail |
| 0.5–0.6 | 1,164 | 3.3 | 0.45 | fail |
| 0.6–0.7 | 1,181 | −24.2 | 0.25 | fail |

**R0: cut** (3 of 6 bins; 4 needed). R1–R4 are therefore not run.

Diagnosis, made after seeing the result. It does not change the verdict.

- Residual histograms look two-peaked by eye in the first five bins, including two that fail.
- The two-Gaussian model has no term for the wings and extra bumps in $M_G$. In bin 0.1–0.2
  the narrow A ridge ends up `ambiguous` and one broad component, labeled `B`, takes stars
  both above and below it. **Do not use `branches.parquet` for composition tests.**
- A possible revision (R0b) is two Gaussians plus a flat background. It would need its own
  reading, written before it is run. No spectra or types have been compared by branch, so
  R1–R4 would still be blind.

## R0b and test definitions (written 2027-01-02, before R0b or any spectral test was run)

Informed by the photometry and the R0 diagnosis; blind to spectra and types by branch.

- **R0b:** per bin, two Gaussians plus a flat background over the ±1 mag window, against one
  Gaussian plus the same background. Same thresholds as R0 ($\Delta$BIC > 10, separation
  ≥ 0.2 mag, ≥ 4 of 6 bins). Stars get `A`/`B` only in passing bins, at posterior ≥ 0.9.
- **Hβ depth:** 1 − (mean flux 474–498 nm) / (linear continuum at that wavelength, through
  mean fluxes of 440–455 and 520–540 nm).
- **Color matching (R1–R3):** per-bin medians, combined with weights min($n_1$, $n_2$).
- **R4 windows** (window; sidebands, nm): C2 470 (458–474; 440–450, 490–500), C2 516
  (505–520; 490–500, 530–545), control 620 (612–628; 595–605, 635–645), control 690
  (682–698; 665–675, 705–715). Median stack, 2,000 bootstraps. Support if either C2 window is
  ≥ 5σ and deeper than both controls. A linear continuum does not remove smooth curvature,
  so a pass would need a comparison stack before being believed.

## Scripts

| Script | Job | State |
| --- | --- | --- |
| `01_branches.py` | Sample, per-bin mixture, R0, `branches.parquet`, CMD figure | written |
| `02_composition.py` | R1–R3 | written |
| `03_carbon_stack.py` | R4 | written |

`02` and `03` reuse `xp_sampled.npz` from `23-03` (GaiaXPy default bases, which ring).
Check R2 and R4 against the value-added bases before quoting them.

## Out of scope

Model-atmosphere fits, masses, cooling ages, the Q branch, handbook text.

## Results with R0b (2027-01-02)

| Id | Result | Verdict |
| --- | --- | --- |
| R0b | 6 of 6 bins pass (ΔBIC 62–159, separation 0.36–0.50 mag) | support |
| R1 | labeled: A is 98% DA (45 stars); B is 53% non-DA (178 stars), below the 60% required | **cut** |
| R2 | XP Hβ depth separates DA from non-DA, AUC 0.86 (128 + 95 stars) | support |
| R3 | untyped: Hβ depth A − B = 0.036, 0.58 of the labeled DA − non-DA difference (830 A, 2,195 B) | support |
| R4 | C2 not detected in 2,347 stacked B stars; all depths, controls included, are negative | not detected |

- Branch B is depleted in hydrogen-line stars relative to A, but it is a mixture: about half
  of its labeled members are DA.
- In bins 0.1–0.2 and 0.2–0.3 the B component is broad (σ ≈ 0.32 mag) and no star reaches
  the A threshold, so `B` there includes stars brighter than the A ridge. Bins 0.3–0.7 are
  clean. R1 is below 0.60 in every one of those clean bins.
- R4 depths are negative because the linear continuum does not follow spectral curvature.
  The test has little sensitivity and says nothing about carbon.
- Labels are mostly from the 40 pc sample; 3,240 of 3,464 assigned stars are untyped.
