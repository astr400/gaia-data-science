# Gaia DR4 `gaia_source` field guide

Companion to the [01-poc-hr-diagram](../analyses/01-poc-hr-diagram/) analysis. Sources: [DR4 content overview](https://www.cosmos.esa.int/web/gaia/dr4), [datamodel](https://gea.esac.esa.int/archive/documentation/GDR4/Gaia_archive/chap_datamodel/), and an empirical profile of this project’s cached sample.

**Cache path:** bulk Parquet and per-request chunks for this sample live under
`~/.cache/gaia-data-science/01-poc-hr-diagram/` by default
(override root with `GAIA_DS_CACHE_ROOT`). In-repo `analyses/*/data/` is a thin placeholder.

## DR4 landscape (short)

| Table | Role | Scale |
| --- | --- | --- |
| `gaiadr4.gaia_source` | High-quality astrometry **and** photometry; consolidated best model per source | ~2.00×10⁹ rows, ~586 GB |
| `gaiadr4.all_source_astrometry` | Astrometry for nearly all processed sources | ~2.79×10⁹ |
| `gaiadr4.all_source_photometry` | Photometry for nearly all processed sources | ~2.79×10⁹ |
| `gaiadr4.all_source_flags` | Product / availability flags | ~2.79×10⁹ |
| `gaiadr4.all_source_rvs` | RVS-derived parameters | ~3.1×10⁸ |

DR4 publishes ~2.8×10⁹ processed sources in all; `gaia_source` is the HQ subset used for most CMD / HR work. Epoch and image products are huge (DataLink); they are out of scope for this POC.

**TAP prefix:** always `gaiadr4.` in ADQL.

## What `gaia_source` contains

One row per HQ source. Unlike DR3, parameters are **consolidated** across modules (e.g. binary vs single-star astrometry). Origin flags (`astrometry_origin`, `g_photometry_origin`, `colour_origin`) record which pipeline supplied each block.

Join key for other tables: `source_id`.

## Column groups (POC subset)

### Identifiers and sampling

| Column | Unit / type | Role |
| --- | --- | --- |
| `source_id` | long | Unique source identifier (encodes HEALPix) |
| `random_index` | long | Random permutation $0\ldots N-1$ for representative subsets |

### Coordinates

| Column | Unit | Role |
| --- | --- | --- |
| `ra`, `dec` | deg | ICRS position |
| `l`, `b` | deg | Galactic longitude / latitude |

### Astrometry

| Column | Unit | Role |
| --- | --- | --- |
| `parallax` | mas | Absolute parallax $\varpi$ |
| `parallax_error` | mas | Formal uncertainty |
| `parallax_over_error` | — | $\varpi/\sigma_\varpi$ |
| `pmra`, `pmdec` | mas yr⁻¹ | Proper motion |
| `ruwe` | — | Renormalised unit weight error (astrometric goodness-of-fit) |
| `astrometry_origin` | string | Module that supplied the astrometry |

### Photometry

| Column | Unit | Role |
| --- | --- | --- |
| `phot_g_mean_mag` | mag | Mean G (Vega) |
| `phot_bp_mean_mag`, `phot_rp_mean_mag` | mag | Mean BP, RP |
| `bp_rp` | mag | $\mathrm{BP}-\mathrm{RP}$ colour |
| `phot_*_mean_flux_over_error` | — | Flux S/N (errors are asymmetric in mag space) |
| `g_photometry_origin`, `colour_origin` | string | Photometry / colour provenance |

### Spectroscopy (sparse)

| Column | Unit | Role |
| --- | --- | --- |
| `radial_velocity` | km s⁻¹ | Mean RV when available |
| `radial_velocity_error` | km s⁻¹ | Formal RV uncertainty |

## Absolute magnitude for HR / CMD

$$
M_G = G + 5\log_{10}(\varpi_{\mathrm{mas}}) - 10
$$

Requires $\varpi > 0$. Implemented in `gaia_common.cmd.absolute_g_magnitude`.

## Sampling guidance

1. Prefer `random_index` windows over bare `TOP`.
2. On the **public** ESA TAP, complete small-window scans often abort (~60 s). Large-band `TOP` early-stop completes (~10 s). This project uses **stratified TOP per `random_index` band**, caches each request under `{GAIA_DS_CACHE_ROOT}/<analysis-id>/chunks/`, and reassembles after every success. See [gaia-representative-sample](../.cursor/skills/gaia-representative-sample/SKILL.md).
3. Within-band TOP order can correlate with sky position (`source_id` / HEALPix). Always plot the footprint. Treat “representative” as stratified across `random_index`, not automatically all-sky until complete windows or `ORDER BY random_index` pagination are feasible.
4. Quality cuts (`parallax_over_error`, flux S/N, colour error) define a **filtered** population (nearby / high-S/N heavy).

Known issues: [DR4 known issues](https://www.cosmos.esa.int/web/gaia/dr4-known-issues) (parallax columns may be flagged there).

## Empirical profile (this repo’s sample)

Cached sample assembled 2026-12-05: **270,149** filtered rows from **280,000** raw TAP rows (56 × TOP 5000 bands). Profile file: [`analyses/01-poc-hr-diagram/data/column_profile.csv`](../analyses/01-poc-hr-diagram/data/column_profile.csv).

| Column | Missing | Min | Median | Max |
| --- | --- | --- | --- | --- |
| `parallax` (mas) | 0% | 0.063 | 0.66 | 286 |
| `parallax_over_error` | 0% | 10 | 22 | ~1.2×10⁴ |
| `phot_g_mean_mag` | 0% | 4.7 | 16.3 | 20.6 |
| `bp_rp` | 0% | −0.50 | 1.39 | 6.60 |
| `absolute_g_mag` | 0% | −5.8 | 5.22 | 21.8 |
| `radial_velocity` | ~58% | — | — | — |
| `ruwe` | ~6.7% | 0.59 | 1.01 | 67 |

**Footprint note (this sample):** equatorial Dec is concentrated at high northern latitudes in the current cache (archive TOP order within bands). Revisit sampling when TAP allows `ORDER BY random_index` or complete windows if an all-sky draw is required.

## Credits

ESA Gaia + DPAC. Cite the DR4 papers and follow [Gaia citation guidelines](https://www.cosmos.esa.int/web/gaia-users/credits).
