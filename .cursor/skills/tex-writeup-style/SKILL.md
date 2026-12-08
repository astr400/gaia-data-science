---
name: tex-writeup-style
description: >-
  Applies gaia-data-science handbook and findings-brief LaTeX conventions
  (repo-root writeup/ and brief/, gaiads.sty, seven Arabic parts with N.M
  sections). Use when editing writeup/*.tex, brief/*.tex, or running
  build-writeup / build-brief.
---

# TeX writeup style

**Follow** [`common/tex/style-guide.md`](../../../common/tex/style-guide.md). Canonical product is [`writeup/main.pdf`](../../../writeup/main.pdf); companion skim is [`brief/main.pdf`](../../../brief/main.pdf) — not per-analysis PDFs.

## Handbook checklist

1. Edit `writeup/main.tex` + chapter TeX (part $P$, section $S$; one `\section` per chapter).
2. Narrative: Abstract + Introduction → Parts~1--5 → Part~6 Findings and outlook → Part~7 Appendices (incl. unnumbered References).
3. Dual mission (astrophysics + data science); explore and guide (not “teach”); concise; support or cut; foils rare.
4. Pedagogical beats as hang `\paragraph`: **Concept**, **Terms & DR4 columns**, **Mathematics**, **Gaia analysis**, **Key findings** (not TOC). Sample Card callout between Math and Gaia analysis.
5. Parallax `\parallax`; colour `\BpRp`; colour error `\sigBpRp`; magnitude `\MG`; solar mass `\Msun`; Sample Card `\samplecard`; Key findings `\keyfindings`.
6. Printed section numbers are Arabic `N.M` (never `I.1`). Arabic `\thepart`. Pair `\theHsection` with the part for hyperref.
7. One dedicated figure set per chapter; captions name feature + axes/units/measure.
8. Section counters reset per `\part`.

## Findings brief checklist

1. Edit `brief/main.tex` (five Part~6.1 themes + budgets + non-claims).
2. Same voice/notation as the handbook; **no new claims** beyond handbook Key findings.
3. One hero figure per theme via `\graphicspath{{../writeup/figures/}}` — no second gather tree.
4. After handbook Sample Card / figure refreshes, update matching brief hard numbers in the same change.
5. Build with `uv run build-brief` (requires gathered handbook figures).

## Anti-bleed (handbook / brief prose)

- **Credits:** colophon prints the ESA/DPAC acknowledgement block (mission URL, DPAC consortium URL, Multilateral Agreement funding, Archive URL, `\citet{Prusti2016}`). Never paste prompt text such as “Follow Gaia data citation guidelines: …”.
- **No repo paths / globs** in published prose (`analyses/…`, `writeup/figures/`, `poc_*`, `18-*` folders). Prefer companion-module identifiers; Section~\ref{sec:concordance} is the figure→module map.
- **Section~\ref{sec:provenance}`** is *Repository and query provenance*: companion-module table **plus** representative ADQL templates. Do not promise “lists every query” then point only at local cache paths.
- **No developmental labels** in published figure titles (`POC`, “Proof of Concept”). Use `Gaia DR4 field CMD` / field parent wording.
- **No style-prompt voice** (“Claims without support…”, checklist imperatives). Authorial explore voice only.
- **Sampling SSOT:** Part openers and Sample Cards say HEALPix level-8 cluster (not contiguous `random_index` windows) unless a chapter truly uses another mode.
- **Sample Cards match regenerated figures** ($N$, cuts, flag hygiene). After HEALPix / `flags_gspspec` / volume refreshes, update cards and Key findings in the same change as the exporter.

## Fonts / math

- Prefer `lmodern` for full Greek/math glyphs (Charter/XCharter can blank $\varpi$).
- Use `\sigBpRp` and `\Msun` rather than fragile subscript constructions.

```bash
uv run build-writeup
uv run build-writeup --clean
uv run build-writeup --skip-exporters
uv run build-brief
uv run build-brief --clean
```
