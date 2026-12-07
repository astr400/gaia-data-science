# 19-14-cmd-population-sbi

**Status:** exploration — not in the Gaia handbook.

## Avenue

2–3 populations — SBI / forward modeling; separates $f_b$, age, reddening.

## Goal

Simulate a toy CMD controlled by $(f_b, \Delta_{\mathrm{age}}, E)$, compare closed-form summary inversions with an amortized neural posterior, then apply both to a real MS box.

## First principle

Closed-form estimators from CMD summaries:

- $\hat f_b$: fraction brighter than the MS ridge by $\geq 0.6\,\mathrm{mag}$
- $\hat E$: median $(BP-RP)$ minus a fixed unreddened colour
- $\hat\Delta_{\mathrm{age}}$: median $M_G$ residual vs a fixed ridge

These estimators are intentionally degenerate (reddening brightens colour and shifts $M_G$).

## Second estimator

Simulate catalogues from known $(f_b, \Delta_{\mathrm{age}}, E)$; train a small torch network on summary statistics → parameters (amortized point posterior). Report calibration on held-out sims; apply to the field MS box.

## Data

Simulations on the fly; real summaries from `01-poc-hr-diagram` MS box. No new TAP fetch. Optional `sbi` package **not** required.

## Reading

If the net recovers simulated parameters better than closed-form (lower MAE) while closed-form confuses $E$ and $\Delta_{\mathrm{age}}$ → **support**. If both fail equally on sims → **cut**. Real-data application is illustrative only (misspecification stated).

## Notes

- GPU via `resolve_device`.
- Not a claim of true binary fraction or age for the field.

## Result

Neural amortized posterior (CUDA) cuts $f_b$ MAE 0.31→0.06 and age MAE 0.21→0.05 on held-out sims; median-colour $E$ was already easy for closed-form. Real MS-box numbers are clipped / illustrative under misspecification. Verdict: **support**.
