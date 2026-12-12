# Writeup style guide (LaTeX)

Canonical handbook: [`writeups/handbook/`](../../writeups/handbook/) → `main.pdf`. Companion findings brief: [`writeups/brief/`](../../writeups/brief/) → `main.pdf`. Both use [`gaiads.sty`](gaiads.sty). Research paper: [`writeups/paper/`](../../writeups/paper/) (separate voice; see that tree’s `STYLE.md`).

House map: [`STYLE.md`](../../STYLE.md). Analyses do **not** ship their own PDFs.

## Voice

Dual mission: **astrophysics fundamentals** and **proper data science**. Concise prose that explores and guides (not “teaches”).

- Concept → simple model → sample/cuts → Gaia demonstrates → Gaia diverges.
- Support or cut: no weak claims the figures cannot show — state that in authorial voice, not as a pasted style-prompt sentence.
- Foils / false-method panels are rare.
- No sibling-repo names; no TAP/ops jargon; no filesystem paths or filename globs in handbook/brief prose (Sample Cards may name tables/cuts; appendices may name companion module ids).
- No developmental labels (`POC`) in published figure titles.
- Captions: feature + axes/units (and density scale). Avoid repeated disclaimers.
- Colophon: full ESA/DPAC credit block, never an unfulfilled “follow citation guidelines” prompt line.
- Sample Cards and Key findings $N$ must match the figures gathered in the same build.
- Dual audience: define field-specific terms in an appositive on first spine appearance; Sample Cards stay clipped; Key findings name Budget~1/2/3; Gaia analysis uses active figure sentences (no colon-only `Figures X–Y:` intros).

## Structure

Seven Arabic parts (`N.M` sections): Parts~1--5 science spine; Part~6 Findings and outlook; Part~7 Appendices.

```text
writeups/handbook/
├── main.tex
├── preamble.tex
├── part1_open.tex … part7_open.tex
├── ch11_….tex … ch14_….tex   % Part 1 → 1.1–1.4
├── ch21_….tex … ch23_….tex   % Part 2 → 2.1–2.3
├── ch31_….tex … ch35_….tex   % Part 3 → 3.1–3.5
├── ch41_….tex … ch44_….tex   % Part 4 → 4.1–4.4
├── ch51_….tex … ch53_….tex   % Part 5 → 5.1–5.3
├── conclusion.tex / coda.tex % Part 6 → 6.1–6.4
├── chA_glossary.tex … chC_….tex / references.tex  % Part 7
└── figures/
```

Each science chapter: one `\section` with hang `\paragraph` beats **Concept**, **Terms & DR4 columns**, **Mathematics**, **Gaia analysis**, **Key findings** (not TOC entries), plus **Sample Card** (`\samplecard`). Optional **Proxy / Design card** (`\proxycard`). Section counters reset per `\part`; printed numbers are `1.1`, `2.1`, … Never use `I.1` as a section ID. Key findings: 2–4 bullets after the figures; no new claims beyond the analysis.

Distance modulus is `\distmod` ($\mu$); proper motion always `\pmra`, `\pmdec`.

## Companion findings brief

```text
writeups/brief/
├── main.tex
└── preamble.tex   % graphicspath → ../handbook/figures/
```

- Skim of the five Part~6.1 theme findings; one hero figure each; budgets + non-claims.
- Same voice and notation as the handbook; **no new claims** and no Sample Card / Concept–Math beats.
- Hard numbers must match handbook Key findings and gathered figures.
- Does not maintain a second gather tree — compile after handbook figures exist.

## Narrative

- Title → `abstract.tex` (Abstract in TOC at part level) → TOC → `frontmatter.tex` (Introduction + five section-level TOC children).
- Part openers: Arabic `\thepart`; science openers carry the part question/summary.
- Part~6 Findings and outlook: `conclusion.tex` / `coda.tex` as §§6.1–6.4.
- Part~7 Appendices: §7.1 glossary; §7.2 provenance (`\label{sec:provenance}`); §7.3 concordance; unnumbered References.

## Notation

- Parallax: $\varpi$ (`\parallax`), never $\pi$. Code: `parallax`.
- Absolute magnitude: $M_G$ (`\MG`); code `absolute_g_mag`.
- Colour: $\mathrm{BP}-\mathrm{RP}$ (`\BpRp`); code `bp_rp`.
- Parallax S/N: `\poe`. Macros in `gaiads.sty`.

## Figures

- Exporters → `analyses/<id>/img/`; gather → `writeups/handbook/figures/`.
- One clear figure set per idea; density CMDs for large $N$; bright $M_G$ up.
- Brief reuses selected files from `writeups/handbook/figures/` via `\graphicspath`.

## Claim↔figure alignment

Check before hard numbers or “vs” claims ship (handbook, brief, and the research paper’s [`STYLE.md`](../../writeups/paper/STYLE.md)):

1. **One experiment per claim–figure pair** — do not cite jackknife SEs as if they were measured on an equal-$N$ design foil (or the reverse).
2. **Axis honesty** — fraction vs raw count; engineered vs free measurement; say what a zero bar means.
3. **Sample identity** — first mention of a hard $N$ names the parent, draw, or cut that produced it.
4. **Estimator partners** — TV / “vs” claims name both sides exactly as labelled on the plot.
5. **Promise ledger** — every Intro “Here we …” / foil appears in Results (or Key findings) or is cut.
6. **Brief** — no new claims beyond handbook Key findings; the hero figure must be the one that supports those bullets.
7. **Handbook** — Sample Card $N$ and Key findings match gathered figures in the same build.

## Build

```bash
uv run build-handbook
uv run build-handbook --clean
uv run build-handbook --skip-exporters
uv run build-brief
uv run build-brief --clean
```

`build-writeup` is a deprecated alias for `build-handbook`.
