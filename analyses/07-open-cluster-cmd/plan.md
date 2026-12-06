# 07-open-cluster-cmd — plan

## Goal

Pleiades open-cluster CMD with Gaia parallaxes and **didactic isochrone overlays** (50 / 100 / 150 Myr, solar [Fe/H]). Teach turnoff / MS morphology in isochrone language **without** $\chi^2$ age fitting.

## Data

- Cone + membership cache: `{GAIA_DS_CACHE_ROOT}/07-open-cluster-cmd/` (`pleiades_cone.parquet`, `gaia_source_sample.parquet`).
- Membership heuristic: parallax + proper-motion window (literature-scale values in Notes).
- Isochrone overlays: `common/data/isochrones/mist_like_solar_gaia_50_100_150myr.csv` via `gaia_common.isochrones`.

## Deliverables

1. Notebook `notebooks/07-open-cluster-cmd.ipynb`
2. Exporter `scripts/01_cluster_isochrone_figures.py` → writeup figures (members+overlays; volume-limited field contrast)
3. LaTeX writeup

## Non-goals

Bayesian membership; free-[Fe/H]/age fitting; extinction-corrected CMD; GPU; multi-cluster survey.
