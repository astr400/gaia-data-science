# Agent notes

Human setup: [`README.md`](README.md). House style: [`STYLE.md`](STYLE.md). Do not add always-on `.cursor/rules`; use project skills in [`.cursor/skills/`](.cursor/skills/).

This repository is **gaia-data-science**: Gaia DR4 sampling under `analyses/`, TeX products under `writeups/` (handbook, findings brief, research paper). Sibling [astro-psets](https://github.com/astr400/astro-psets) is layout reference; [astro-study](https://github.com/astr400/astro-study) supplies physics language. Do not modify those repos from tasks here unless the human asks.

## Product

- Audience: agents and analysts learning stellar-astrophysics concepts with reproducible Gaia DR4 samples.
- **Analyses** (`analyses/<NN>-…/`): notebooks, scripts, `img/` — no per-concept LaTeX PDF.
- **Handbook** (`writeups/handbook/`): Gaia Data Analysis Handbook → `writeups/handbook/main.pdf` (canonical full text).
- **Brief** (`writeups/brief/`): findings TLDR → `writeups/brief/main.pdf` (five themes + hero figures; same TeX voice).
- **Paper** (`writeups/paper/`): research article (survey design / uncertainty budgets) → `writeups/paper/main.pdf`.
- Pipeline: explore in analysis notebooks → export figures to `img/` → `uv run build-handbook` → `uv run build-brief`; curated paper figures → `uv run build-paper`.
- **Video stills** (`exports/video_stills/`): copy handbook-quality `img/` PNGs + `scene_card.json` for educational packs via `uv run export-video-stills` ([`reports/video-stills-contract.md`](reports/video-stills-contract.md)). No `packet.pdf` / Manim / TTS here.
- Never download wholesale Gaia tables (~400 TB). Sample with HEALPix cluster
  draws (or complete/cone selections); see gaia-representative-sample skill.

## Environment

- One virtualenv: `uv sync` from the repo root creates `.venv` (Python ≥ 3.12). Never `sudo`, `apt`, or a system/Conda interpreter for this project’s Python.
- Run tools with `uv run` (e.g. `uv run fetch-gaia-sample`, `uv run build-handbook`, `uv run build-brief`, `uv run build-paper`, `uv run export-video-stills`, `uv run jupyter lab`).
- Kernel name: **gaia-data-science**.
- Handbook, brief, and paper PDFs need TeX Live (`pdflatex` / optional `latexmk`) on PATH.

## Source of truth

| Layer | Path | Owns | Must not own |
| --- | --- | --- | --- |
| Agent map / env | [`AGENTS.md`](AGENTS.md) | Write trees, env, this table | Pedagogy essays; CMD math |
| Human setup | [`README.md`](README.md) | Install, cache, CLI, analysis index | Handbook chapters |
| House style | [`STYLE.md`](STYLE.md) | Pedagogy, analysis vs writeups split, naming | TeX macros; ADQL |
| Markdown | [`MARKDOWN.md`](MARKDOWN.md) | `$`/`$$`, Notes lists, tables | Layout trees |
| TeX prose | [`common/tex/style-guide.md`](common/tex/style-guide.md) | Chapter arc, brief skim rules, notation, claim↔figure alignment, build usage | Python API |
| TeX macros | [`common/tex/gaiads.sty`](common/tex/gaiads.sty) | `\parallax`, `\MG`, … | Narrative |
| Math implementation | [`gaia_common/cmd.py`](common/python/gaia_common/cmd.py) | Numeric $M_G$ | Plot essays |
| Build | [`gaia_common/build_writeup.py`](common/python/gaia_common/build_writeup.py), [`build_brief.py`](common/python/gaia_common/build_brief.py), [`build_paper.py`](common/python/gaia_common/build_paper.py) | Handbook + brief + paper PDFs | Style voice |
| Paths | [`gaia_common/paths.py`](common/python/gaia_common/paths.py) | `analysis_paths`, `course_handbook_dir`, `course_brief_dir`, `course_paper_dir`, `video_stills_dir` | Sampling science |
| Video stills | [`gaia_common/export_video_stills.py`](common/python/gaia_common/export_video_stills.py) → `exports/video_stills/` | Packet `scene_card.json` + media copies | Google Vids / Manim / TTS; handbook TeX |
| Handbook | [`writeups/handbook/`](writeups/handbook/) | `main.pdf` + seven Arabic parts (`N.M`; 6 = findings; 7 = appendices) | TAP / notebooks |
| Brief | [`writeups/brief/`](writeups/brief/) | `main.pdf` TLDR (five themes + hero figures from `writeups/handbook/figures/`) | Chapter pedagogy; Sample Cards |
| Paper | [`writeups/paper/`](writeups/paper/) | Research article PDF (survey design / budgets) | Handbook pedagogy |
| Reports | [`reports/`](reports/) | DR4 release briefing, roadmap, field guide, writeup review guide, science + code review, Valency lit audits, thin PDF pointers | Full chapter prose |

### Skills

| Skill | Owns | Defers to |
| --- | --- | --- |
| [gaia-data-science-style](.cursor/skills/gaia-data-science-style/SKILL.md) | Scaffolding checklist | STYLE |
| [notebook-style](.cursor/skills/notebook-style/SKILL.md) | Cell protocol | STYLE, MARKDOWN |
| [tex-writeup-style](.cursor/skills/tex-writeup-style/SKILL.md) | Handbook / brief TeX + claim↔figure checklist | TeX guide, `writeups/handbook/` |
| [paper-prose](.cursor/skills/paper-prose/SKILL.md) | Research-paper prose + claim↔figure | `writeups/paper/STYLE.md` |
| [paper-figures](.cursor/skills/paper-figures/SKILL.md) | Paper figures / captions + axis honesty | `writeups/paper/STYLE.md` |
| [paper-tex](.cursor/skills/paper-tex/SKILL.md) | Paper LaTeX mechanics | `writeups/paper/` |
| [gaia-dr4-access](.cursor/skills/gaia-dr4-access/SKILL.md) | TAP / `gaia_common.tap` | Sampling skill |
| [gaia-representative-sample](.cursor/skills/gaia-representative-sample/SKILL.md) | Stratified sampling | — |
| [gaia-hr-cmd](.cursor/skills/gaia-hr-cmd/SKILL.md) | CMD protocol | `cmd.py` + TeX |
| [gaia-ml-exploration](.cursor/skills/gaia-ml-exploration/SKILL.md) | Open-avenue ML explorations (`19-*`) | STYLE; sampling / CMD skills |
| [valency-handbook-research](.cursor/skills/valency-handbook-research/SKILL.md) | Literature audit via Valency | STYLE; Gaia skills for TAP |

Do not add always-on `.cursor/rules`.
