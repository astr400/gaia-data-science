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
5. Parallax `\parallax`; colour `\BpRp`; colour error `\sigBpRp`; magnitude `\MG`; solar mass `\Msun`; Sample Card `\samplecard`; Key findings `\keyfindings`.
6. Printed section numbers are Arabic `N.M` (never `I.1` as a section ID).
7. One dedicated figure set per chapter; captions name feature + axes/units/measure.
8. Section counters reset per `\part`.

## Anti-bleed (reader prose)

- **Credits:** colophon prints the ESA/DPAC acknowledgement block (mission URL, DPAC consortium URL, Multilateral Agreement funding, Archive URL, `\citet{Prusti2016}`). Never paste prompt text such as “Follow Gaia data citation guidelines: …”.
- **No repo paths / globs** in reader prose (`analyses/…`, `writeup/figures/`, `poc_*`, `18-*` folders). Prefer companion-module identifiers or clean analysis names; Appendix~C is a figure→module map.
- **Appendix~B** is *Repository and query provenance*: companion-module table **plus** representative ADQL templates (HEALPix parent, cone, `ap_rvs`/`ap_chem`, `vari_*`, `nss_two_body_orbit`). Do not promise “lists every query” then point only at local cache paths.
- **No developmental labels** in published figure titles (`POC`, “Proof of Concept”). Use `Gaia DR4 field CMD` / field parent wording.
- **No style-prompt voice** (“Claims without support…”, checklist imperatives). Authorial explore voice only.
- **Sampling SSOT:** Part openers and Sample Cards say HEALPix level-8 cluster (not contiguous `random_index` windows) unless a chapter truly uses another mode.
- **Sample Cards match regenerated figures** ($N$, cuts, flag hygiene). After HEALPix / `flags_gspspec` / volume refreshes, update cards and Key findings in the same change as the exporter.

## Fonts / math

- Prefer `XCharter` when installed; else `lmodern` (not bare `charter.sty`, which blanks Greek).
- Use `\sigBpRp` and `\Msun` rather than fragile subscript constructions.

```bash
uv run build-writeup
uv run build-writeup --clean
uv run build-writeup --skip-exporters
```
