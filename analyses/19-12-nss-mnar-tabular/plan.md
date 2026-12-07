# 19-12-nss-mnar-tabular

**Status:** exploration — not in the Gaia handbook.

## Avenue

5.3 NSS — MNAR tabular models; imputing null RUWE fabricates astrometry.

## Goal

Compare complete-case RUWE analyses with median-imputed RUWE when predicting `solution_type` / high-period labels.

## First principle

Complete-case only: drop rows with null RUWE; logistic / counts of RUWE$>1.4$ by `solution_type`.

## Second estimator

Median-impute RUWE within the full table, then the same model. Show how Orbital / AstroSpectroSB1 (near-total RUWE missingness) acquire fabricated RUWE mass.

## Data

`16-01-nss-solution-census` `nss_all_types.parquet`. No new TAP fetch.

## Reading

Large shift in Orbital RUWE$>1.4$ fraction or classifier reliance on imputed RUWE → **support**. Imputation changes nothing → **cut**.

## Notes

- Does not invent a correct RUWE; demonstrates the failure mode.
