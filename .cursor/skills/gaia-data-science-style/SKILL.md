---
name: gaia-data-science-style
description: >-
  Applies gaia-data-science house style: numbered analyses vs single writeup PDF.
  Use when scaffolding analyses, notebooks, plan.md, or editing writeup/.
---

# Gaia data-science style

**Follow** [`STYLE.md`](../../../STYLE.md).

## Split

- `analyses/<NN>-…/` — notebooks, scripts, `img/` (no LaTeX PDF).
- `writeup/` — single course reader (`uv run build-writeup` → `writeup/main.pdf`).

## Reader map (five parts)

| Part | Sections | Driving analyses |
| --- | --- | --- |
| I Foundations & sample hygiene | `ch11`–`ch14` → 1.1–1.4 | `01-poc`, `02-02` |
| II Populations & binaries | `ch21`–`ch23` → 2.1–2.3 | `04`, `05`, `03` |
| III Galactic context | `ch31`–`ch34` → 3.1–3.4 | `06`, `07`, `08-01`, `08-03` |
| IV Parameters & chemistry | `ch41`–`ch43` → 4.1–4.3 | `10`–`14`, `17` |
| V Time-domain & variability | `ch51`–`ch53` → 5.1–5.3 | `15`, `09`, `16` |

## Scaffolding checklist

1. Id: `NN-slug` or `NN-SS-slug`.
2. `plan.md` + `notebooks/<id>.ipynb` (valid JSON; escape `\` in markdown).
3. Exporter `scripts/01_*.py` → `paths.img_dir`.
4. Register id in `gaia_common.build_writeup._FIGURE_ANALYSES`.
5. Add gather rows in `writeup/scripts/01_gather_figures.py`.
6. Point the matching `writeup/chPS_*.tex` at the gathered dest names.
7. Code names: `parallax`, `absolute_g_mag`, `bp_rp`.
8. Paths: `analysis_paths("<id>", namespace=globals())`.

Also: [notebook-style](../notebook-style/SKILL.md), [tex-writeup-style](../tex-writeup-style/SKILL.md).
