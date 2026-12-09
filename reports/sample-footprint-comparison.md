# Sample footprint comparison: 0.178% vs 1% sky

Date: 2026-12-08. No new TAP downloads. Field and shared-footprint metrics
are recomputed from the assembled 1% caches; the published 1,400-pixel parent
is exactly the same-permutation **prefix** of the 7,864-pixel draw
(`pixel_order(20261205)[:1400]`).

| Design | Pixels (level 8) | Sky fraction | Notes |
| --- | ---: | ---: | --- |
| Published legacy parent | 1,400 | 0.178% | Handbook Sample Cards before this migration |
| Common 1,400-pixel prefix | 1,400 | 0.178% | Filter 1% Parquets by HEALPix-8 ∈ prefix |
| Expanded field / joins | 7,864 | 1.00% | Canonical after handbook migration |
| Volume / WD | — | complete $\varpi>10$ | Parallax sphere, not a sky fraction |

Collection cost (products listed below): ~1.5 GiB on disk; ~8 h wall time on
anonymous ESA TAP (2026-12-08), including one volume abort/retry pass.

## Core science quantities

| Quantity | Legacy published | 1,400 prefix (recomputed) | Expanded (recomputed) |
| --- | ---: | ---: | ---: |
| Field parent $N$ | 219,086 | 219,086 | 1,220,183 |
| Plane fraction $\|b\|<10^\circ$ | $0.439\pm0.020$ | $0.4386\pm0.0202$ | $0.4537\pm0.0086$ |
| High-RUWE fraction (all rows) | $0.0259\pm0.0004$ | $0.0259\pm0.0004$ | $0.02649\pm0.00021$ |
| Plane $N$ / pole $\|b\|>50^\circ$ | 96,100 / 13,713 | 96,100 / 13,713 | 553,582 / 72,032 |
| Volume $N$ / WD box | 21,964 / 801 | n/a (not sky) | 273,042 / 10,877 |
| Phot–Spec raw → clean | 14,209 → 421 | 49,969 → 1,458 | 280,175 → 8,096 |
| Phot–Spec median $\Delta[\mathrm{M/H}]$ | $+0.05$ dex | $+0.014$ dex | $+0.006$ dex |
| Mg+Si+Ni finite intersection | 316 (mild-flag published) | 984 | 5,386 |
| Mg+Si+Ni mild-flag ($max\_digit=1$) | 316 | 60 | 272 |

### Design notes

- **Jackknife SE** on the plane fraction shrinks $\pm0.020\to\pm0.0086$ as expected
  for more tiles (Budget 2). The point estimate edges up ($0.439\to0.454$) because
  the added tiles are a larger random sky draw, not a bias correction.
- **Volume / WD** are a complete $d<100\,\mathrm{pc}$ sphere. Legacy 21,964 / 801
  reconstruct exactly by applying the old level-4 × 240-pixel HEALPix draw to the
  complete 100 pc Parquet. Expanded WDs are the full sphere box ($N=10{,}877$).
- **Phot–Spec / chem legacy joins** used independent `target_n` HEALPix draws, not
  the shared 1,400-pixel parent. Those hashed quest Parquets were superseded by
  the L8×50 shared-footprint fetch; legacy Ns above are the published handbook
  values. Prefix and expanded columns use the shared footprint.
- **Chemistry flag caveat:** the adaptive exporter falls back to
  `flags_gspspec_mild` when strict clean is empty. Mild-clean $N$ can **drop**
  (316 → 272) even while the finite Mg+Si+Ni intersection grows (316-class →
  5,386). Handbook panels should state which flag tier is plotted; this report
  keeps the raw intersection as the apples-to-apples sky-fraction comparison.

## Product disk footprint

| Analysis id | Role | Cache size |
| --- | --- | ---: |
| `01-poc-hr-diagram` | Field parent | 422 MiB |
| `11-01-ap-xp-teaser` | GSP-Phot join | 593 MiB |
| `14-01-tge-vs-stellar-extinction` | TGE ∩ stellar | 252 MiB |
| `03-volume-limited-cmd` | 100 pc sphere | 147 MiB |
| `12-01-ap-rvs-gspspec` | Phot–Spec | 89 MiB |
| `16-01-nss-solution-census` | NSS ∩ parent | 25 MiB |
| `15-01-variability-census` | Vari classes | 12 MiB |
| `13-01-ap-chem-abundances` | Mg teaser | 7.3 MiB |
| `17-01-ap-chem-multi-element` | Mg+Si+Ni | 6.4 MiB |
| **Sum (these nine)** | | **~1.5 GiB** |

## What the handbook migration does

1. Make $K=7864$ the default field parent (`DEFAULT_N_PIXELS`).
2. Rebuild derived sightline / extcorr / NSS-overlap caches from the 1% parent.
3. Regenerate handbook and brief figures; refresh Sample Cards and Key findings
   to the expanded column (not the prefix).
4. Keep this report as the audit trail for pre-1% locked Ns.

Recompute helpers: `analyses/01-poc-hr-diagram/scripts/01_cmd_figures.py`
(jackknife), `analyses/08-01-local-wd-sequence/scripts/01_wd_figures.py` (WD box),
`gaia_common.gspspec_flags` (Phot–Spec / chem flags).
