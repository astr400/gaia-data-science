# Valency literature audit — Parts I–II

Date: 2026-12-06. Sources: arXiv (primary); Valency `list_sources` also reports PubMed, bioRxiv, medRxiv, PsyArXiv, ChemRxiv, SocArXiv, EarthArXiv, Hub. Access: CLI OAuth token bridge (`scripts/valency_mcp_bridge.py`) while Agents Window `user-valency` OAuth was stuck. Protocol: [valency-handbook-research](../.cursor/skills/valency-handbook-research/SKILL.md).

Claims audited against live `writeups/handbook/ch11`–`ch14`, `ch21`–`ch23` (HEALPix parent $N=219{,}086$; volume $N=21{,}964$).

## 1.1 Parent sample (`ch11_parent_sample`)

**Claims.** HEALPix level-8 cluster draw with known $p$; not a complete LF; Malmquist / volume bias remain; footprint = discrete random pixels.

| Paper | Tag | Why |
| --- | --- | --- |
| Górski et al. 2005 — HEALPix framework (`astro-ph/0409513`) | supports | Defines equal-area isolatitude pixels used in the Sample Card. |
| Everall & Boubert 2022 — Gaia-verse V selection functions (`2111.04127`) | supports | Formal selection functions for Gaia astrometry subsamples; warns against uncorrected catalogue subsets. |
| Castro-Ginard et al. 2023 — Estimating DR3 subsample selection functions (`2303.17738`) | supports | Multidimensional cuts reshape who enters a science sample. |
| Rix et al. / related “Forward model of the Gaia DR3 selection function” (`2610.32551`) | nuance | Forward-model selection; DR3 proxy; useful Open-avenue language, not required in 1.1 prose. |
| 1611.09190 — HEALPix density maps of Gaia-scale datasets | out of scope | Viz tooling, not survey design for TAP parents. |

**Gaps.** Few papers describe *random pixel-cluster* parents as a TAP workaround; literature emphasises full selection functions. Handbook honesty about design variance is the right diverge.

**Cite actions.** **Add now:** Górski2005, Everall2022 (or CastroGinard2023). Prefer Everall2022 + Górski2005 for 1.1.

## 1.2 Astrometric quality (`ch12_astrometric_quality`)

**Claims.** $\poe\ge 10$ baseline; $\sigma_{M_G}\approx 2.17/\varpi_{\mathrm{S/N}}$; Lutz–Kelker + zero-point at low S/N; RUWE ~1 for good single stars.

| Paper | Tag | Why |
| --- | --- | --- |
| Lutz & Kelker 1973 | supports | Already cited. |
| Lindegren et al. 2021 zero-point | supports | Already cited. |
| Lindegren 2018 RUWE note | supports | Already cited. |
| Bailer-Jones 2015 — Estimating distances from parallaxes (`1507.02105`) | supports | Didactic on when inverse-parallax fails (~20% fractional error). |
| 2504.11528 — Parallaxes for poor astrometric fits | nuance | How to treat bad fits; relevant when RUWE high / Part V. |
| Hierarchical zero-point papers (e.g. `1910.00398`) | nuance | Zero-point methods; handbook states it does not correct ZP. |

**Cite actions.** **Add now:** BailerJones2015 beside Lutz–Kelker for the $\poe$ floor pedagogy.

## 1.3 Photometric quality (`ch13_photometric_quality`)

**Claims.** Graded colour-error / $\poe$ stacks = selection function; strict stack thins faint/red/giant ends; `blended` hygiene not a hard cut.

| Paper | Tag | Why |
| --- | --- | --- |
| Everall & Boubert 2022 (`2111.04127`) | supports | Selection-function framing for Gaia science cuts. |
| Yang et al. 2021 — Correction to Gaia EDR3 photometric colours (`2101.07409`) | nuance | Colour systematics; not the handbook’s cut-stack demo. |
| Spatial uniformity / BP–RP checks (`2408.09779`) | nuance | Photometric uniformity; optional later. |

**Gaps.** DR4 `blended` flag literature is thin in arXiv hits; keep hygiene language local to DR4 docs.

**Cite actions.** Cross-cite Everall2022 from 1.1; no unique must-add beyond selection-function paper.

## 1.4 Clean local CMD (`ch14_clean_cmd`)

**Claims.** Field density CMD as working HR diagram; MS matches single-star model; giants / RC / sparse WD diverge.

| Paper | Tag | Why |
| --- | --- | --- |
| Babusiaux et al. 2018 — Observational HR diagrams (`1804.09378`) | supports | Already cited; archetype for Gaia CMDs under stated selections. |
| 2504.17361 — Stellar Physics Across the HR Diagram with Gaia | nuance | Review-style; Open avenues / Part III+. |
| 2612.03434 — Gaia DR4 bottom of the main sequence | nuance | DR4-era morphology; watch for published version. |

