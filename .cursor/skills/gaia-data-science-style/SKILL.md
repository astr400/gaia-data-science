---
name: gaia-data-science-style
description: >-
  Applies gaia-data-science house style: numbered analyses, handbook PDF,
  findings brief, and research paper. Use when scaffolding analyses, notebooks,
  plan.md, or editing writeups/handbook/, writeups/brief/, or writeups/paper/.
---

# Gaia data-science style

**Follow** [`STYLE.md`](../../../STYLE.md).

## Split

- `analyses/<NN>-…/` — notebooks, scripts, `img/` (no LaTeX PDF).
- `writeups/handbook/` — Gaia Data Analysis Handbook (`uv run build-handbook` → `writeups/handbook/main.pdf`).
- `writeups/brief/` — findings TLDR (`uv run build-brief` → `writeups/brief/main.pdf`; reuses `writeups/handbook/figures/`).
- `writeups/paper/` — research article (`uv run build-paper` → `writeups/paper/main.pdf`).

## Handbook map (five parts)

| Part | Sections | Driving analyses |
| --- | --- | --- |
| I Foundations & sample hygiene | `ch11`–`ch14` → 1.1–1.4 | `01-poc`, `02-02` |
| II Populations & binaries | `ch21`–`ch23` → 2.1–2.3 | `04`, `05`, `03` |
| III Galactic context | `ch31`–`ch34` → 3.1–3.4 | `06`, `07`, `08-01`, `08-03` |
| IV Parameters & chemistry | `ch41`–`ch44` → 4.1–4.4 | `10`–`14`, `17` |
| V Time-domain & variability | `ch51`–`ch53` → 5.1–5.3 | `15`, `09`, `16` |

## Scaffolding checklist

1. Id: `NN-slug` or `NN-SS-slug`.
2. `plan.md` + `notebooks/<id>.ipynb` (valid JSON; escape `\` in markdown).
3. Exporter `scripts/01_*.py` → `paths.img_dir`.
4. Register id in `gaia_common.build_writeup._FIGURE_ANALYSES`.
5. Add gather rows in `writeups/handbook/scripts/01_gather_figures.py`.
6. Point the matching `writeups/handbook/chPS_*.tex` at the gathered dest names.
7. Code names: `parallax`, `absolute_g_mag`, `bp_rp`.
8. Paths: `analysis_paths("<id>", namespace=globals())`.

## Handbook anti-bleed (when touching writeups/handbook/)

- Field-parent sampling is HEALPix level-8 cluster; do not reintroduce `random_index` window language in Part openers.
- Figure titles: `Gaia DR4 field CMD`, never `POC`.
- Handbook prose names companion modules, not filesystem globs or `writeups/handbook/figures/`.
- Colophon: full ESA/DPAC credit block (see [tex-writeup-style](../tex-writeup-style/SKILL.md)).
- After regenerating figures, refresh Sample Card $N$ / flag cuts in the same PR as the exporter output.
- Explore / guide voice — not “teach”, not prompt constraints copied into frontmatter.

Also: [notebook-style](../notebook-style/SKILL.md), [tex-writeup-style](../tex-writeup-style/SKILL.md).
