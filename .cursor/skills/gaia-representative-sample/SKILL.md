---
name: gaia-representative-sample
description: >-
  Builds representative Gaia catalogue subsets: complete fetches of small
  selections, random_index windows sized below the row cap, stratified
  random_index bands for the field parent, and per-request disk cache. Use when
  sampling gaia_source or joined DR4 tables, avoiding bare TOP bias, or resuming
  cached TAP quests.
---

# Representative Gaia samples

## Design (public TAP)

A `TOP N` that actually truncates is not scientific: unordered `TOP` returns
archive early-stop order (HEALPix / `source_id`) and imprints sky structure.
`ORDER BY random_index` over a large selection aborts on public TAP, so the code
never relies on it. Every fetch must return **all** rows of its selection (or of
a stated `random_index` window); `TOP` is only a safety cap set above the
expected count.

| `sampling_mode` | When | How |
| --- | --- | --- |
| `complete` | `COUNT(*)` of the selection ≤ target | Fetch every row |
| `random_index_window` | Larger selections (joins to `vari_*`, `nss_*`, `ap_*`) | `s.random_index BETWEEN 0 AND hi`, with `hi` sized so the window holds ≈ target rows; a capped result shrinks the window and retries |
| bands (field parent) | `gaia_source` field CMD | Tile contiguous bands of width `page_size`; `TOP page_size` per band ≈ completes it (`fetch_sample`) |
| `strip` | Sparse geometric cuts that time out | Dec or $(l,b)$ strips; disclose in the Sample Card |
| `cone_complete` | Cluster / association cones | Whole cone, no truncating cap |

Helper: `gaia_common.query_cache.fetch_selection(select, from_where, name=…,
cache_dir=…, target_n=…)` returns a `SelectionFetch` whose `.meta(name)` goes
straight into `write_simple_manifest(queries=[…])`. It records `n_total` (exact
from `COUNT(*)`, or estimated as window rows / window fraction), so Sample Cards
can state *N retained of N total*.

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
- Joined / capped selections: `gaia_common.query_cache.fetch_selection`.
- One-shots / cones: `gaia_common.query_cache.fetch_adql_cached` (no truncating `TOP`).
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
