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
| `healpix_cluster` | Field parent and large joins | First $K$ pixels of a fixed random permutation of equal-area HEALPix pixels; every selected star inside those pixels. Published handbook parent: level 8, $K=1400$ of $786432$, seed `20261205`. Shared science footprint: $K=7864$ ($1\%$ sky), same seed/prefix |
| `cone_complete` | Cluster / association cones | Whole cone, no truncating cap |
| `strip` | Sparse geometric cuts that time out | Dec or $(l,b)$ strips; disclose in the Sample Card |

Inclusion probability for a cluster sample is $p = K / N_{\mathrm{pix}}$
(uniform per star). Design variance is higher for spatially localised
populations than for a pure catalogue permutation — say so on the Sample Card.

Helper: `gaia_common.query_cache.fetch_selection(select, from_where, name=…,
cache_dir=…, sky_fraction=0.01)` (or legacy `target_n=…`) returns a
`SelectionFetch` whose `.meta(name)` goes straight into
`write_simple_manifest(queries=[…])`. It records `n_total` (exact from
`COUNT(*)`, or estimated as $n/p$), so Sample Cards can state *N retained of N
total*.

**Shared footprint:** level-8 draws use `sample.pixel_order(PIXEL_SEED)` (not
`seed + level`). Joins with `sky_fraction=0.01` take the same first 7,864 pixels
as `fetch-gaia-sample --n-pixels 7864`.

## 1% sky collection

```bash
# Field parent (reuses cached chunks 0–13 from the 1,400-pixel prefix)
uv run fetch-gaia-sample --n-pixels 7864

# Joins / EB / YSO: build scripts pass sky_fraction=0.01 (≤50 px/query)
# 100 pc sphere: 03-volume-limited-cmd uses complete (parallax > 10), not 1% sky
# NSS: HEALPix on nss_two_body_orbit alone, then local merge to parent
```

CLI default remains $K=1400$. Handbook figures and Sample Cards stay on that
published parent until a follow-on explicitly regenerates them. Do not chase 5%
sky on heavy joins — one 5% join already blows a ~6 h TAP budget.

`MAX_SAMPLE_PIXELS` (8,000) caps the **total** selected pixel list so a 1%
level-8 draw stays at level 8. Per-request size is separate
(`DEFAULT_MAX_PIXELS_PER_QUERY=50`). Never let a large $K$ coarsen the grid to
level 6/5 for joins.

## Avoiding TAP ABORTs (batch size)

Anonymous ESA TAP often **ABORTs** jobs near ~60 s. Do not fight that with
retries of the same oversized query — shrink the request.

Ladder on `ap_rvs` ⋈ `gaia_source` ⋈ `ap_xp` (+ optional `ap_chem`), 2026-12-06:

| Batch | Result | Notes |
| --- | --- | --- |
| L8 × 50 | COMPLETED | **Production default** (~11 s, best margin under load) |
| L8 × 80–120 | COMPLETED | Fine when archive is quiet |
| L8 × 150 | COMPLETED | ~43 s — little margin |
| L7 × 80 | COMPLETED* | Fast when quiet; under load poll GETs often `RemoteDisconnected` |
| L7 × 100 | COMPLETED | ~64 s — risky |
| L7 × 150 | ABORTED | Do not use for 3-table joins |

\*Distinguish **UWS `ABORTED`** (query too heavy) from **HTTP connection abort**
while polling (retry the same job URL — `gaia_common.tap` reconnects).

**Defaults in code** (`fetch_selection`):

- `max_pixels_per_query=50` (`DEFAULT_MAX_PIXELS_PER_QUERY`)
- `sky_fraction=…` forces level 8 (or `sample_level`) without coarsening
- On UWS `ABORTED`, `_fetch_healpix_batch` halves the pixel batch automatically
- Multi-table builds: `try_count=False` (skip COUNT/probe queries that abort easily)
- TAP poll: reconnect on `RemoteDisconnected` without restarting the UWS job

**Agent rules when fetching:**

1. Prefer `fetch_selection` / `fetch_adql_cached` with HEALPix pixel clauses —
   never bare truncating `TOP`.
2. For joins (`ap_rvs`, `ap_xp`, `ap_chem`): keep `max_pixels_per_query≤50`
   unless a fresh ladder on that ADQL shows larger batches finish in ≲30 s.
3. If UWS phase is `ABORTED`, rely on automatic halving (or cut manually) — do
   not only bump retries. If the error is `RemoteDisconnected` / connection
   abort, rely on tap reconnect (same job); only then shrink batches.
4. Skip full-selection `COUNT(*)` on heavy joins (`try_count=False`).
5. Cache every batch under `quests/` / `chunks/`; resume is free on rerun.
6. Field parent: `fetch-gaia-sample --n-pixels 7864` for the shared 1% footprint
   (default CLI stays 1,400 for the published handbook parent).
7. If a multi-table join keeps ABORTing even at ≤50 pixels (e.g.
   `nss_two_body_orbit` ⋈ `gaia_source`), **do not keep retrying the join**.
   HEALPix-sample the small table alone on the shared pixels, then merge
   photometry locally from the cached field parent (or `IN (...)` batches of
   ~500–800 when the parent id list is small).

## Cache

Bulk under `{GAIA_DS_CACHE_ROOT}/<analysis-id>/` (default
`~/.cache/gaia-data-science`). In-repo `analyses/<id>/data/` stays thin.

```text
{cache_root}/<id>/chunks/chunk_XXXX.parquet
{cache_root}/<id>/chunks/progress.json
{cache_root}/<id>/gaia_source_sample.parquet
{cache_root}/<id>/manifest.json
{cache_root}/<id>/quests/   # join / one-shot ADQL batches
```

## API and CLI

- Python: `SampleConfig`, `fetch_sample`, `load_sample`, `ONE_PERCENT_N_PIXELS` in `gaia_common.sample`.
- Joined / capped selections: `gaia_common.query_cache.fetch_selection` (`sky_fraction` or `target_n`).
- Low-level one-shots: `gaia_common.query_cache.fetch_adql_cached` (no truncating `TOP`).
- TAP transport: [gaia-dr4-access](../gaia-dr4-access/SKILL.md).

```bash
uv run fetch-gaia-sample --status
uv run fetch-gaia-sample --print-adql
uv run fetch-gaia-sample --max-new-chunks 5
uv run fetch-gaia-sample --n-pixels 7864   # 1% sky; resumes past cached prefix
uv run fetch-gaia-sample --assemble-only
```

Defaults: $1{,}400$ level-8 pixels ($\approx 0.178\%$ of sky). Parent SELECT
includes DR4 `blended` (classic `phot_bp_rp_excess_factor` is not on
`gaiadr4.gaia_source`).

## Quality cuts

TAP-side parallax/photometry S/N; local colour-error cut. State them in
notebooks — they define the **filtered** population the sample represents.

## Sparse or geometric selections

$\varpi>10\,\mathrm{mas}$ (`03-volume-limited-cmd`) is a **complete** volume
sphere (not 1% sky). $|b|$ sightlines (`06-extinction-sightlines`) use
`fetch_selection` (complete or HEALPix cluster). Fall back to `strip` only if
needed, and say so in the Sample Card. Manifest every fetch.
