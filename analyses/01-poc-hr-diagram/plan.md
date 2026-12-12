# 01-poc-hr-diagram — plan

## Goal

Proof-of-concept Gaia DR4 colour–magnitude diagram from a representative `gaia_source` sample, plus selection diagnostics and a LaTeX concept writeup.

## Data

- Table: `gaiadr4.gaia_source`
- Fetch: `uv run fetch-gaia-sample --max-new-chunks N` (stratified TOP per `random_index` band; cache under `{GAIA_DS_CACHE_ROOT}/01-poc-hr-diagram/chunks/`)
- Target: ~250–500k filtered rows (achieved ~270k)
- Skills: [gaia-dr4-access](../../.cursor/skills/gaia-dr4-access/SKILL.md), [gaia-representative-sample](../../.cursor/skills/gaia-representative-sample/SKILL.md), [gaia-hr-cmd](../../.cursor/skills/gaia-hr-cmd/SKILL.md)
- Caveat: within-band TOP can imprint sky structure; plot footprint

## Deliverables

1. Notebook: `notebooks/01-poc-hr-diagram.ipynb` (exploration).
2. Handbook: `writeups/handbook/main.tex` Figures → `img/`; handbook `uv run build-handbook`.
3. Exporter: `scripts/01_cmd_figures.py` → `writeups/handbook/figures/` (via gather).

## Sections (notebook + writeup)

1. Load cache / manifest; state selection function.
2. Derive `absolute_g_mag`; summary stats.
3. Density CMD ($M_G$ vs $BP-RP$) with qualitative ridges; threshold EDA panels (strict poe, high RUWE, local volume).
4. Sky footprint; Notes on selection bias.

## Out of scope

Epoch/DataLink products, AP table joins, extinction-corrected CMD.
