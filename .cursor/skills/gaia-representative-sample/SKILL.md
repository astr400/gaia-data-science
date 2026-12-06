---
name: gaia-representative-sample
description: >-
  Builds representative Gaia catalogue subsets: complete fetches of small
  selections, HEALPix level-8 cluster samples for the field parent and large
  joins, cone-complete geometric cuts, and per-request disk cache. Use when
  sampling gaia_source or joined DR4 tables, avoiding bare TOP bias, or resuming
  cached TAP quests.
---

# Representative Gaia samples

## Design (public TAP)

A `TOP N` that actually truncates is not scientific: unordered `TOP` returns
archive early-stop order (HEALPix / `source_id`) and imprints sky structure.
`ORDER BY random_index` over a large selection aborts on public TAP, and
contiguous `random_index` windows are too slow (~25 s + ~3.5 ms/row) for
parent-scale draws. Every fetch returns **all** rows of its selection (or of a
stated HEALPix pixel set), with no `TOP`.

| `sampling_mode` | When | How |
| --- | --- | --- |
| `complete` | `COUNT(*)` of the selection ≤ target | Fetch every row |
| `healpix_cluster` | Field parent and large joins | First $K$ pixels of a fixed random permutation of equal-area HEALPix pixels; every selected star inside those pixels. Parent default: level 8, $K=1400$ of $786432$, seed `20261205` via `fetch_sample` |
| `cone_complete` | Cluster / association cones | Whole cone, no truncating cap |
| `strip` | Sparse geometric cuts that time out | Dec or $(l,b)$ strips; disclose in the Sample Card |

Inclusion probability for a cluster sample is $p = K / N_{\mathrm{pix}}$
(uniform per star). Design variance is higher for spatially localised
populations than for a pure catalogue permutation — say so on the Sample Card.

Helper: `gaia_common.query_cache.fetch_selection(select, from_where, name=…,
cache_dir=…, target_n=…)` returns a `SelectionFetch` whose `.meta(name)` goes
straight into `write_simple_manifest(queries=[…])`. It records `n_total` (exact
from `COUNT(*)`, or estimated as $n/p$), so Sample Cards can state *N retained
of N total*.

## Cache

Bulk under `{GAIA_DS_CACHE_ROOT}/<analysis-id>/` (default
`~/.cache/gaia-data-science`). In-repo `analyses/<id>/data/` stays thin.

```text
{cache_root}/<id>/chunks/chunk_XXXX.parquet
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

Defaults: $1{,}400$ level-8 pixels ($\approx 0.178\%$ of sky). Parent SELECT
includes DR4 `blended` (classic `phot_bp_rp_excess_factor` is not on
`gaiadr4.gaia_source`).

## Quality cuts

TAP-side parallax/photometry S/N; local colour-error cut. State them in
notebooks — they define the **filtered** population the sample represents.

## Sparse or geometric selections

$\varpi>10\,\mathrm{mas}$ (`03-volume-limited-cmd`) and $|b|$ sightlines
(`06-extinction-sightlines`) use `fetch_selection` (complete or HEALPix
cluster). Fall back to `strip` only if needed, and say so in the Sample Card.
Manifest every fetch.
