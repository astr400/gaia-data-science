---
name: paper-tex
description: >-
  Applies research-paper LaTeX formatting (article class, captions, booktabs,
  natbib) for writeups/paper/. Use when editing that tree’s .tex files,
  preamble, floats, tables, or citations—not for handbook pedagogy under
  writeups/handbook/ or writeups/brief/.
---

# Paper TeX

**Follow** [`writeups/paper/STYLE.md`](../../../writeups/paper/STYLE.md). Mechanics source: [`writeups/paper/preamble.tex`](../../../writeups/paper/preamble.tex). Handbook TeX (different product): [tex-writeup-style](../tex-writeup-style/SKILL.md).

## Checklist

1. Class: `\documentclass[11pt,letterpaper]{article}`
2. Font/layout: `lmodern`; `geometry` 1in margins; `\setstretch{1.12}`
3. Cite/links: `natbib` `[round,authoryear]`; `hyperref` `[hidelinks]`; `\citep` / `\citet`
4. Figures: `\graphicspath{{figures/}}`; `\captionsetup{font=small,labelfont=bf}`; `[H]` when placement must stick
5. Labels: `\label{fig:kebab-case}`, `tab:…`, `eq:…`; `Figure~\ref{…}`, `Table~\ref{…}`
6. Tables: `booktabs` `\toprule` / `\midrule` / `\bottomrule`
7. Thousands: `1{,}220`
8. Edit `.tex` sources only — no prompt/checklist voice in the PDF
9. Build: `uv run build-paper`

## Do not import from the handbook

- Concept / Terms / Mathematics / Gaia analysis / Key findings `\paragraph` beats
- `\samplecard`, `\keyfindings`
- Arabic `N.M` part.section handbook numbering
- ESA/DPAC colophon as a pasted citation-prompt line (a short data acknowledgement is fine)
- Pedagogical “Budget~1/2/3” Key-findings labels — if naming the three uncertainty budgets, use plain scientific prose (measurement / sampling design / estimator–definition)

Gaia domain macros (`\parallax`, `\BpRp`, `\MG`, …) are allowed in this Gaia methods paper via a thin local preamble or `gaiads` subset.

## Additional resources

- Paper tree: [`writeups/paper/`](../../../writeups/paper/)
- Handbook preamble (formatting only): [`writeups/handbook/preamble.tex`](../../../writeups/handbook/preamble.tex)
- TeX guide (ignore pedagogy): [`common/tex/style-guide.md`](../../../common/tex/style-guide.md)
