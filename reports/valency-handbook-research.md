# Valency handbook research — master index

Date: 2026-12-06. Full-spine literature audit of the Gaia Data Analysis Handbook (`1.1`–`5.3`). Access: CLI token bridge ([`scripts/valency_mcp_bridge.py`](../scripts/valency_mcp_bridge.py)). Skill: [valency-handbook-research](../.cursor/skills/valency-handbook-research/SKILL.md).

## Part reports

| Parts | Report |
| --- | --- |
| I–II Foundations & populations | [valency-part1-2-research.md](valency-part1-2-research.md) |
| III Galactic context | [valency-part3-research.md](valency-part3-research.md) |
| IV Parameters & chemistry | [valency-part4-research.md](valency-part4-research.md) |
| V Time-domain & NSS | [valency-part5-research.md](valency-part5-research.md) |

## Result validation

Full-spine Key findings vs literature (historic confirm vs candidate novelty, hedged): [valency-validation-spine.md](valency-validation-spine.md).

## Cross-cutting themes

1. **Selection honesty** — Everall & Boubert Gaia-verse V; Castro-Ginard subsample SFs; requiring published $A_G$ / Spec flags / NSS joins is itself a selection.
2. **Estimator disagreement** — Phot vs Spec $[\mathrm{M/H}]$; TGE vs stellar $A_0$; RUWE vs photometric ridge-excess vs NSS `solution_type`.
3. **DR3 → DR4 proxy** — Andrae / Recio-Blanco / Eyer / Arenou pipeline papers describe methods whose DR4 tables the handbook uses; footer in `references.tex` already states this.
4. **Binaries** — Belokurov/Penoyre RUWE; Castro-Ginard detectability; Arenou multiplicity; Mowlavi eclipsing binaries.
5. **Pixel / survey design** — Górski HEALPix; handbook cluster parent is a TAP design choice, not SRS purity.

## Open avenues map ([`conclusion.tex`](../writeups/handbook/conclusion.tex))

| Avenue | Literature status |
| --- | --- |
| XP/RVS coefficient spectra & epoch light curves | Gap in this audit (DataLink / archive products); Rimoldini/Eyer classify catalogue labels, not epoch series. |
| Fuller `ap_chem` element set | Recio-Blanco2023 + element papers (`2302.03979`); handbook Mg/Si/Ni teaser is intentional. |
| NSS without fixed-$N$ caps | Arenou2023 / Mowlavi2023 describe full catalogues; teaching caps are pedagogy, not literature. |
| Draw design variance (pixels vs windows) | Everall2022 + handbook frontmatter; few papers on HEALPix *cluster* TAP parents specifically. |
| Volume- vs magnitude-complete LFs | Flagged open on purpose; LF truncation papers exist (`1712.07937`) but not added. |
| Mixtures / kinematic clustering / `vari_*` classifiers | Exploration `analyses/18-*`; Rimoldini2023 is the class taxonomy. |
| External 3D dust vs $A_G$ / TGE / $A_0$ | Chen2019 plane maps; Gaia+APOGEE (`2601.10595`); keep as Open avenue. |
| Theory / new tracks | Out of Valency scope for this pass. |

## Global cite-action table

### Already cited (keep)

Prusti2016, Babusiaux2018, LutzKelker1973, Lindegren2018, Lindegren2021, Andrae2023, RecioBlanco2023, Delchambre2023, Eyer2023, Arenou2023, Madore1982, Ripepi2019, Tremblay2019, Hayashi1961, Henyey1955, Paxton2011, Gorski2005, BailerJones2015, Everall2022, Belokurov2020, CastroGinard2024.

### Add now (this full-spine pass)

| Key | Section | Paper |
| --- | --- | --- |
| Chen2019 | 3.1 | 3D plane dust reddening maps |
| Alfonso2023 | 3.2 | Gaia astrometric view of Pleiades et al. |
| Luhman2020 | 3.4 | Upper Sco census with Gaia |
| Danielski2018 | 4.1 | Empirical Gaia $G$ extinction coefficient |
| Eyer2018 | 5.1 | Variables on the colour–absolute magnitude diagram |
| Rimoldini2023 | 5.1 | DR3 all-sky variability classification |
| Mowlavi2023 | 5.3 | DR3 eclipsing-binary catalogue |

### Later (optional)

Gaia-ESO vs GSP-Spec (`2407.04204`); Gaia-band PWZ (`2201.01126`); GSP-Spec extinction catalogue (`2606.03541`); CastroGinard2023 SF (overlaps Everall2022).

## Hard-number checklist (TeX vs conclusion)

| Quantity | TeX source | Conclusion / notes |
| --- | --- | --- |
| Field parent $N$ | 219,086 (`ch11`/`ch14`) | Matches |
| Volume $N$ | 21,964 (`ch23`) | Matches |
| Plane / pole | 96,100 / 13,713 (`ch31`) | Matches |
| WD box | 801 (`ch33`) | Matches |
| Upper Sco ≥1 mag | 1,304 (1,231 cool / 5 hot) (`ch34`) | Matches |
| Phot−Spec [M/H] median | +0.05 dex on clean Spec $N=421$ (`ch42` / conclusion) | Matches `export_meta` (0.048) |
| Extinction-corrected parent | $N=218{,}503$ of 219,086 (`ch41`) | Matches |
| Chem teasers | Mg teaser $N=437$; multi-element $N=316$ (`ch43`) | Matches |
| Map vs stellar $A_0$ | $N=65{,}000$ (`ch44`) | Matches |
| NSS RUWE fractions | ≈94% Orbital / ≈5% EB / ≈21% SB1 (`ch53` / conclusion) | Matches `16-01` meta (0.938 / 0.046 / 0.214) |
| High-RUWE field | $N=5{,}675$ (`ch22` / `ch53`) | Matches |

## Sources used

Valency `list_sources`: PubMed, arXiv (primary for this audit), bioRxiv, medRxiv, PsyArXiv, ChemRxiv, SocArXiv, EarthArXiv, Hub. Citation graph ≈482M edges.
