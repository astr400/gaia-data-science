# gaia-data-science

Reproducible Gaia DR4 explorations: representative TAP samples, color–magnitude (HR) diagrams, the **Gaia Data Analysis Handbook** (`writeups/handbook/main.pdf`), a short **findings brief** (`writeups/brief/main.pdf`), a **research paper** (`writeups/paper/main.pdf`), and Cursor agent skills. License: MIT (Brent Allen Thorne).

## Setup

```bash
uv sync
uv run python -m ipykernel install --sys-prefix --name gaia-data-science
```

`uv sync` includes the `dust` group (`dustmaps`, `healpy`), which `build-handbook` needs for the `14-01` exporter. CUDA torch for the ML explorations is opt-in: `uv sync --group gpu`. GaiaXPy (XP spectra, `23-02`) is opt-in: `uv sync --group xp`. The SFD dust maps (~130 MB) are a one-time download into the cache:

```bash
uv run python -c "from gaia_common.dust_sfd import configure_dustmaps; configure_dustmaps(); from dustmaps.sfd import fetch; fetch()"
```

Requires Python ≥ 3.12 and network access to the [Gaia ESA Archive](https://gea.esac.esa.int/archive/). Handbook, brief, and paper PDFs need TeX Live (`pdflatex`; optional `latexmk`).

## Cache layout

Bulk samples live outside the git tree. Default root is `~/.cache/gaia-data-science/`;
override with `GAIA_DS_CACHE_ROOT` (for example a fast local disk).

```text
~/.cache/gaia-data-science/
  <analysis-id>/
    gaia_source_sample.parquet
    manifest.json
    chunks/
```

In-repo `analyses/<id>/data/` stays thin. Scratch / export figures: `analyses/<id>/img/`. Handbook figures: `writeups/handbook/figures/`.

## Fetch a representative sample

```bash
uv run fetch-gaia-sample --status
uv run fetch-gaia-sample --max-new-chunks 5
uv run fetch-gaia-sample --assemble-only
# Canonical handbook parent is 1% sky (7,864 level-8 pixels; default).
uv run fetch-gaia-sample
uv run fetch-gaia-sample --assemble-only
```

## Analyses vs writeups

| Tree | Role |
| --- | --- |
| [`analyses/`](analyses/) | Numbered concept demos (notebooks + `img/`) |
| [`writeups/handbook/`](writeups/handbook/) | Gaia Data Analysis Handbook → [`main.pdf`](writeups/handbook/main.pdf) |
| [`writeups/brief/`](writeups/brief/) | Findings TLDR → [`main.pdf`](writeups/brief/main.pdf) |
| [`writeups/paper/`](writeups/paper/) | Research article → [`main.pdf`](writeups/paper/main.pdf) |

```bash
uv run jupyter lab analyses/01-poc-hr-diagram/notebooks/01-poc-hr-diagram.ipynb
uv run build-handbook
uv run build-handbook --clean
uv run build-brief
uv run build-brief --clean
uv run build-paper
uv run export-video-stills --list
uv run export-video-stills --all
```

`build-brief` reuses figures already gathered under `writeups/handbook/figures/` (run `build-handbook` first). `build-writeup` remains a deprecated alias for `build-handbook`. Video stills copy analysis `img/` into [`exports/video_stills/`](exports/video_stills/) for educational packs ([`reports/video-stills-contract.md`](reports/video-stills-contract.md)). House style: [`STYLE.md`](STYLE.md). Agent map: [`AGENTS.md`](AGENTS.md).

## Analyses

| Analysis | Status | Description |
| --- | --- | --- |
| [`01-poc-hr-diagram`](analyses/01-poc-hr-diagram/) | complete | POC CMD / HR diagram |
| [`02-01-interactive-cmd`](analyses/02-01-interactive-cmd/) | complete | Interactive CMD sliders |
| [`02-02-cmd-selection-bias`](analyses/02-02-cmd-selection-bias/) | complete | Strict vs loose cut stacks |
| [`03-volume-limited-cmd`](analyses/03-volume-limited-cmd/) | complete | Local volume CMD |
| [`04-cmd-population-clusters`](analyses/04-cmd-population-clusters/) | complete | Ridges / HDBSCAN / residuals |
| [`05-ruwe-binary-cmd`](analyses/05-ruwe-binary-cmd/) | complete | RUWE binary proxy |
| [`06-extinction-sightlines`](analyses/06-extinction-sightlines/) | complete | Plane vs high-latitude |
| [`07-open-cluster-cmd`](analyses/07-open-cluster-cmd/) | complete | Pleiades + isochrone overlays |
| [`08-01-local-wd-sequence`](analyses/08-01-local-wd-sequence/) | complete | Local WD sequence |
| [`08-02-moving-groups-kinematics`](analyses/08-02-moving-groups-kinematics/) | complete | Kinematic clumps |
| [`08-03-young-association-cmd`](analyses/08-03-young-association-cmd/) | complete | Young association / PMS |
| [`09-01-pulsators-cmd`](analyses/09-01-pulsators-cmd/) | complete | Cepheids + RR Lyrae / P–L sketch |
| [`09-02-nss-orbits-cmd`](analyses/09-02-nss-orbits-cmd/) | complete | NSS orbits vs RUWE |
| [`09-03-high-mass-outliers`](analyses/09-03-high-mass-outliers/) | complete | Luminous CMD outliers |
| [`10-01-extinction-corrected-cmd`](analyses/10-01-extinction-corrected-cmd/) | complete | Observed vs $A_G$-corrected CMD |
| [`11-01-ap-xp-teaser`](analyses/11-01-ap-xp-teaser/) | complete | GSP-Phot $T_{\mathrm{eff}}$ / Kiel / [M/H] |
| [`12-01-ap-rvs-gspspec`](analyses/12-01-ap-rvs-gspspec/) | complete | GSP-Spec vs GSP-Phot $[\mathrm{M/H}]$ / $T_{\mathrm{eff}}$ |
| [`13-01-ap-chem-abundances`](analyses/13-01-ap-chem-abundances/) | complete | $[\mathrm{Mg/Fe}]$ / $[\mathrm{Ca/Fe}]$ vs $[\alpha/\mathrm{Fe}]$ |
| [`14-01-tge-vs-stellar-extinction`](analyses/14-01-tge-vs-stellar-extinction/) | complete | TGE map $A_0$ vs stellar $A_{0,\star}$ |
| [`15-01-variability-census`](analyses/15-01-variability-census/) | complete | Multi-class `vari_*` CMD census |
| [`16-01-nss-solution-census`](analyses/16-01-nss-solution-census/) | complete | NSS `solution_type` census vs RUWE |
| [`17-01-ap-chem-multi-element`](analyses/17-01-ap-chem-multi-element/) | complete | α (Mg, Si) vs iron-peak (Ni) chemistry |
| [`18-01-kinematic-density`](analyses/18-01-kinematic-density/) | exploration | Window vs HDBSCAN; not in the handbook |
| [`18-02-abundance-mixture`](analyses/18-02-abundance-mixture/) | exploration | $[\mathrm{Mg/Fe}]$ cut vs mixture; not in the handbook |
| [`18-03-variability-separator`](analyses/18-03-variability-separator/) | exploration | Logistic vs network on `vari_*`; not in the handbook |
| [`18-04-mesa-envelopes`](analyses/18-04-mesa-envelopes/) | exploration | Hayashi / Henyey on existing MESA tracks; not in the handbook |
| [`20-01`…`20-05`](reports/late-course-theme-map.md) | exploration | Course-bridge Weeks 12–16 (`support`; not in handbook yet) |
| [`21-01`…`21-07`](reports/spine-gap-theme-map.md) | exploration | Spine gaps (ABL/5D/design weights…; mixed support/cut) |
| [`23-01-kiel-gspphot-artefacts`](analyses/23-01-kiel-gspphot-artefacts/) | exploration | GSP-Phot Kiel artifacts: extinction block, WD streak, library edges; not in the handbook |
| [`23-02-streak-wd-xp`](analyses/23-02-streak-wd-xp/) | exploration | XP spectra of the GSP-Phot Kiel streak: white dwarfs vs 6500 K dwarfs; not in the handbook |
| [`23-04-wd-cooling-branches`](analyses/23-04-wd-cooling-branches/) | exploration | White dwarf A/B branches: Hβ differs; labeled-composition threshold cut; not in the handbook |
| [`24-01-mdwarf-gap`](analyses/24-01-mdwarf-gap/) | exploration | M dwarf gap detected in the 100 pc sample; in the handbook, §2.1 |
| [`24-02-tidal-circularization`](analyses/24-02-tidal-circularization/) | exploration | Circularization seen at short period; transition-period tests cut; not in the handbook |
| [`24-03-halo-sequences`](analyses/24-03-halo-sequences/) | exploration | Blue and red high-velocity main sequences; in the handbook, §2.1 |
| [`24-04-wide-wd-pairs`](analyses/24-04-wide-wd-pairs/) | exploration | Wide white dwarf pairs; cooling-order test cut (rerun at 5,000 au); not in the handbook |

Roadmap (incl. `19-*` / `20-*` / `21-*` trackers): [`reports/course-concept-roadmap.md`](reports/course-concept-roadmap.md).  
Gaia handbook: [`writeups/handbook/main.pdf`](writeups/handbook/main.pdf) — pointer [`reports/hr-cmd-study-guide.md`](reports/hr-cmd-study-guide.md).  
Findings brief: [`writeups/brief/main.pdf`](writeups/brief/main.pdf) — pointer [`reports/findings-brief.md`](reports/findings-brief.md).  
Research paper: [`writeups/paper/main.pdf`](writeups/paper/main.pdf).  
Review guide: [`reports/writeup-review-guide.md`](reports/writeup-review-guide.md).  
Science + code review (paper spine): [`reports/science-code-review.md`](reports/science-code-review.md).

## Reports

- [`reports/gaia-dr4-release.md`](reports/gaia-dr4-release.md) — DR4 release briefing (size, processing, selection, known issues)
- [`reports/hr-cmd-study-guide.md`](reports/hr-cmd-study-guide.md) — thin pointer to `writeups/handbook/main.pdf`
- [`reports/findings-brief.md`](reports/findings-brief.md) — thin pointer to `writeups/brief/main.pdf`
- [`reports/striking-figures.md`](reports/striking-figures.md) — most striking figures, ranked, with what not to claim
- [`reports/writeup-review-guide.md`](reports/writeup-review-guide.md) — handbook review synthesis / claim checklist
- [`reports/course-concept-roadmap.md`](reports/course-concept-roadmap.md) — concept roadmap
- [`reports/late-course-theme-map.md`](reports/late-course-theme-map.md) — Weeks 12–16 → `20-*` verdicts
- [`reports/spine-gap-theme-map.md`](reports/spine-gap-theme-map.md) — spine gaps → `21-*` verdicts
- [`reports/gaia-dr4-gaia-source-fields.md`](reports/gaia-dr4-gaia-source-fields.md) — field guide

## Credits

This work has made use of data from the European Space Agency (ESA) mission *Gaia* ([https://www.cosmos.esa.int/gaia](https://www.cosmos.esa.int/gaia)), processed by the *Gaia* Data Processing and Analysis Consortium (DPAC). Cite DR4 papers and follow [Gaia data citation guidelines](https://www.cosmos.esa.int/web/gaia-users/credits).
