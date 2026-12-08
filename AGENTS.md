# Agent notes

Human setup: [`README.md`](README.md). House style: [`STYLE.md`](STYLE.md). Do not add always-on `.cursor/rules`; use project skills in [`.cursor/skills/`](.cursor/skills/).

This repository is **gaia-data-science**: Gaia DR4 sampling under `analyses/`, and **one** Gaia Data Analysis Handbook PDF under `writeup/`. Sibling [astro-psets](https://github.com/astr400/astro-psets) is layout reference; [astro-study](https://github.com/astr400/astro-study) supplies physics language. Do not modify those repos from tasks here unless the human asks.

## Product

- Audience: agents and analysts learning stellar-astrophysics concepts with reproducible Gaia DR4 samples.
- **Analyses** (`analyses/<NN>-…/`): notebooks, scripts, `img/` — no per-concept LaTeX PDF.
- **Writeup** (`writeup/`): Gaia Data Analysis Handbook → `writeup/main.pdf`.
- Pipeline: explore in analysis notebooks → export figures to `img/` → `uv run build-writeup`.
- Never download wholesale Gaia tables (~400 TB). Sample with HEALPix cluster
  draws (or complete/cone selections); see gaia-representative-sample skill.

## Environment

- One virtualenv: `uv sync` from the repo root creates `.venv` (Python ≥ 3.12). Never `sudo`, `apt`, or a system/Conda interpreter for this project’s Python.
- Run tools with `uv run` (e.g. `uv run fetch-gaia-sample`, `uv run build-writeup`, `uv run jupyter lab`).
- Kernel name: **gaia-data-science**.
- Writeup PDF needs TeX Live (`pdflatex` / optional `latexmk`) on PATH.

## Source of truth

| Layer | Path | Owns | Must not own |
| --- | --- | --- | --- |
| Agent map / env | [`AGENTS.md`](AGENTS.md) | Write trees, env, this table | Pedagogy essays; CMD math |
| Human setup | [`README.md`](README.md) | Install, cache, CLI, analysis index | Handbook chapters |
| House style | [`STYLE.md`](STYLE.md) | Pedagogy, analysis vs writeup split, naming | TeX macros; ADQL |
| Markdown | [`MARKDOWN.md`](MARKDOWN.md) | `$`/`$$`, Notes lists, tables | Layout trees |
| TeX prose | [`common/tex/style-guide.md`](common/tex/style-guide.md) | Chapter arc, notation, build usage | Python API |
| TeX macros | [`common/tex/gaiads.sty`](common/tex/gaiads.sty) | `\parallax`, `\MG`, … | Narrative |
| Math implementation | [`gaia_common/cmd.py`](common/python/gaia_common/cmd.py) | Numeric $M_G$ | Plot essays |
| Build | [`gaia_common/build_writeup.py`](common/python/gaia_common/build_writeup.py) | Single PDF at `writeup/main.pdf` | Style voice |
| Paths | [`gaia_common/paths.py`](common/python/gaia_common/paths.py) | `analysis_paths`, `course_writeup_dir` | Sampling science |
| Handbook | [`writeup/`](writeup/) | `main.pdf` + seven Arabic parts (`N.M`; 6 = findings; 7 = appendices) | TAP / notebooks |
| Reports | [`reports/`](reports/) | DR4 release briefing, roadmap, field guide, writeup review guide, Valency lit audits, thin PDF pointer | Full chapter prose |

### Skills

| Skill | Owns | Defers to |
| --- | --- | --- |
| [gaia-data-science-style](.cursor/skills/gaia-data-science-style/SKILL.md) | Scaffolding checklist | STYLE |
| [notebook-style](.cursor/skills/notebook-style/SKILL.md) | Cell protocol | STYLE, MARKDOWN |
| [tex-writeup-style](.cursor/skills/tex-writeup-style/SKILL.md) | Handbook TeX | TeX guide, `writeup/` |
| [gaia-dr4-access](.cursor/skills/gaia-dr4-access/SKILL.md) | TAP / `gaia_common.tap` | Sampling skill |
| [gaia-representative-sample](.cursor/skills/gaia-representative-sample/SKILL.md) | Stratified sampling | — |
| [gaia-hr-cmd](.cursor/skills/gaia-hr-cmd/SKILL.md) | CMD protocol | `cmd.py` + TeX |
| [gaia-ml-exploration](.cursor/skills/gaia-ml-exploration/SKILL.md) | Open-avenue ML explorations (`19-*`) | STYLE; sampling / CMD skills |
| [valency-handbook-research](.cursor/skills/valency-handbook-research/SKILL.md) | Literature audit via Valency | STYLE; Gaia skills for TAP |

Do not add always-on `.cursor/rules`.
