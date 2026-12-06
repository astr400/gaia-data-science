---
name: gaia-representative-sample
description: >-
  Builds representative Gaia catalogue subsets with stratified random_index
  bands, ORDER BY random_index, quality cuts, and per-request disk cache. Use
  when sampling gaia_source, avoiding bare TOP bias, or resuming cached TAP quests.
---

# Representative Gaia samples

## Design (public TAP)

Bare `TOP` without `random_index` is not scientific. Unordered `TOP` inside a
band returns archive early-stop order (HEALPix / `source_id`) and can imprint
northern Dec.

**Spatially honest stratified sample:** tile `random_index` with disjoint bands;
in each band request `TOP page_size … ORDER BY random_index` so the band returns
a contiguous slice of the Gaia random permutation (all-sky modulo quality cuts).

**Fallback** if `ORDER BY` times out: a tight `random_index BETWEEN a AND b`
window sized to the target count (no unordered `TOP`).

## Cache

Bulk under `{GAIA_DS_CACHE_ROOT}/<analysis-id>/` (default
`~/.cache/gaia-data-science`). In-repo `analyses/<id>/data/` stays thin.

```text
{cache_root}/<id>/chunks/chunk_<lo>_<hi>.parquet
{cache_root}/<id>/chunks/progress.json
{cache_root}/<id>/gaia_source_sample.parquet
{cache_root}/<id>/manifest.json
```

## API and CLI

- Python: `SampleConfig`, `fetch_sample`, `load_sample` in `gaia_common.sample`.
- One-shots / cones: `gaia_common.query_cache.fetch_adql_cached`.
- TAP transport: [gaia-dr4-access](../gaia-dr4-access/SKILL.md).

```bash
uv run fetch-gaia-sample --status
uv run fetch-gaia-sample --print-adql
uv run fetch-gaia-sample --max-new-chunks 5
uv run fetch-gaia-sample --assemble-only
```

Defaults aim for ~250–500k filtered rows (~60 × 5k bands). Parent SELECT includes
DR4 `blended` (classic `phot_bp_rp_excess_factor` is not on `gaiadr4.gaia_source`).

## Quality cuts

TAP-side parallax/photometry S/N; local colour-error cut. State them in
notebooks — they define the **filtered** population the sample represents.

## When stratified `random_index` is not enough

Sparse cuts (e.g. $\varpi>10\,\mathrm{mas}$) or geometric $|b|$ sightlines
often abort with large `random_index` windows on public TAP. Prefer Dec-strip
or $(l,b)$-strip `TOP` early-stop via `gaia_common.query_cache.fetch_adql_cached`,
then apply the same local quality family. Manifest every fetch. Examples:
`03-volume-limited-cmd`, `06-extinction-sightlines`.
