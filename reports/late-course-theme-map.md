# Late-course theme map (Weeks 12–16)

Bridge from [astro-study](https://github.com/astr400/astro-study) Weeks 12–16 into
gaia-data-science via exploratory `20-*` notebooks. Modules reuse the shared
**1% field parent** and existing complete cones / 100 pc sphere. They stay out of
`writeups/handbook/` until a later promotion decision. Tracker:
[`course-concept-roadmap.md`](course-concept-roadmap.md).

## Testable vs theory-only

| Week | Theme | Gaia-testable with current caches | Already in handbook | Theory-only (skip) |
| --- | --- | --- | --- | --- |
| 12 | Proto-stars / PMS | Upper Sco above-MS locus; Hayashi→Henyey morphology vs MESA; YSO variability | 3.4, 5.1, `18-04` | Jeans collapse, H₂ dissociation |
| 13 | Low-mass evolution | Field MS/TO/RGB/RC ridges; Pleiades isochrone; Pop I/II via Spec [M/H]+kinematics | 2.1, 3.2, 3.3 | SC limit, He-flash microphysics |
| 15 | High-mass evolution | Luminous envelope / plane concentration; α-elements; massive variables | 5.1, 4.3; high-mass chapter retired | Core collapse, neutrinos |
| 16 | Remnants / BH | WD cooling track fine structure (complete 100 pc); NSS/RUWE **unseen-companion** candidates | 3.3, 2.2, 5.3 | NS EOS, Kerr horizons; naming individual BHs without external confirmation |

What **1% newly helps:** denser field ridges, rarer luminous-end bins, shared-footprint Spec/chem/NSS/variability intersections. What it does **not** replace: complete Pleiades/Upper Sco cones and the complete 100 pc sphere.

## Cache pointers

| Cache | Path key | Used by |
| --- | --- | --- |
| Field parent (1%, 7 864 level-8 pixels) | `01-poc-hr-diagram` → `gaia_source_sample.parquet` | `20-01`, `20-02` backdrop, `20-04`, `20-05` |
| Complete 100 pc sphere | `03-volume-limited-cmd` | `20-03` |
| Upper Sco cone + PMS | `08-03-young-association-cmd` | `20-02` |
| MESA track reuse | `18-04-mesa-envelopes` + sibling `astro-psets` | `20-02` |
| Variability census | `15-01-variability-census` | `20-04` |
| NSS∩parent | `16-01-nss-solution-census` → `nss_all_types.parquet` | `20-04`, `20-05` |
| Published prefix (0.178%) | `pixel_order(20261205)[:1400]` of the 1% parent | `20-01` design comparison |

## First-wave modules

| Id | Week → handbook | Baseline | Second view | Verdict |
| --- | --- | --- | --- | --- |
| `20-01-field-evolutionary-ridges` | W13 → 2.1 | Part 2.1 ridge / box labels | denser hex CMD + block-to-block ridge scatter vs 1 400-pixel prefix | **support** |
| `20-02-pms-hayashi-henyey` | W12 → 3.4 | ΔM_G ≥ 1 mag above field MS ridge | color-binned PMS vs Hayashi/Henyey MESA envelopes | **support** |
| `20-03-wd-cooling-structure` | W16 → 3.3 | polygonal WD box | cooling-track density / IQR width | **support** |
| `20-04-luminous-envelope` | W15 → 5.1 / retired high-mass | M_G < 0 luminous cut | plane concentration + variability + RUWE/NSS | **support** |
| `20-05-unseen-compact-companions` | W16 → 2.2 / 5.3 | Part 5.3 RUWE-by-type | Orbital/SB candidate class; no BH labels | **support** |

## Verdicts

| Module | Key numbers | Note |
| --- | --- | --- |
| `20-01` | N=1 220 183 vs prefix 219 086; ridge scatter ratio ≈0.46 | 1% MS ridge scatters about half as much as the 0.178% prefix, near the sample-size expectation (corrected 2027-01-02) |
| `20-02` | N_PMS=1 302; median ΔM_G ≈2.38 vs field ≈0.78 | PMS strip clearly above field; MESA Hayashi/Henyey panels reused |
| `20-03` | N_WD=10 877; mean IQR width ≈0.46 mag | Track width resolvable well beyond pedagogy N≈801 |
| `20-04` | N_lum=17 548; plane ratio ≈1.32; NSS enrich ≈2.11 | Structured (plane + binaries); still avoid stellar-mass language |
| `20-05` | N_cand=5 758 (Orbital 262 / SB1 3 082 / AstroSpectroSB1 2 414); ASB finite-RUWE=0 | Candidate class + MNAR honesty; no BH/NS IDs; no K/a₀ mass function |

## Handbook promotion recommendations

1. **`20-01` → promoted** into Part 2.1 (ridge scatter / $1\%$ ridges).
2. **`20-02` → stay exploration** (MESA HR stays out unless a Gaia-plane mapping is added).
3. **`20-03` → promoted** into Part 3.3 (cooling-track density + IQR; no DA/DB / Q-branch).
4. **`20-04` → not promoted** (high-mass chapter stays retired).
5. **`20-05` → promoted** into Part 5.3 (unseen-companion candidates; no BH labels).

See also spine-gap promotions in [spine-gap-theme-map.md](spine-gap-theme-map.md).
