---
name: paper-figures
description: >-
  Applies figure and caption house style (panel alignment, self-contained
  captions) for the research paper under writeups/paper/. Use when designing,
  writing, or editing scientific figures, panels, or captions for that article.
---

# Paper figures and captions

**Follow** [`writeups/paper/STYLE.md`](../../../writeups/paper/STYLE.md). Float habits match [paper-tex](../paper-tex/SKILL.md). Exemplars: sibling how-to-write `papers/cold-mole-rad/`.

## Figures checklist

1. One job per figure; no decorative collage.
2. Panels `(a)(b)(c)` match the ordered steps named in the surrounding prose.
3. Say what each trace/point is (single shot, average, simulation overlay, background-subtracted).
4. Main text: story figures only. SI: surveys, diagnostics, fit confidence regions, protocols.
5. In LaTeX, prefer `\begin{figure}[H]` when the figure must stay with its explanation; `\includegraphics` width typically `0.7–\linewidth`–`\linewidth`; `\label{fig:kebab-case}`; refer as `Figure~\ref{…}`.
6. Prefer figures under `writeups/paper/figures/` (self-contained); do not rely on the handbook gather tree at compile time.

## Caption checklist

Self-contained template:

```text
[What it is]. (a) … (b) … Conditions: [T, resolution, normalization].
Axes/units/measure as needed.
```

Must include **feature + conditions + units/resolution (or measure)** when relevant.

Claim↔figure (see [`writeups/paper/STYLE.md`](../../../writeups/paper/STYLE.md)):

- Caption names the experiment (e.g. equal-$N$ resample vs jackknife).
- Raw-count axes state what zero and a bar at $1$ mean.
- Engineered quantities (forced strata) are labelled as such.

## Anti-patterns

- Prose lists three steps; figure panels show something else
- Caption omits units, resolution, or panel identity
- Main-text figure that belongs in SI
- Caption that reprints the entire Methods section
- Handbook Sample Card / Key findings voice in captions
- Citing one experiment’s hard numbers as if they were read off a different figure

