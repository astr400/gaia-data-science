# gaia-data-science Markdown

Rules for **all** Markdown in this repo: notebook cells, `display(Markdown())`, and `.md` files.

LaTeX writeups follow [`common/tex/style-guide.md`](common/tex/style-guide.md) instead (display math may use `equation` / `\[...\]` there).

| Surface | Where | Typical use |
| --- | --- | --- |
| Notebook markdown cell | `analyses/*/notebooks/*.ipynb` | Narrative, section headings |
| `display(Markdown())` | Code cells | Computed tables |
| `.md` file | `plan.md`, rubrics, README, skills, reports | Agent pipeline and docs |

## Math

Inline `$...$`. Display on its own lines:

$$
M_G = G + 5\log_{10}(\varpi_{\mathrm{mas}}) - 10
$$

- Do not use `\[...\]` or `\begin{equation}` in Markdown.
- Thin space before units: $10\,\mathrm{mas}$, $G = 15\,\mathrm{mag}$.
- Whole tokens in `$...$` when mixing text and math: `$\text{BP}-\text{RP}$` (match TeX `\BpRp`).
- Parallax symbol is $\varpi$ only, never $\pi$ or $p$ for parallax (match TeX `\parallax`).
- Formula SSOT: `gaia_common.cmd` + `common/tex/gaiads.sty`; do not invent variants.

## Lists and tables

- ATX headings. Blank line before lists. Prefer `-` over `*`.
- **Notes** (caveats, selection bias, naming, what not to claim) are a list, not a paragraph — same honesty beat as LaTeX `\noteslist`.
- Tables need a header row and `| --- |` separator.
- Relative links to repo paths.

## Skills (`SKILL.md`)

- YAML frontmatter: `name` (lowercase hyphens) and third-person `description` with WHAT + WHEN.
- Keep the body under ~500 lines; protocol + guards, not a textbook.
