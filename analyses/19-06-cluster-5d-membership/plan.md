# 19-06-cluster-5d-membership

**Status:** exploration — not in the Gaia handbook.

## Avenue

3.2–3.4 clusters — 5D HDBSCAN / mixtures; hyperparameters move $N$ like binary cuts.

## Goal

Compare the handbook Pleiades parallax+PM window with 5D HDBSCAN on the cone, and show how membership $N$ moves with `min_cluster_size`.

## First principle

Didactic window from `07-open-cluster-cmd`:

$$
5.5 < \varpi < 9.5,\quad 10 < \mu_{\alpha*} < 30,\quad -55 < \mu_\delta < -35
$$

(mas, $\mathrm{mas\,yr}^{-1}$).

## Second estimator

HDBSCAN on standardized $(\ell, b, \varpi, \mu_{\alpha*}, \mu_\delta)$ over each cone. Sweep `min_cluster_size` $\in \{20,40,80,120,200\}$; keep the largest non-noise component as the cluster candidate. Optional 2-component GMM foil.

## Data

`07-open-cluster-cmd` `pleiades_cone.parquet` and `08-03-young-association-cmd` `upper_sco_cone.parquet`. No new TAP fetch.

## Reading

Overlap with the window plus $N(\theta)$ curve. Hyperparams that swing membership like a RUWE cut → **support**.

## Notes

- CPU HDBSCAN; not Bayesian membership.
