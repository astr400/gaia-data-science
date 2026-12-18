# Course-concept Gaia roadmap

This roadmap organises a **dual mission**: astrophysics fundamentals Gaia can
test, and proper data science (stated selection, reproducible samples, honest
estimator comparison). Sibling [astro-study](https://github.com/astr400/astro-study)
supplies physics language; analyses here demonstrate both on DR4 samples.

## Purpose

- Concept → simple model → sample/cuts → Gaia demonstrates → Gaia diverges.
  Support or cut: omit weak claims the figures cannot show; foils rare.
- Keep interiors / MESA runs in the theory lane; didactic isochrone overlays
  are allowed where coeval data justify them.
- Never download wholesale Gaia tables. Sample with HEALPix cluster draws
  (or complete/cone selections) and record every fetch in a manifest
  ([gaia-representative-sample](../.cursor/skills/gaia-representative-sample/SKILL.md)).
  Fetch mechanics stay in skills / README.

## Entry point

**Gaia Data Analysis Handbook (single PDF):** `uv run build-handbook` → [`writeups/handbook/main.pdf`](../writeups/handbook/main.pdf). Markdown pointer: [`hr-cmd-study-guide.md`](hr-cmd-study-guide.md). Review synthesis: [`writeup-review-guide.md`](writeup-review-guide.md). Analyses own notebooks only — not per-concept PDFs.

The handbook is **five parts** with Arabic `N.M` sections, framed by a short preface and coda ([STYLE.md](../STYLE.md)). Absolute magnitude (parallax $\varpi$ in mas):

$$
M_G = G + 5\log_{10}(\varpi_{\mathrm{mas}}) - 10
$$

Skills: [gaia-dr4-access](../.cursor/skills/gaia-dr4-access/SKILL.md), [gaia-representative-sample](../.cursor/skills/gaia-representative-sample/SKILL.md), [gaia-hr-cmd](../.cursor/skills/gaia-hr-cmd/SKILL.md).

## Handbook map (five parts)

| Part | Chapter | Writeup | Driving analyses |
| --- | --- | --- | --- |
| **I** Foundations & sample hygiene | Parent sample | `ch11_parent_sample` | `01-poc-hr-diagram` |
| | Astrometric quality | `ch12_astrometric_quality` | `01-poc-hr-diagram`, `02-02-cmd-selection-bias` |
| | Photometric quality | `ch13_photometric_quality` | `01-poc-hr-diagram`, `02-02-cmd-selection-bias` |
| | Clean local CMD | `ch14_clean_cmd` | `01-poc-hr-diagram`, `03-volume-limited-cmd` |
| **II** Populations & binaries | Sequences / ridges | `ch21_sequences` | `04-cmd-population-clusters`, `20-01` |
| | Binaries / RUWE | `ch22_binaries` | `05-ruwe-binary-cmd` |
| | Volume vs magnitude bias | `ch23_volume_bias` | `03-volume-limited-cmd`, `02-02-cmd-selection-bias`, `21-05` |
| **III** Galactic context & benchmarks | Dust / extinction | `ch31_dust` | `06-extinction-sightlines`, `14-01-tge-vs-stellar-extinction` |
| | Open clusters / isochrones | `ch32_clusters` | `07-open-cluster-cmd`, `21-03` |
| | White dwarfs | `ch33_white_dwarfs` | `08-01-local-wd-sequence`, `20-03` |
| | Young stars / cool boundary | `ch34_young` | `08-03-young-association-cmd` (bend ages: `18-04` exploration) |
| | Moving groups | `ch35_moving_groups` | `08-02-moving-groups-kinematics`, `21-04` |
| **IV** Stellar parameters & chemistry | Extinction-corrected CMDs | `ch41_extcorr` | `10-01-extinction-corrected-cmd` |
| | Phot vs Spec | `ch42_phot_vs_spec` | `11-01-ap-xp-teaser`, `12-01-ap-rvs-gspspec` |
| | RVS chemistry | `ch43_rvs_chemistry` | `13-01-ap-chem-abundances`, `17-01-ap-chem-multi-element` |
| | Map vs stellar $A_0$ | `ch44_map_vs_stellar` | `14-01-tge-vs-stellar-extinction` |
| **V** Time-domain & variability | Variability classes | `ch51_variability` | `15-01-variability-census` |
| | Pulsators / P–L | `ch52_pulsators` | `09-01-pulsators-cmd`, `21-02` |
| | NSS overlap | `ch53_nss_overlap` | `09-02-nss-orbits-cmd`, `16-01-nss-solution-census`, `20-05` |

## Concept map

Each theme lists driving questions, Gaia levers, course vocabulary pointers, a proposed `analyses/<id>/` target, and prerequisites. Scaffold with `plan.md` → `notebooks/` → `img/` figures; the handbook is the single [`writeups/handbook/`](../writeups/handbook/) PDF.

### Part I — Building the observational HR diagram

**Observables & absolute magnitude.** How does parallax turn into $M_G$? When does the distance modulus stop being trustworthy?

**Gaia levers.** `parallax`, `parallax_over_error`; derived `absolute_g_mag`.

**Analysis.** Baseline path in `01-poc-hr-diagram` ([gaia-hr-cmd](../.cursor/skills/gaia-hr-cmd/SKILL.md)).

**Representative sampling.** What HEALPix cluster size and seed make a diagram representative vs pretty?

**Gaia levers.** Level-8 pixel cluster sample; `manifest.json` (ADQL, cuts, SHA-256).

**Analysis.** `01-poc-hr-diagram`.

**Selection on the CMD.** How do quality and volume cuts reshape who appears — faint MS, cool dwarfs, distant giants?

**Gaia levers.** `parallax_over_error`; BP/RP flux S/N; `ruwe`; parallax floors.

**Analysis.** `02-02-cmd-selection-bias` (complete) → `ch12_astrometric_quality` / `ch13_photometric_quality`.

### Part II — Populations & binaries

**Local volume / bias.** Volume-limited vs magnitude- / S/N-limited views of the local Galaxy.

**Analysis.** `03-volume-limited-cmd` (complete) → `ch23_volume_bias`.

**Field sequences / ridges.** Where do evolutionary stages sit as density ridges — MS, RGB, red clump, white dwarfs?

**Course language.** Week 3 HR diagram; Week 13 post-MS taxonomy (observational ridges, not interior models).

**Analysis.** `04-cmd-population-clusters` → `ch21_sequences`.

**MS width / binary proxy.** Do high-RUWE stars sit above the single-star sequence? Gaia alone does not yield mass ratios $q$.

**Course language.** Week 3 binaries; Week 8 mass–luminosity / MS width as **proxy** only.

**Analysis.** `05-ruwe-binary-cmd` (complete) → `ch22_binaries`.

### Part III — Galactic context & benchmarks

**Extinction / ISM.** Plane vs high-latitude sightlines; colour excess and missing blue stars.

**Course language.** Week 11 $A_\lambda$, $E(B-V)$ — observational counterpart.

**Analysis.** `06-extinction-sightlines` (complete) → `ch31_dust`.

**Open clusters / isochrones.** One coeval sequence; didactic overlays, not $\chi^2$ age fits.

**Course language.** Week 13 clusters and isochrones (schematic).

**Analysis.** `07-open-cluster-cmd` → `ch32_clusters`.

**WD, kinematics, young stars.** Remnants edge, moving groups, PMS locus — still within `gaia_source`.

| Theme | Course language | Gaia lever | Notes |
| --- | --- | --- | --- |
| Remnants edge | Week 16 white dwarfs | Local WD sequence density | complete: `08-01-local-wd-sequence` → `ch33_white_dwarfs` |
| Kinematics / moving groups | Week 3 common origin | Coherent $(\mu,\varpi)$ clumps | complete: `08-02` + `21-04` → `ch35_moving_groups` (3.5) |
| Young / PMS locus | Weeks 11–12 Hayashi / Henyey | Association members above the ZAMS | complete: `08-03-young-association-cmd` → `ch34_young` |
| Pulsators | Week 10 $\kappa$-strip, P–L | Variability products + parallax | complete: `09-01-pulsators-cmd` → `ch52_pulsators` |
| High-mass outliers | Weeks 15–16 | Luminous / rare CMD outliers | complete: `09-03-high-mass-outliers` (retired from handbook) |
| NSS orbits | Week 3 binaries (solutions) | `nss_two_body_orbit` ⋈ `gaia_source` | complete: `09-02-nss-orbits-cmd` → `ch53_nss_overlap` |

## Prioritized sequence (after the POC)

Pedagogy through-line (writeup + analyses): **observe → diverge → correct /
error**. Phases build that arc — Phase~1 observes the CMD and names selection
divergence; Phase~2 isolates populations where the field diverges; Phase~3–4
apply specialised DR4 products as corrections or alternate estimators (NSS vs
RUWE; $A_G$; GSP-Phot labels and distance vs $1000/\varpi$). See
[`STYLE.md`](../STYLE.md) and `writeups/handbook/frontmatter.tex`.

### Phase 1 — complete

Reuse [`gaia_common`](../common/python/gaia_common/) sampling and CMD helpers; new ADQL only when volume, cone, or RUWE filters require it. Each analysis below has an exporter under `scripts/01_*.py` and feeds the matching writeup chapter via gather.

| Order | Analysis id | Status | Goal |
| --- | --- | --- | --- |
| 1 | `02-02-cmd-selection-bias` | complete | Same sample family as the POC; compare strict vs loose cuts → Part I quality chapters |
| 2 | `03-volume-limited-cmd` | complete | $d < 100\,\mathrm{pc}$ ($\varpi > 10\,\mathrm{mas}$); contrast with POC → `ch23_volume_bias` |
| 3 | `05-ruwe-binary-cmd` | complete | High vs low RUWE on the CMD; unresolved binaries / blends → `ch22_binaries` |
| 4 | `06-extinction-sightlines` | complete | Galactic plane vs high latitude; dust as colour/magnitude shift → `ch31_dust` |
| 5 | `07-open-cluster-cmd` | complete | Pleiades CMD; didactic isochrone overlays (not $\chi^2$ fits) → `ch32_clusters` |

### Phase 2 — complete (`gaia_source` stretch)

Still `gaiadr4.gaia_source` only — no variability / AP / XP joins. Exporters feed Part~III (`ch33_white_dwarfs`, `ch34_young`) and Part~II sequences.

| Order | Analysis id | Status | Goal |
| --- | --- | --- | --- |
| 1 | `08-01-local-wd-sequence` | complete | Local white-dwarf locus from the volume-limited sample → `ch33_white_dwarfs` |
| 2 | `08-02-moving-groups-kinematics` | complete | Coherent $(\mu,\varpi)$ clumps in the local sample |
| 3 | `08-03-young-association-cmd` | complete | Upper Sco cone; PMS candidates above the ZAMS → `ch34_young` |
| 4 | `04-cmd-population-clusters` | complete | Astrophysical CMD sequences (ridges / HDBSCAN / residuals; $k$-means foil) → `ch21_sequences` |

### Phase 3 — complete (DR4 extensions → Parts IV–V)

Joins beyond bare `gaia_source`. Exporters feed Parts~IV–V.

| Order | Analysis id | Status | Goal |
| --- | --- | --- | --- |
| 1 | `09-01-pulsators-cmd` | complete | Cepheids + RR Lyrae CMD / P–L sketch → `ch52_pulsators` |
| 2 | `09-02-nss-orbits-cmd` | complete | NSS two-body orbits vs RUWE proxy → `ch53_nss_overlap` |
| 3 | `10-01-extinction-corrected-cmd` | complete | Observed vs $A_G$/$E(\mathrm{BP}-\mathrm{RP})$-corrected CMD → `ch41_extcorr` |
| 4 | `11-01-ap-xp-teaser` | complete | GSP-Phot $T_{\mathrm{eff}}$/$\log g$/[M/H] + $d_{\varpi}$ vs $d_{\mathrm{GSP}}$ diverge → `ch42_phot_vs_spec` |
| — | `09-03-high-mass-outliers` | retired | Weak mass language; dropped from handbook |

### Phase 5 — complete (GSP-Spec teaser)

| Order | Analysis id | Status | Goal |
| --- | --- | --- | --- |
| 1 | `12-01-ap-rvs-gspspec` | complete | GSP-Spec CMD/Kiel + Phot vs Spec $[\mathrm{M/H}]$/$T_{\mathrm{eff}}$ diverge → `ch42_phot_vs_spec` |

### Phase 6 — complete (`ap_chem` abundance teaser)

| Order | Analysis id | Status | Goal |
| --- | --- | --- | --- |
| 1 | `13-01-ap-chem-abundances` | complete | $[\mathrm{Mg/Fe}]$ CMD + Mg vs $[\alpha/\mathrm{Fe}]$ / Ca vs Mg diverge → `ch43_rvs_chemistry` |

### Phase 7 — complete (TGE map vs stellar $A_0$)

| Order | Analysis id | Status | Goal |
| --- | --- | --- | --- |
| 1 | `14-01-tge-vs-stellar-extinction` | complete | TGE $A_0$ vs $A_{0,\star}$ diverge; residual vs $b$ → `ch31_dust` |

### Phase 8 — complete (multi-class variability census)

| Order | Analysis id | Status | Goal |
| --- | --- | --- | --- |
| 1 | `15-01-variability-census` | complete | Cepheid/RR/EB/YSO/flaring class loci + P–L sketch → `ch51_variability` |

### Phase 9 — complete (NSS solution-type census)

| Order | Analysis id | Status | Goal |
| --- | --- | --- | --- |
| 1 | `16-01-nss-solution-census` | complete | Per-`solution_type` CMD/period/RUWE diverge → `ch53_nss_overlap` |

### Phase 10 — complete (multi-element chemistry)

| Order | Analysis id | Status | Goal |
| --- | --- | --- | --- |
| 1 | `17-01-ap-chem-multi-element` | complete | α (Mg, Si) vs iron-peak (Ni) chemical planes / CMD → `ch43_rvs_chemistry` |

### Exploration — companion notebooks

Closed-form cut versus a second estimator, plus MESA histories already on disk.
Most figures stay under `analyses/`. Five **supported** diverge panels were
re-exported by handbook companions (`03`, `05`, `08-03`, `14`, `16`) into the
spine; cut verdicts stay out of the PDF. Index: [companion-explorations.md](companion-explorations.md).
Skill: [gaia-ml-exploration](../.cursor/skills/gaia-ml-exploration/SKILL.md).
Helpers: `gaia_common.ml_device`, `ml_splits`, `ml_metrics`.

#### Phase 0 — warm-up (complete)

| Analysis id | Status | Goal |
| --- | --- | --- |
| `18-01-kinematic-density` | complete | Hyades-like window vs HDBSCAN on the volume-limited sample |
| `18-02-abundance-mixture` | complete | $[\mathrm{Mg/Fe}]=0.15$ vs a two-component mixture; Ni control |
| `18-03-variability-separator` | complete | Logistic vs a small network on the capped `vari_*` sample |
| `18-04-mesa-envelopes` | complete | Hayashi / Henyey / cool edge on astro-psets MESA tracks vs Upper Sco ages |

#### Open-avenue tracker (`19-*`; exploration only)

Baseline-first and calibration-over-accuracy norms apply to every module.

| Phase | Analysis id | Avenue | Status |
| --- | --- | --- | --- |
| A | `19-01-healpix-block-cv` | 1.1 HEALPix block CV | complete (support: block AUC std ↑) |
| A | `19-02-parent-design-variance` | Selection: parent draw | complete (support: across-seed plane-fraction design effect) |
| A | `19-03-volume-vs-mag-lf` | Selection: volume vs mag LF | complete (support: TV diverge) |
| B | `19-04-binary-xd-gmm` | 2.2 heteroscedastic GMM / XD | complete (support: 17% disagree) |
| B | `19-05-blended-anomaly` | 2.3 anomaly post-`blended` | complete (support: 78% unflagged anomalies) |
| B | `19-06-cluster-5d-membership` | 3.2–3.4 5D HDBSCAN / mixtures | complete (support: Upper Sco $N$ spread 2232) |
| C | `19-07-deredden-leakage` | 4.1 circularity / leakage | complete (cut: leaky AUC +0.017 only) |
| C | `19-08-spec-propensity-ipw` | 4.2 propensity + IPW | complete (support: IPW shifts mean residual) |
| C | `19-09-delta-a0-physics` | 4.4 physics-informed $\Delta A_0$ | complete (support: +Δ frac 0.58→0.13) |
| C | `19-10-apchem-more-elements` | Fuller `ap_chem` | complete (support: Ti weakly tracks Mg) |
| D | `19-11-variability-latitude-shortcut` | 5.1 $(l,b)$ shortcuts | complete (cut: CMD+period dominate) |
| D | `19-12-nss-mnar-tabular` | 5.3 MNAR tabular | complete (support: Orbital RUWE 0.94→0.005) |
| D | `19-13-nss-uncapped-mix` | NSS without fixed-$N$ caps | complete (support: Orbital ~79% of mix) |
| E | `19-14-cmd-population-sbi` | 2–3 SBI / forward modeling | complete (support: $f_b$ MAE 0.31→0.06) |
| F | `19-15-datalink-xp-rvs-epoch` | XP/RVS / epoch DataLink | complete (DataLink 503; TAP `xp_summary` fallback) |
| F | `19-16-external-3d-dust` | External dust (SFD) | complete (support: SFD–TGE corr 0.90, vs star 0.58) |

#### Course-bridge tracker (`20-*`; exploration only)

Late-term astro-study Weeks 12–16 → handbook Parts 2–5. Theme map:
[late-course-theme-map.md](late-course-theme-map.md). Same support/cut norms as
`19-*`; no gather into `writeups/handbook/` until a later promotion decision.

| Analysis id | Week | Handbook theme | Status |
| --- | --- | --- | --- |
| `20-01-field-evolutionary-ridges` | 13 | 2.1 sequences / ridges | complete → **promoted** (ch21) |
| `20-02-pms-hayashi-henyey` | 12 | 3.4 young / PMS | complete (support; exploration only) |
| `20-03-wd-cooling-structure` | 16 | 3.3 white dwarfs | complete → **promoted** (ch33) |
| `20-04-luminous-envelope` | 15 | 5.1 / retired high-mass | complete (support; not promoted) |
| `20-05-unseen-compact-companions` | 16 | 2.2 / 5.3 NSS companions | complete → **promoted** (ch53) |

#### Spine-gap tracker (`21-*`; exploration only)

Post-`20-*` handbook gaps (Pop I/II, ABL, 5D bridge, moving groups, design
weights, remnant xmatch, Bayestar 3D). Theme map:
[spine-gap-theme-map.md](spine-gap-theme-map.md). No gather into `writeups/handbook/`
until a later promotion decision.

| Analysis id | Gap | Status |
| --- | --- | --- |
| `21-01-pop-i-ii-chemo-kinematics` | Pop I/II Spec+kinematics | complete (cut; not promoted) |
| `21-02-abl-pulsator-pl` | ABL pulsator P–L | complete → **promoted** (ch52) |
| `21-03-5d-membership-bridge` | 5D membership handbook bridge | complete → **promoted** (ch32/ch34) |
| `21-04-moving-groups-readiness` | Moving-groups Part III readiness | complete → **promoted** (ch35) |
| `21-05-design-weighted-densities` | Design-weighted densities ($p=0.01$) | complete → **promoted** (ch23) |
| `21-06-remnant-catalogue-xmatch` | External remnant `source_id` join | complete (support clean null; exploration only) |
| `21-07-bayestar3d-dust` | Bayestar 3D dust | complete (cut; blocked) |

#### Sibling-course tracker (`22-*`; exploration only)

Textbook exemplars and Week 3 binary-taxonomy cells from freshly pulled
astro-psets / astro-study. Theme map:
[sibling-course-theme-map.md](sibling-course-theme-map.md). No gather into
`writeups/handbook/` until a later promotion decision.

| Analysis id | Sibling pointer | Status |
| --- | --- | --- |
| `22-01-named-star-space-motion` | PS02 midterm Tau Ceti | complete (**support**) |
| `22-02-40eri-wd-mass-radius` | PS05 40 Eri B | complete (**support**) |
| `22-03-wide-resolved-binaries` | Week 3 visual / CPM | complete (**support**) |
| `22-04-thick-disk-host-locus` | PS04 TOI-561 | complete (**support**) |
| `22-05-eb-nss-ruwe-matrix` | Week 3 EB/NSS/RUWE matrix | complete (**support**) |

### Later / still deferred

Full XP / RVS **coefficient** spectra and epoch light curves via DataLink (endpoint still 503; `19-15` uses TAP `xp_summary` until DataLink recovers), full twenty-element `ap_chem` census, full multi-million-row NSS download, Bayestar-style **3D** dust cubes (`19-16` delivered 2D SFD; `21-07` probes Bayestar).

## Out of scope

- Atmospheres, line radiative transfer, and running new MESA grids (astro-study Weeks 4–7 style; exploration `18-04` only reuses existing tracks).
- Wholesale catalogue downloads (~400 TB release scale).
- Claiming a true mass–luminosity relation from Gaia photometry alone.
- Modifying the astro-study or astro-psets repositories from tasks here.

Check [DR4 known issues](https://www.cosmos.esa.int/web/gaia/dr4-known-issues) before relying on new columns.

## Notes

- Quality cuts bias every CMD toward brighter, nearby, better-measured stars; say so in every notebook.
- Course week numbers are vocabulary pointers only — do not schedule analyses to match the syllabus calendar.
- Prefer density CMDs for $N \gtrsim 10^5$; hot/blue left; bright $M_G$ up (`invert_yaxis`).
- Parallax in code is `parallax` (never `pi`); absolute magnitude is `absolute_g_mag`; colour is `bp_rp`.
