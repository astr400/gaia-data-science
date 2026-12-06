# 18-01-kinematic-density

**Status:** exploration — not in the Gaia handbook.

## Goal

Compare a stated proper-motion window with HDBSCAN on the same local-volume stars.

## First principle

Hyades-like window copied from `08-02-moving-groups-kinematics` (not refit):

$$
15 < \varpi < 30,\quad 80 < \mu_{\alpha*} < 140,\quad -60 < \mu_\delta < 0
$$

in mas and $\mathrm{mas\,yr}^{-1}$.

## Second estimator

HDBSCAN on standardized `(pmra, pmdec, parallax)`. Noise label kept. `min_cluster_size = 40`.

## Data

Volume-limited parent `03-volume-limited-cmd` (no new TAP fetch).

## Reading

Extra HDBSCAN clumps are candidates, not named moving groups. A component that only redraws the window is a cut.

## Notes

- CPU only.
- The window is a didactic box, not a membership list.

## Result

HDBSCAN does not recover the window. All 259 window stars are noise (`min_cluster_size = 40`). The three clusters sit near $\varpi \approx 10.5\,\mathrm{mas}$, outside the box. Verdict: **support** — the density model and the window disagree, so the comparison stays. CPU, $1.9\,\mathrm{s}$.