**Cite actions.** None required; Babusiaux2018 already anchors the section.

## 2.1 Sequences (`ch21_sequences`)

**Claims.** Morphological ridges; residual density leaves binary-proxy candidates above MS ($\Delta M_G\sim 0.75$).

| Paper | Tag | Why |
| --- | --- | --- |
| 2008.04684 — Modelling unresolved binaries of open clusters in CMD | supports | Photometric binary sequences / CMD residuals. |
| 2507.09622 — Millions of MS binaries from Gaia BP/RP | nuance | Spectra-driven binary census; beyond morphological boxes. |
| Red-clump XP catalogues (`2608.28522`) | out of scope | Specialised RC samples, not field ridge pedagogy. |

**Cite actions.** Optional later; 2.1 can stay morphology-first with cross-link to 2.2 literature.

## 2.2 Binaries / RUWE (`ch22_binaries`)

**Claims.** High-RUWE above MS; ~2.8% above 1.4 among published RUWE; phot ridge-excess and RUWE overlap only in part ($1{,}528$).

| Paper | Tag | Why |
| --- | --- | --- |
| Belokurov et al. 2020 — Unresolved stellar companions with Gaia DR2 (`2003.05467`) | supports | RUWE as unresolved-companion indicator; photocentre wobble. |
| Castro-Ginard et al. 2024 — Gaia DR3 detectability of unresolved binaries (`2404.14127`) | supports | Characterises RUWE imprints of binarity; Penoyre/Belokurov coauthors. |
| Penoyre et al. 2022 — Astrometric binaries in GCNS (`2202.06963`) | supports | Local RUWE/LUWE binary identification. |
| Arenou et al. 2023 multiplicity teaser | supports | Already cited in Part V NSS; DR3 proxy for multiplicity products. |
| 2511.02476 — Nominal thresholds / binary detectability extended mission | nuance | Future RUWE thresholds. |

**Cite actions.** **Add now:** Belokurov2020 and CastroGinard2024 (phot vs RUWE partial overlap claim).

## 2.3 Volume vs magnitude bias (`ch23_volume_bias`)

**Claims.** Dedicated volume HEALPix draw vs field parent; neither is a complete LF; comparing designs is the data-science question.

| Paper | Tag | Why |
| --- | --- | --- |
| Everall & Boubert 2022 (`2111.04127`) | supports | Completeness / selection for nearby / RV-like subsamples. |
| Castro-Ginard et al. 2023 (`2303.17738`) | supports | Subsample selection functions under cuts. |
| Truncated LF / Gaia-era LF papers (`1712.07937`) | nuance | LF estimation under truncation. |
| Gaia Catalogue of Nearby Stars (citing chain of Belokurov2020) | nuance | Benchmark volume-limited products. |

**Cite actions.** Reuse Everall2022 / CastroGinard2023; no extra must-add.

## Cross-cutting keepers

1. **Selection honesty** — Everall & Boubert Gaia-verse V; Castro-Ginard DR3 subsample SF.
2. **RUWE ≠ photometry** — Belokurov2020; Castro-Ginard2024; Penoyre2022.
3. **CMD morphology** — Babusiaux2018 (in refs).
4. **Parallax → distance** — Bailer-Jones2015 + Lutz–Kelker + Lindegren ZP (latter two in refs).
5. **Pixelisation** — Górski HEALPix.

## Cite actions summary (this pass)

| Key | Action |
| --- | --- |
| Gorski2005 | add now → 1.1 |
| BailerJones2015 | add now → 1.2 |
| Everall2022 | add now → 1.1 / 2.3 |
| Belokurov2020 | add now → 2.2 |
| CastroGinard2024 | add now → 2.2 |
| CastroGinard2023 | optional (overlap with Everall2022) |

## Parts III–V

Completed in the full-spine pass — see [valency-part3-research.md](valency-part3-research.md), [valency-part4-research.md](valency-part4-research.md), [valency-part5-research.md](valency-part5-research.md), and the master index [valency-handbook-research.md](valency-handbook-research.md).

## Status (2026-12-06 Pass 0)

Re-checked `ch11`–`ch23` Sample Cards / Key findings against this audit. Core numbers unchanged: field parent $N=219{,}086$; volume $N=21{,}964$; ridge residual / RUWE overlap claims intact. Minor TeX drift only: volume Sample Card now also notes $1{,}025$ blended in the volume draw — no re-search required. Cite actions from this report are already in `references.tex`. Full-spine continuation: [`valency-handbook-research.md`](valency-handbook-research.md).

## Bridge note

Agents Window MCP may still show `needsAuth` after Hub Continue. Working path: `agent mcp login valency` → `uv run python scripts/valency_mcp_bridge.py <tool> --arg …`. Do not commit tokens.
