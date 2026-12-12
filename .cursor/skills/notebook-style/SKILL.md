---
name: notebook-style
description: >-
  Applies gaia-data-science Jupyter conventions. Use when editing
  analyses/*/notebooks/*.ipynb or exporting figures for the handbook.
---

# Notebook style

**Follow** [`STYLE.md`](../../../STYLE.md) and [`MARKDOWN.md`](../../../MARKDOWN.md). Kernel: **gaia-data-science**.

## Setup snippet

```python
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots

paths = analysis_paths("<analysis-id>", namespace=globals())
paths.img_dir.mkdir(parents=True, exist_ok=True)
configure_plots()
```

## Guards

- Short concept markdown before code; textbook prose → `writeups/handbook/`.
- Export figures to `paths.img_dir` (feeds `uv run build-handbook`).
- Prefer a `scripts/01_*.py` exporter that regenerates `img/` from cache (notebooks may call the same logic).
- Valid `.ipynb` JSON: double-escape LaTeX backslashes (`\\varpi`, not bare `\mathrm` in the raw file). Prefer `$BP-RP$` over `$\mathrm{BP}$` in notebook markdown when hand-editing.
- Parallax $\varpi$ only; never bind `pi`; one idea per figure; bright $M_G$ up.
- Derived tables (loss / counts) should be written by the notebook or exporter, not assumed as opaque CSV-only artefacts.
