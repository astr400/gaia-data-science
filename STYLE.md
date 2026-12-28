# gaia-data-science style

House style for Gaia DR4 **analyses** and TeX products under **`writeups/`** (handbook, findings brief, research paper). Agents: [gaia-data-science-style](.cursor/skills/gaia-data-science-style/SKILL.md). Setup: [`README.md`](README.md). Map: [`AGENTS.md`](AGENTS.md).

Patterned on [astro-psets](https://github.com/astr400/astro-psets) for dual deliverable (notebook + LaTeX), but **analyses and writeups are separate trees**: notebooks explore under `analyses/`; handbook / brief / paper PDFs live under [`writeups/`](writeups/). Physics language: sibling [astro-study](https://github.com/astr400/astro-study).

Cross-cutting Markdown: [`reports/`](reports/). Canonical handbook: [`writeups/handbook/main.pdf`](writeups/handbook/main.pdf). Findings brief: [`writeups/brief/main.pdf`](writeups/brief/main.pdf). Research paper: [`writeups/paper/main.pdf`](writeups/paper/main.pdf).

## Spelling

Use American English in all prose, comments, chart labels and captions: color, gray, center, catalog, neighbor, artifact, normalize, labeled, toward. Keep official names and quoted titles as published (`dr3_neighbourhood`, "Gaia Catalogue of Nearby Stars"). Some older code names, file names and folder names keep British spelling because cached data and links depend on them; use American spelling for new ones.

## Separation

| Tree | Owns | Does not own |
| --- | --- | --- |
| `analyses/<id>/` | `plan.md`, notebooks, scripts, `img/` figures, cache under `GAIA_DS_CACHE_ROOT` | LaTeX / `main.pdf` |
| `writeups/handbook/` | Gaia Data Analysis Handbook (`main.tex` → `main.pdf`), chapter files, gathered figures | TAP fetches, notebooks |
| `writeups/brief/` | Findings TLDR PDF (`main.tex` → `main.pdf`); five themes + hero figures | Chapter pedagogy; Sample Cards; TAP |
| `writeups/paper/` | Research article PDF (survey design / budgets) | Handbook pedagogy; Sample Cards |

## Pedagogy (dual mission)

The handbook explores and guides **both**:

1. **Astrophysics fundamentals** — concepts and simple models Gaia can test.
2. **Proper data science** — stated selection, reproducible samples, honest uncertainty and estimator comparison.

Arc in every chapter: **concept → simple model → sample/cuts → Gaia demonstrates → Gaia diverges**. Deepen with isochrone/track overlays only where coeval data justify them. Engineering (TAP, cache) stays in README/skills. Voice: guide exploration; avoid “teach/teaching” as the handbook’s mission word.

**Evidence rules**

- Support or cut: drop claims the sample cannot show.
- Foils and false-method panels are rare; prefer positive demonstration + honest diverge.
- Concise prose and captions; one clear figure set per idea.

**Dual audience / first-use jargon**

- Define field-specific terms (astro or survey-stats) in an appositive or parenthetical on first spine appearance; shorthand thereafter.
- Sample Cards and tables stay clipped (`N=219{,}086`, `MNAR`); surrounding prose uses full English syntax.
- Key findings name which uncertainty budget a diverge illustrates: Budget~1 measurement, Budget~2 sampling design, Budget~3 estimator/definition (epistemic).
- Gaia analysis opens with active sentences that say what the figures test — never colon-only `Figures X–Y: [noun phrase].`

| Part | Theme | Sections |
| --- | --- | --- |
| 1 | Foundations & sample hygiene | 1.1 Parent sample; 1.2 Astrometric quality; 1.3 Photometric quality; 1.4 Clean local CMD |
| 2 | Populations & binaries | 2.1 Sequences; 2.2 Binaries / RUWE; 2.3 Volume vs magnitude bias |
| 3 | Galactic context & benchmarks | 3.1 Dust; 3.2 Open clusters; 3.3 White dwarfs; 3.4 Young stars |
| 4 | Stellar parameters & chemistry | 4.1 Extinction-corrected CMDs; 4.2 Phot vs Spec; 4.3 RVS chemistry; 4.4 Map vs stellar $A_0$ |
| 5 | Time-domain & variability | 5.1 Variability classes; 5.2 Pulsators / P–L; 5.3 NSS overlap |
| 6 | Findings and outlook | 6.1 Key analyses; 6.2 Conclusion; 6.3 Open avenues; 6.4 Boundaries |
| 7 | Appendices | 7.1 Glossary; 7.2 Query provenance; 7.3 Figure concordance; References (unnumbered) |

Front matter: title → `abstract.tex` (Abstract in TOC) → TOC → `frontmatter.tex` (Introduction). Parts~1--5 science (`1.1`–`5.3`); Part~6 Findings and outlook; Part~7 Appendices. Pedagogical beats are hang `\paragraph` headings (not TOC). Arabic part numerals. Handbook prose: no POC titles, no filesystem globs, no pasted citation-prompt lines; Sample Cards match regenerated figures.

| Beat | Owns |
| --- | --- |
| Concept | Supported astrophysics idea + simple model |
| Terms & DR4 columns | Symbols and exact catalog fields |
| Mathematics | Ideal used in the analysis |
| Sample Card | Parent, cuts, $N$, biases (`\samplecard`) |
| Proxy / Design card | Optional after Sample Card (`\proxycard`): stated rule, conflations, second view + hard number |
| Gaia analysis | Figure + interpretation; residual uncertainty |
| Key findings | Short skim review (`\keyfindings`); match / diverge / one hard number |

Printed section numbers are Arabic `N.M` (never `I.1` as a section ID). Handbook prose: physical language and selection honesty — not TAP status language.

## Analysis folder

Ids are **chapter–section prefixed**:

| Pattern | Meaning | Example |
| --- | --- | --- |
| `NN-<slug>` | Chapter $N$ | `01-poc-hr-diagram` |
| `NN-SS-<slug>` | Chapter $N$, section $S$ | `02-01-interactive-cmd` |

```text
analyses/<analysis-id>/
├── plan.md
├── notebooks/<analysis-id>.ipynb
├── scripts/          # optional NN_*.py figure exporters → img/
├── data/             # thin (.gitkeep)
└── img/              # figures consumed by writeups/handbook/scripts/01_gather_figures.py
```

## Handbook (canonical handbook PDF)

```text
writeups/handbook/
├── main.tex
├── preamble.tex
├── part1_open.tex … part5_open.tex
├── ch11_….tex … ch53_….tex
├── chA_glossary.tex
├── chB_adql_manifest.tex
├── chC_figure_map.tex
├── figures/
├── scripts/01_gather_figures.py
└── rubric/
```

## Brief (companion findings PDF)

```text
writeups/brief/
├── main.tex      # five themes + budgets + non-claims
└── preamble.tex  # gaiads; graphicspath → ../handbook/figures/
```

Hard numbers and claims must match handbook Key findings / Sample Cards. No second figure gather — reuse `writeups/handbook/figures/` after `build-handbook`.

```bash
uv run build-handbook
uv run build-handbook --clean
uv run build-handbook --skip-exporters
uv run build-brief
uv run build-brief --clean
```

## Paper (research article)

```text
writeups/paper/
├── main.tex
├── preamble.tex
├── figures/      # curated main-text set (self-contained)
└── STYLE.md      # how-to-write fence vs handbook pedagogy
```

Research-article voice (brevity, clarity, storytelling); no Sample Cards or Concept/Terms beats. Skills: [paper-prose](.cursor/skills/paper-prose/SKILL.md), [paper-figures](.cursor/skills/paper-figures/SKILL.md), [paper-tex](.cursor/skills/paper-tex/SKILL.md).

```bash
uv run build-paper
uv run build-paper --clean
```

## Notebook

1. Heading names analysis **and** concept.
2. Learning goal + selection summary; symbol table when needed.
3. Never bind `pi` for parallax.
4. Export figures to `paths.img_dir`.
5. Long prose belongs in `writeups/handbook/` (or the paper under `writeups/paper/`).

Skills: [notebook-style](.cursor/skills/notebook-style/SKILL.md), [tex-writeup-style](.cursor/skills/tex-writeup-style/SKILL.md).

## Python naming

- `parallax`, `absolute_g_mag`, `bp_rp`. Sample with HEALPix cluster / complete /
  cone draws, not bare `TOP`.

## Reports

DR4 release briefing, field catalog, roadmap, writeup review guide, and Valency literature audits under [`reports/`](reports/) (release: [`gaia-dr4-release.md`](reports/gaia-dr4-release.md); master index: [`valency-handbook-research.md`](reports/valency-handbook-research.md); result validation: [`valency-validation-spine.md`](reports/valency-validation-spine.md)). Handbook-pointer Markdown is a thin link to [`writeups/handbook/main.pdf`](writeups/handbook/main.pdf); findings-brief pointer: [`reports/findings-brief.md`](reports/findings-brief.md); the review guide is the dense claim checklist.
