---
name: valency-handbook-research
description: >-
  Researches gaia-data-science handbook claims with Valency MCP (papers,
  authors, citing chains). Use when auditing writeup Key findings, refreshing
  citations, planning Open avenues, or the user asks to research a handbook
  section with Valency.
---

# Valency handbook research

Literature only. Sampling / TAP: [gaia-representative-sample](../gaia-representative-sample/SKILL.md). Pedagogy: [`STYLE.md`](../../../STYLE.md).

## Claim source of truth

1. Extract claims from the matching `writeup/chPS_*.tex` (Concept, Sample Card, Key findings).
2. Treat [`reports/writeup-review-guide.md`](../../../reports/writeup-review-guide.md) as secondary until refreshed — it may lag HEALPix / $N$ updates.
3. Do not invent TAP mechanics from papers; defer fetches to Gaia skills.

## Protocol

1. Confirm Valency can search: call `list_sources` once per session (or via the CLI token bridge below).
2. Prefer categories `astro-ph.GA`, `astro-ph.SR`, `astro-ph.IM` with date floors for DR3/DR4-era practice.
3. Seed from existing `\cite` keys in the chapter + Key findings bullets.
4. Search: `semantic_search_papers` and/or `search_by_title` / `search_by_abstract`; expand with `find_similar_papers`, `get_citing_papers`, author tools.
5. Cap ~5–8 keepers per section. Tag each **supports claim**, **nuance/diverge**, or **out of scope**.
6. Mark DR3 pipeline papers as **DR3 proxy** until a DR4 successor is cited.
7. Write briefs under `reports/` (not long abstracts into TeX).
8. Optional cite adds: Valency `export_papers_bibtex` → hand-convert to `\bibitem` in [`writeup/references.tex`](../../../writeup/references.tex). Flag **add now** only when a live claim is uncited.

## Parts I–II seed topics (live TeX)

| Section | Chapter | Seeds |
| --- | --- | --- |
| 1.1 | `ch11_parent_sample` | HEALPix equal-area / cluster samples, survey design variance, Malmquist bias, Gaia selection function |
| 1.2 | `ch12_astrometric_quality` | parallax S/N → $\sigma_{M_G}$, Lutz–Kelker, RUWE, parallax zero-point |
| 1.3 | `ch13_photometric_quality` | colour-error stacks as selection, flux S/N, blends |
| 1.4 | `ch14_clean_cmd` | Gaia observational HR diagrams (Babusiaux lineage), field CMD morphology |
| 2.1 | `ch21_sequences` | morphological ridges, residual density / binary sequence, red clump |
| 2.2 | `ch22_binaries` | RUWE binary proxy, unequal-$q$ CMD shifts, phot excess vs RUWE overlap |
| 2.3 | `ch23_volume_bias` | volume-limited vs magnitude-/S/N-limited samples, comparing designs |

Hard numbers to check against (do not invent): field parent $N=219{,}086$; volume $N=21{,}964$; RUWE$>1.4$ = $5{,}675/204{,}540$ with $14{,}546$ nulls; phot–RUWE overlap $1{,}528$; ridge residual candidates $35{,}683$ on $N=213{,}353$.

## Report shape

[`reports/valency-part1-2-research.md`](../../../reports/valency-part1-2-research.md) (or later `valency-partN-research.md`):

- Header: date, sources used, parts covered
- Per section: claims → keepers (id, year, one-line why, tag) → gaps → cite actions
- Closing: cross-cutting papers; stubs for later parts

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
