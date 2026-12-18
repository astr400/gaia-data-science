---
name: gaia-ml-exploration
description: >-
  Scaffolds Gaia Open-avenue ML explorations (baseline-first, calibration,
  HEALPix block splits, optional CUDA). Use when adding analyses/19-* or
  extending analyses/18-*, reliability diagrams, or GPU torch fits.
---

# Gaia ML exploration

**Follow** [`STYLE.md`](../../../STYLE.md) and Open-avenue norms in
[`writeups/handbook/conclusion.tex`](../../../writeups/handbook/conclusion.tex). Tracker:
[`reports/course-concept-roadmap.md`](../../../reports/course-concept-roadmap.md).

Exploration modules **do not** feed `writeups/handbook/` gather / `_FIGURE_ANALYSES`
unless a later human decision promotes a result.

## Norms

1. **Baseline-first** — beat a stated physical rule (box cut, RUWE threshold,
   Wesenheit slope, linear boundary) before claiming ML gain.
2. **Calibration over accuracy** — reliability diagrams and Brier scores
   whenever probabilities feed population inference; confusion alone is not
   enough for supervised modules.
3. **Spatial honesty** — prefer `gaia_common.ml_splits.healpix_block_folds`
   over random row splits when sky / dust / scanning law can leak.
4. **Support or cut** — if the second estimator only redraws the baseline,
   verdict is `cut`; record it in `img/summary.json`.

## Scaffold

```text
analyses/19-SS-slug/
├── plan.md
├── notebooks/19-SS-slug.ipynb
├── scripts/explore_figures.py
└── img/   # figures + summary.json (not gathered)
```

- Exporter name: `explore_figures.py` (not `01_*.py` handbook exporters).
- Notebook: short concept markdown; call the exporter via `runpy` (see `18-03`).
- Code names: `parallax`, `absolute_g_mag`, `bp_rp`.
- Paths: `analysis_paths("<id>", namespace=globals())`.

## Helpers

| Module | Use |
| --- | --- |
| `gaia_common.ml_device.resolve_device` | CUDA only after capability ≥12 + finite matmul |
| `gaia_common.ml_splits` | `source_id_to_healpix`, `healpix_block_folds`, `random_folds` |
| `gaia_common.ml_metrics` | `brier_score`, `reliability_curve`, `plot_reliability` |

Extras: `uv sync --group gpu` (torch cu128). `dust` (dustmaps + healpy for SFD) is a default group, installed by plain `uv sync`. CPU fallback must still run. DataLink XP spectra: `gaia_common.datalink.probe_mean_spectrum_xp` (often 503 — use TAP `xp_summary` fallback as in `19-15`).

## Parent caches (reuse; no wholesale TAP)

| Cache | Typical avenue |
| --- | --- |
| `01-poc-hr-diagram` | field CMD, block CV, design variance |
| `03-volume-limited-cmd` | blended, kinematics, LF |
| `05-ruwe-binary-cmd` / `04-…` | photometric binaries |
| `07` / `08-03` | cluster / association 5D |
| `10` / `11` / `12` / `14` | dereddening, Spec, $\Delta A_0$ |
| `15` / `16` / `17` | variability, NSS, chemistry |

## `summary.json` contract

```json
{
  "device": "cpu|cuda|cpu-numpy",
  "device_note": "…",
  "elapsed_s": {},
  "n": 0,
  "verdict": "support|cut",
  "avenue": "1.1 block CV"
}
```

Defer to [notebook-style](../notebook-style/SKILL.md),
[gaia-representative-sample](../gaia-representative-sample/SKILL.md),
[gaia-hr-cmd](../gaia-hr-cmd/SKILL.md).
