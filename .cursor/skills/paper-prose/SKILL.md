---
name: paper-prose
description: >-
  Applies scientific prose house style (brevity, clarity, storytelling) from
  how-to-write / Conn et al. Use when drafting or editing writeups/paper/ prose,
  abstracts, introductions, results narrative, or discussing paper writing quality.
---

# Paper prose

**Follow** [`writeups/paper/STYLE.md`](../../../writeups/paper/STYLE.md). Exemplars live in the sibling [how-to-write](https://github.com/astr400/how-to-write) repo (`papers/cold-mole-rad/`). Do **not** apply handbook pedagogy ([tex-writeup-style](../tex-writeup-style/SKILL.md)).

## Checklist

1. **Audience layers** — Short main narrative; Methods for specialists; SI for exhaustiveness.
2. **Abstract** — Promise → obstacle → “Here we …” → conditions achieved → generality.
3. **Introduction** — Why it matters → hard constraint → opportunity → brief prior art → “Here we report …” with concrete settings → what it enables.
4. **Clarity bar** — A non-specialist in the broad field should understand abstract / intro / close well enough to know what to look up.
5. **Story beats** — Motivation, problem, method, result, outlook — in that order unless the venue forbids it.
6. **Body ↔ figures** — Numbered steps in prose match figure panel order; claim↔figure alignment in [`writeups/paper/STYLE.md`](../../../writeups/paper/STYLE.md) (one experiment per pair; sample identity; estimator partners; promise ledger).
7. **Honesty** — State agreements and discrepancies; avoid undefined “good agreement.”
8. **Brevity** — Prefer cutting or moving detail to Methods/SI over lengthening the spine.

## Voice

- Active, specific, edible for a busy reader.
- Define niche jargon on first spine use when needed.
- Do not paste style-checklist imperatives into the manuscript.

## This repo

- Paper TeX tree: [`writeups/paper/`](../../../writeups/paper/)
- Build: `uv run build-paper`
