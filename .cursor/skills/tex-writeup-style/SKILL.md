---
name: tex-writeup-style
description: >-
  Applies gaia-data-science course-reader LaTeX conventions (repo-root writeup/,
  gaiads.sty, five parts with Arabic N.M sections). Use when editing writeup/*.tex
  or running build-writeup.
---

# TeX writeup style

**Follow** [`common/tex/style-guide.md`](../../../common/tex/style-guide.md). Product is **only** [`writeup/main.pdf`](../../../writeup/main.pdf) — not per-analysis PDFs.

## Checklist

1. Edit `writeup/main.tex` + `writeup/chPS_*.tex` (part $P$, section $S$; one `\section` per chapter).
2. Keep the five-part narrative: `frontmatter.tex` → Parts I–V → `conclusion.tex` (Key analyses / Conclusion / Open avenues) → `coda.tex` → glossary + ADQL + figure-map appendices.
3. Dual mission (astrophysics + data science); explore and guide (not “teach”); concise; support or cut; foils rare.
4. Subsections: **Concept**, **Terms & DR4 columns**, **Mathematics**, **Sample Card**, **Gaia analysis**, **Key findings**.
5. Parallax `\parallax`; colour `\BpRp`; magnitude `\MG`; Sample Card `\samplecard`; Key findings `\keyfindings`.
6. Printed section numbers are Arabic `N.M` (never `I.1` as a section ID).
7. One dedicated figure set per chapter; captions name feature + axes/units/measure.
8. Section counters reset per `\part`.

```bash
uv run build-writeup
uv run build-writeup --clean
uv run build-writeup --skip-exporters
```
