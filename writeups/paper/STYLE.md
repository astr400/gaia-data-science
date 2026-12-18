# Research paper style (writeups/paper)

House style for the Gaia survey-design research article. Skills: [paper-prose](../../.cursor/skills/paper-prose/SKILL.md), [paper-figures](../../.cursor/skills/paper-figures/SKILL.md), [paper-tex](../../.cursor/skills/paper-tex/SKILL.md).

Virtues and patterns follow the sibling **how-to-write** project (Conn et al. + Collier): brevity, clarity, storytelling. Abstract/intro use promise → obstacle → “Here we …”. Results steps align with figure panels. Layering: short main text → Methods → SI.

## Fence vs handbook / brief

| Do (paper) | Do not (handbook pedagogy) |
| --- | --- |
| `article` research narrative | Sample Cards, Concept/Terms/Math beats |
| Plain names for uncertainty budgets | `\keyfindings` / pedagogical Budget labels as teaching chrome |
| Self-contained `figures/` | Relying on `writeups/handbook/figures/` at compile time |
| Main → Methods → SI | Seven Arabic `N.M` parts |

Gaia macros (`\parallax`, `\MG`, `\BpRp`) are fine here because the science is Gaia DR4.

## Thesis (v1)

**Survey design as science:** a reproducible HEALPix level-8 DR4 parent plus three uncertainty budgets (measurement / sampling design / estimator–definition), centered on jackknife design variance, graded CMD thinning, and volume vs \(G{<}14\) flux-cut \(M_G\) total variation on named selections (not complete LFs), with design effects as effective sample sizes. Methods honesty, not discovery claims.

## Claim↔figure alignment

Shared with handbook/brief ([TeX style guide](../../common/tex/style-guide.md)); research-article voice:

1. **One experiment per claim–figure pair** — jackknife SEs are text-only unless the figure is that jackknife; equal-$N$ design bars are a separate experiment.
2. **Axis honesty** — fraction vs count; engineered vs free measurement (e.g. forced latitude strata); say what zero and a bar at $1$ mean on a raw-count axis.
3. **Sample identity** — name field parent / equal-$N$ draw / volume footprint when quoting $N$.
4. **Estimator partners** — TV / “vs” name both histogram sides as labelled (volume vs magnitude limit, not a vague “field”).
5. **Promise ledger** — every Intro promise appears in Results or is cut (no dangling “foil”).
6. Captions: **feature + conditions + units**, including what a zero bar means.
7. **Rules stay out of the prose.** Apply these rules; don't narrate them. No "text-only; not read off Figure N", no build or repository instructions, no notes-to-self ("expand later", "a short acknowledgement follows…"). Data and code availability gets its own section, and credits go in Acknowledgements.

## Build

```bash
uv run build-paper
uv run build-paper --clean
```
