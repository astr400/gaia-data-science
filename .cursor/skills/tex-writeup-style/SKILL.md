---
name: tex-writeup-style
description: >-
  Applies gaia-data-science handbook and findings-brief LaTeX conventions
  (writeups/handbook/ and writeups/brief/, gaiads.sty, seven Arabic parts with
  N.M sections). Use when editing writeups/handbook/*.tex, writeups/brief/*.tex,
  or running build-handbook / build-brief. For the research paper use paper-tex.
---

# TeX writeup style

**Follow** [`common/tex/style-guide.md`](../../../common/tex/style-guide.md). Canonical product is [`writeups/handbook/main.pdf`](../../../writeups/handbook/main.pdf); companion skim is [`writeups/brief/main.pdf`](../../../writeups/brief/main.pdf) — not per-analysis PDFs. Research paper: [`writeups/paper/`](../../../writeups/paper/) ([paper-tex](../paper-tex/SKILL.md)).

## Handbook checklist

1. Edit `writeups/handbook/main.tex` + chapter TeX (part $P$, section $S$; one `\section` per chapter).
2. Narrative: Abstract + Introduction → Parts~1--5 → Part~6 Findings and outlook → Part~7 Appendices (incl. unnumbered References).
3. Dual mission (astrophysics + data science); explore and guide (not “teach”); concise; support or cut; foils rare.
4. Pedagogical beats as hang `\paragraph`: **Concept**, **Terms & DR4 columns**, **Mathematics**, **Gaia analysis**, **Key findings** (not TOC). Sample Card callout between Math and Gaia analysis.
5. Parallax `\parallax`; colour `\BpRp`; colour error `\sigBpRp`; magnitude `\MG`; solar mass `\Msun`; Sample Card `\samplecard`; Key findings `\keyfindings`.
6. Printed section numbers are Arabic `N.M` (never `I.1`). Arabic `\thepart`. Pair `\theHsection` with the part for hyperref.
7. One dedicated figure set per chapter; captions name feature + axes/units/measure.
8. Section counters reset per `\part`.

## Findings brief checklist

1. Edit `writeups/brief/main.tex` (five Part~6.1 themes + budgets + non-claims).
2. Same voice/notation as the handbook; **no new claims** beyond handbook Key findings.
3. One hero figure per theme via `\graphicspath{{../handbook/figures/}}` — no second gather tree.
4. After handbook Sample Card / figure refreshes, update matching brief hard numbers in the same change.
5. Build with `uv run build-brief` (requires gathered handbook figures).

## Claim↔figure alignment

**Follow** the checklist in [`common/tex/style-guide.md`](../../../common/tex/style-guide.md) § Claim↔figure alignment before shipping hard numbers:

1. One experiment per claim–figure pair.
2. Axis honesty (fraction vs count; engineered vs measured; what zero means).
3. Sample identity on first hard $N$.
4. Estimator partners named exactly as on the plot.
5. Promise ledger (Intro claims appear in Results / Key findings or are cut).
6. Brief: hero figure supports the theme bullets; no new claims beyond handbook Key findings.
7. Handbook: Sample Card $N$ and Key findings match gathered figures in the same build.

## Anti-bleed (handbook / brief prose)

- **Credits:** colophon prints the ESA/DPAC acknowledgement block (mission URL, DPAC consortium URL, Multilateral Agreement funding, Archive URL, `\citet{Prusti2016}`). Never paste prompt text such as “Follow Gaia data citation guidelines: …”.
- **No repo paths / globs** in published prose (`analyses/…`, `writeups/handbook/figures/`, `poc_*`, `18-*` folders). Prefer companion-module identifiers; Section~\ref{sec:concordance} is the figure→module map.
- **Section~\ref{sec:provenance}`** is *Repository and query provenance*: companion-module table **plus** representative ADQL templates. Do not promise “lists every query” then point only at local cache paths.
- **No developmental labels** in published figure titles (`POC`, “Proof of Concept”). Use `Gaia DR4 field CMD` / field parent wording.
- **No style-prompt voice** (“Claims without support…”, checklist imperatives). Authorial explore voice only.
- **Sampling SSOT:** Part openers and Sample Cards say HEALPix level-8 cluster (not contiguous `random_index` windows) unless a chapter truly uses another mode.
- **Sample Cards match regenerated figures** ($N$, cuts, flag hygiene). After HEALPix / `flags_gspspec` / volume refreshes, update cards and Key findings in the same change as the exporter.

## Fonts / math

- Prefer `lmodern` for full Greek/math glyphs (Charter/XCharter can blank $\varpi$).
- Use `\sigBpRp` and `\Msun` rather than fragile subscript constructions.

```bash
uv run build-handbook
uv run build-handbook --clean
uv run build-handbook --skip-exporters
uv run build-brief
uv run build-brief --clean
```
