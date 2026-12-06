---
name: gaia-dr4-access
description: >-
  Accesses Gaia DR4 via the ESA Archive TAP using gaia_common.tap (requests).
  Use when writing ADQL, choosing gaiadr4 table names, launching sync or async
  jobs, caching results, or citing Gaia DR4 credits.
---

# Gaia DR4 access

## Entry points

- Archive UI: https://gea.esac.esa.int/archive/
- TAP: `https://gea.esac.esa.int/tap-server/tap`
- **This repo:** `gaia_common.tap.run_adql` (`requests` against ESA sync/async). Do **not** use `astroquery.gaia.Gaia` job waiters for production fetches.

All DR4 TAP tables need the **`gaiadr4.`** prefix (e.g. `gaiadr4.gaia_source`).

## Main tables (Phase-1 `gaia_source` scope)

| Table | Role |
| --- | --- |
| `gaiadr4.gaia_source` | ~2e9 sources with high-quality astrometry **and** photometry |
| `gaiadr4.all_source_astrometry` | Astrometry for ~2.8e9 processed sources |
| `gaiadr4.all_source_photometry` | Photometry for nearly all processed sources |
| `gaiadr4.all_source_flags` | Product availability flags |

Prefer `gaia_source` for CMD work unless the science needs the full processed set.

Handbook joins (Parts IV–V):

| Table | Role |
| --- | --- |
| `gaiadr4.vari_cepheid` / `vari_rrlyrae` | Pulsator class + period `pf` |
| `gaiadr4.nss_two_body_orbit` | Orbital solutions (`period`, `solution_type`, …) |

Join to `gaia_source` on `source_id` for photometry / quality cuts; cache with `fetch_adql_cached`. Prefer HEALPix / cone / complete modes from [gaia-representative-sample](../gaia-representative-sample/SKILL.md) — not unordered `TOP`.

Extinction on `gaia_source` itself (DR4): `ag` ($A_G$), `ebpminrp` ($E(\mathrm{BP}-\mathrm{RP})$), `extinction_origin`. Use for corrected CMDs ($M_{G,0}=M_G-A_G$).

XP-based APs: `gaiadr4.ap_xp` (`teff_gspphot`, `logg_gspphot`, `mh_gspphot`, …). Join to `gaia_source` on `source_id`.

RVS-based APs: `gaiadr4.ap_rvs` (`teff_gspspec`, `logg_gspspec`, `mh_gspspec`, `alphafe_gspspec`, …). Elemental abundances in `gaiadr4.ap_chem` (`mgfe_gspspec`, `sife_gspspec`, `nife_gspspec`, `cafe_gspspec`, …). Join to `gaia_source` (Phot vs Spec diverge; Mg vs bulk `[α/Fe]`; α Si vs iron-peak Ni).

TGE extinction map: `gaiadr4.total_galactic_extinction_map_opt` (`a0_median`, HEALPix-9). Join via `healpix_id = floor(source_id / 2^35 / 64)`. Compare to stellar `azero_gspphot` — map is total column, not $A_{0,\star}$.

Variability beyond pulsators: `vari_eclipsing_binary` (`frequency` → $P=1/\nu$), `vari_yso`, `vari_flaring_star`, … Join to `gaia_source`. DataLink epoch photometry / XP spectra when the archive DataLink endpoint is healthy (`MEAN_SPECTRUM_XP`, `EPOCH_PHOTOMETRY`).

## Jobs and size

- Stratified representative samples: use [gaia-representative-sample](../gaia-representative-sample/SKILL.md) (`fetch_sample` defaults to async).
- One-shot cones / small ADQL: `gaia_common.query_cache.fetch_adql_cached` or `tap.run_adql`.
- Never download wholesale catalogues (~400 TB release; `gaia_source` alone ~586 GB).

### Abort budget (public TAP)

Two different failures:

1. **UWS `ABORTED`** — query too heavy (~60 s server kill). Shrink HEALPix
   pixels per request.
2. **HTTP `RemoteDisconnected` / connection abort** — poll or results GET
   dropped. `gaia_common.tap` reconnects to the **same** job URL; do not treat
   this as a reason to enlarge retries of a new oversized query.

| Query class | Safe starting batch | Avoid |
| --- | --- | --- |
| `gaia_source` only / cones | Existing `fetch_sample` chunks / complete cones | Contiguous `random_index` windows at parent scale |
| `ap_xp` ⋈ `gaia_source` | ≤50 level-8 pixels / request | Full-selection COUNT on the join |
| `ap_rvs` ⋈ `ap_xp` ⋈ `gaia_source` (± `ap_chem`) | **L8 × ~50** (default under load) | L7 × ≥100; L7 × 150; COUNT probes |
| `vari_*` / `nss_*` joins | Complete or small HEALPix draws | Oversized multi-OR pixel clauses |

Defaults: `fetch_selection(..., max_pixels_per_query=50)`. On UWS ABORT, halve
pixels per request. Prefer `try_count=False` + stated `n_total` for heavy joins.
Details: [gaia-representative-sample](../gaia-representative-sample/SKILL.md).

```bash
uv run fetch-gaia-sample --status
uv run fetch-gaia-sample --max-new-chunks 5
uv run fetch-gaia-sample --assemble-only
```

Helpers: `gaia_common.tap.run_adql`, `gaia_common.sample.fetch_sample`, `gaia_common.query_cache.fetch_adql_cached` / `fetch_selection`.

## Credits

On every public product print the ESA/DPAC acknowledgement (mission URL, DPAC consortium URL, Multilateral Agreement funding sentence, ESA Gaia Archive URL) and cite the Gaia mission paper — do **not** paste the bare instruction “Follow Gaia data citation guidelines”. Reference text: https://www.cosmos.esa.int/web/gaia-users/credits. Known issues: https://www.cosmos.esa.int/web/gaia/dr4-known-issues.

Datamodel: https://gea.esac.esa.int/archive/documentation/GDR4/Gaia_archive/chap_datamodel/
