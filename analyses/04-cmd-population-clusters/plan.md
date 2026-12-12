# 04-cmd-population-clusters — plan

## Goal

Astrophysics-informed CMD **sequence discovery**: known ridges (MS, RC, RGB, WD, binary proxy), HDBSCAN for elongated structure, residual overdensities for candidates. $k$-means is a **foil** only — not the primary tool for mass/age/metallicity (those are latent on `gaia_source`).

## Data

- Parent: `{GAIA_DS_CACHE_ROOT}/01-poc-hr-diagram/` (~270k).
- Prefilter: `apply_cmd_exploration_cuts` (default `poe≥10`, `RUWE≤1.4`).

## Method

1. **MS ridge** — modal $M_G$ per colour bin; known labels via ridge proximity + CMD boxes.
2. **HDBSCAN** — standardized $(\mathrm{BP}-\mathrm{RP},\,M_G)$ (+ light RUWE weight); explicit noise.
3. **Residuals** — density after masking known sequences; flag ~0.75 mag binary-sequence candidates.
4. **$k$-means foil** — PCA of mixed CMD+quality features; shows why spherical clustering slices the MS.

## Deliverables

- Notebook: ridges → HDBSCAN → residuals → foil.
- Exporter → `writeups/handbook/figures/`; LaTeX writeup on latent parameters and ridge geometry.

## Non-goals

Claimed $M$, age, $[\mathrm{Fe}/\mathrm{H}]$; supervised catalogue classifiers; OpenCV on sky/DSS; wholesale AP/XP joins.
