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
`ORDER BY random_index` over a large selection aborts on public TAP, and even a
non-truncating `TOP` can move the planner off the `random_index` index past the
60 s anonymous limit. Every fetch returns **all** rows of its selection (or of a
stated `random_index` window), with no `TOP`.

| `sampling_mode` | When | How |
| --- | --- | --- |
| `complete` | `COUNT(*)` of the selection ≤ target | Fetch every row |
| `random_index_window` | Larger selections (joins to `vari_*`, `nss_*`, `ap_*`) | `COUNT(*)` probes size `hi` so `s.random_index BETWEEN 0 AND hi` holds ≈ target rows; every row is then fetched in uncapped sub-bands |
| bands (field parent) | `gaia_source` field CMD | Tile `random_index` 0…`random_index_max` with uncapped bands of width `chunk_size` (100k ≈ 6.5k rows, under the 60 s anonymous limit) via `fetch_sample` |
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
- Low-level one-shots: `gaia_common.query_cache.fetch_adql_cached` (no truncating `TOP`).
- TAP transport: [gaia-dr4-access](../gaia-dr4-access/SKILL.md).

```bash
uv run fetch-gaia-sample --status
uv run fetch-gaia-sample --print-adql
uv run fetch-gaia-sample --max-new-chunks 5
uv run fetch-gaia-sample --assemble-only
```

Defaults: 30 bands × 100k `random_index` ≈ 1.9e5 rows after the server-side
cuts (only ≈6.5% of indices pass $\varpi/\sigma_\varpi\ge 10$ and the flux S/N
floors). Parent SELECT includes DR4 `blended` (classic
`phot_bp_rp_excess_factor` is not on `gaiadr4.gaia_source`).

## Quality cuts

TAP-side parallax/photometry S/N; local colour-error cut. State them in
notebooks — they define the **filtered** population the sample represents.

## Sparse or geometric selections

$\varpi>10\,\mathrm{mas}$ (`03-volume-limited-cmd`) and $|b|$ sightlines
(`06-extinction-sightlines`) use `fetch_selection` windows: `COUNT(*)` on a
`random_index` window is fast even when a row fetch over the whole selection is
not. Fall back to `strip` only if a window count itself times out, and say so in
the Sample Card. Manifest every fetch.
