---
name: valency-handbook-research
description: >-
  Researches and validates gaia-data-science handbook Key findings with Valency
  MCP (papers, authors, citing chains). Use when auditing citations, validating
  results against literature (historic confirm vs candidate novelty), refreshing
  Open avenues, or the user asks to research a handbook section with Valency.
---

# Valency handbook research

Literature only. Sampling / TAP: [gaia-representative-sample](../gaia-representative-sample/SKILL.md). Pedagogy: [`STYLE.md`](../../../STYLE.md).

## Claim source of truth

1. Extract claims from the matching `writeups/handbook/chPS_*.tex` (Concept, Sample Card, Key findings).
2. Treat [`reports/writeup-review-guide.md`](../../../reports/writeup-review-guide.md) as secondary until refreshed — it may lag HEALPix / $N$ updates.
3. Do not invent TAP mechanics from papers; defer fetches to Gaia skills.

## Cite-audit protocol

1. Confirm Valency can search: call `list_sources` once per session (or via the CLI token bridge below).
2. Prefer categories `astro-ph.GA`, `astro-ph.SR`, `astro-ph.IM` with date floors for DR3/DR4-era practice.
3. Seed from existing `\cite` keys in the chapter + Key findings bullets.
4. Search: `semantic_search_papers` and/or `search_by_title` / `search_by_abstract`; expand with `find_similar_papers`, `get_citing_papers`, author tools.
5. Cap ~5–8 keepers per section. Tag each **supports claim**, **nuance/diverge**, or **out of scope**.
6. Mark DR3 pipeline papers as **DR3 proxy** until a DR4 successor is cited.
7. Write briefs under `reports/` (not long abstracts into TeX).
8. Optional cite adds: Valency `export_papers_bibtex` → hand-convert to `\bibitem` in [`writeups/handbook/references.tex`](../../../writeups/handbook/references.tex). Flag **add now** only when a live claim is uncited.

## Result-validation protocol

Use when verifying handbook **results** against literature (historic observation vs under-documented / candidate novelty). Do **not** claim discovery in TeX.

For each Key-findings bullet (or atomic hard number), assign exactly one primary tag:

| Tag | Meaning |
| --- | --- |
| `historic_confirm` | Matches a known result / classic Gaia or stellar-astrophysics observation |
| `consistent_nuance` | Literature agrees in direction but differs in sample, cuts, or scale |
| `candidate_novelty` | Quantitative claim or design-specific comparison sparsely covered; Open-avenues watch |
| `selection_artifact` | Expected once Sample Card cuts are stated (MNAR, caps, HEALPix design variance) |
| `literature_gap` | Little comparable work found; do not upgrade to novelty without evidence |

Hedge `candidate_novelty` as “not found as a quantified twin for this design,” never “we discovered.”

Validation report schema: [`reports/valency-validation-spine.md`](../../../reports/valency-validation-spine.md) — per-section ledger (claim → anchors → tag → rationale) + historic / novelty summaries + explicit non-claims.

## Seed topics (live TeX)

### Parts I–II

| Section | Chapter | Seeds |
| --- | --- | --- |
| 1.1 | `ch11_parent_sample` | HEALPix equal-area / cluster samples, survey design variance, Malmquist bias, Gaia selection function |
| 1.2 | `ch12_astrometric_quality` | parallax S/N → $\sigma_{M_G}$, Lutz–Kelker, RUWE, parallax zero-point |
| 1.3 | `ch13_photometric_quality` | colour-error stacks as selection, flux S/N, blends |
| 1.4 | `ch14_clean_cmd` | Gaia observational HR diagrams (Babusiaux lineage), field CMD morphology |
| 2.1 | `ch21_sequences` | morphological ridges, residual density / binary sequence, red clump |
| 2.2 | `ch22_binaries` | RUWE binary proxy, unequal-$q$ CMD shifts, phot excess vs RUWE overlap |
| 2.3 | `ch23_volume_bias` | volume-limited vs magnitude-/S/N-limited samples, comparing designs |

### Part III

| Section | Chapter | Seeds |
| --- | --- | --- |
| 3.1 | `ch31_dust` | plane vs pole reddening, Gaia extinction, sightline selection |
| 3.2 | `ch32_clusters` | open-cluster CMDs, didactic isochrones (not $\chi^2$ fits), Pleiades membership |
| 3.3 | `ch33_white_dwarfs` | local WD sequence, crystallisation Q-branch |
| 3.4 | `ch34_young` | Upper Sco / PMS above ZAMS, Hayashi–Henyey, bend-age caveats |

### Part IV

| Section | Chapter | Seeds |
| --- | --- | --- |
| 4.1 | `ch41_extcorr` | catalogue $A_G$ / $E(BP-RP)$, extinction-corrected CMDs, selection on published $A_G$ |
| 4.2 | `ch42_phot_vs_spec` | GSP-Phot vs GSP-Spec, metallicity offset / Kiel diagrams |
| 4.3 | `ch43_rvs_chemistry` | ap_chem Mg/Si/Ni, $\alpha$ vs iron-peak |
| 4.4 | `ch44_map_vs_stellar` | TGE vs stellar $A_0$, map–star extinction diverge |

### Part V

| Section | Chapter | Seeds |
| --- | --- | --- |
| 5.1 | `ch51_variability` | Gaia variability classes on CMD |
| 5.2 | `ch52_pulsators` | Cepheid/RR Lyr P–L, Wesenheit $W_{G,BP-RP}$ |
| 5.3 | `ch53_nss_overlap` | NSS solution_type vs RUWE, Orbital vs EclipsingBinary |

Hard numbers: refresh from Sample Cards after exporters run. Do not invent $N$; do not prefer stale review-guide counts over TeX.

## Report shape

Master index: [`reports/valency-handbook-research.md`](../../../reports/valency-handbook-research.md).

Per-part cite briefs: `reports/valency-part1-2-research.md`, `valency-part3-research.md`, `valency-part4-research.md`, `valency-part5-research.md`.

Result validation: [`reports/valency-validation-spine.md`](../../../reports/valency-validation-spine.md) (historic_confirm vs candidate_novelty ledger).

Each part brief: header → per section claims / keepers / gaps / cite actions.

## Valency access

Prefer the IDE MCP namespace `user-valency` when authenticated.

If Agents Window OAuth is stuck (`needsAuth` after Hub Continue), use the **CLI token bridge**:

```bash
uv run python scripts/valency_mcp_bridge.py list_sources
uv run python scripts/valency_mcp_bridge.py semantic_search_papers \
  --arg 'query=...' --arg 'category=astro-ph.GA' --arg 'limit=6' --arg 'sources=["arxiv"]'
```

Tokens come from a successful `agent mcp login valency` (`mcp-auth.json` under the Cursor project for the canonical Data path). Never commit tokens. Hub Direct API bearer in `~/.cursor/mcp.json` `headers` is an alternate.

Register: one row in [`AGENTS.md`](../../../AGENTS.md) Skills table.
