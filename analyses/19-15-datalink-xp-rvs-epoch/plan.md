# 19-15-datalink-xp-rvs-epoch

**Status:** exploration — DataLink spectra still 503; TAP `xp_summary` fallback complete.

## Avenue

Deeper catalogue products — XP/RVS coefficient spectra and epoch light curves via DataLink.

## Goal

1. Probe DataLink `MEAN_SPECTRUM_XP` for a tiny source set; record reachability.
2. While DataLink is down, join TAP `gaiadr4.xp_summary` to `ap_xp` / `gaia_source` and compare spectrum-fit hygiene (χ², blended transits, $n$ bases) to GSP-Phot labels.

## First principle

Pipeline labels alone (`teff_gspphot`, $A_{0,\star}$) from `11-01`.

## Second estimator

`xp_summary` measurement-adjacent metrics on the same stars. DataLink continuous coefficients when the endpoint returns 200.

## Data

`11-01-ap-xp-teaser` source ids → TAP join (cached). No wholesale spectrum download.

## Reading

If `xp_summary` hygiene tracks (or diverges from) GSP-Phot scatter → **support** for needing measurement-level products. DataLink success would upgrade the module; persistent 503 keeps the fallback.

## Notes

- Epoch photometry / XP epoch tables probed; empty for the bright test ids used here.

## Result

DataLink `MEAN_SPECTRUM_XP` still **503**. TAP `xp_summary` join returned $N=200$; BP bases correlate with $T_{\mathrm{eff}}$ (0.20). Verdict: **support** (avenue stays open; fallback usable until DataLink recovers).
