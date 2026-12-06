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

**Study guide / course reader (single PDF):** `uv run build-writeup` → [`writeup/main.pdf`](../writeup/main.pdf). Markdown pointer: [`hr-cmd-study-guide.md`](hr-cmd-study-guide.md). Review synthesis: [`writeup-review-guide.md`](writeup-review-guide.md). Analyses own notebooks only — not per-concept PDFs.

The reader is **five parts** with Arabic `N.M` sections, framed by a short preface and coda ([STYLE.md](../STYLE.md)). Absolute magnitude (parallax $\varpi$ in mas):

$$
M_G = G + 5\log_{10}(\varpi_{\mathrm{mas}}) - 10
$$

Skills: [gaia-dr4-access](../.cursor/skills/gaia-dr4-access/SKILL.md), [gaia-representative-sample](../.cursor/skills/gaia-representative-sample/SKILL.md), [gaia-hr-cmd](../.cursor/skills/gaia-hr-cmd/SKILL.md).

## Reader map (five parts)

| Part | Chapter | Writeup | Driving analyses |
| --- | --- | --- | --- |
| **I** Foundations & sample hygiene | Parent sample | `ch11_parent_sample` | `01-poc-hr-diagram` |
| | Astrometric quality | `ch12_astrometric_quality` | `01-poc-hr-diagram`, `02-02-cmd-selection-bias` |
| | Photometric quality | `ch13_photometric_quality` | `01-poc-hr-diagram`, `02-02-cmd-selection-bias` |
| | Clean local CMD | `ch14_clean_cmd` | `01-poc-hr-diagram`, `03-volume-limited-cmd` |
| **II** Populations & binaries | Sequences / ridges | `ch21_sequences` | `04-cmd-population-clusters` |
| | Binaries / RUWE | `ch22_binaries` | `05-ruwe-binary-cmd` |
| | Volume vs magnitude bias | `ch23_volume_bias` | `03-volume-limited-cmd`, `02-02-cmd-selection-bias` |
| **III** Galactic context & benchmarks | Dust / extinction | `ch31_dust` | `06-extinction-sightlines`, `14-01-tge-vs-stellar-extinction` |
| | Open clusters / isochrones | `ch32_clusters` | `07-open-cluster-cmd` |
| | White dwarfs | `ch33_white_dwarfs` | `08-01-local-wd-sequence` |
| | Young stars / cool boundary | `ch34_young` | `08-03-young-association-cmd` (bend ages: `18-04` exploration) |
| **IV** Stellar parameters & chemistry | Extinction-corrected CMDs | `ch41_extcorr` | `10-01-extinction-corrected-cmd` |
| | Phot vs Spec | `ch42_phot_vs_spec` | `11-01-ap-xp-teaser`, `12-01-ap-rvs-gspspec` |
| | RVS chemistry | `ch43_rvs_chemistry` | `13-01-ap-chem-abundances`, `17-01-ap-chem-multi-element` |
| **V** Time-domain & variability | Variability classes | `ch51_variability` | `15-01-variability-census` |
| | Pulsators / P–L | `ch52_pulsators` | `09-01-pulsators-cmd` |
| | NSS overlap | `ch53_nss_overlap` | `09-02-nss-orbits-cmd`, `16-01-nss-solution-census` |

## Concept map

Each theme lists driving questions, Gaia levers, course vocabulary pointers, a proposed `analyses/<id>/` target, and prerequisites. Scaffold with `plan.md` → `notebooks/` → `img/` figures; the course reader is the single [`writeup/`](../writeup/) PDF.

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
| Kinematics / moving groups | Week 3 common origin | Coherent $(\mu,\varpi)$ clumps | complete: `08-02-moving-groups-kinematics` (exploration-adjacent; not a dedicated section) |
| Young / PMS locus | Weeks 11–12 Hayashi / Henyey | Association members above the ZAMS | complete: `08-03-young-association-cmd` → `ch34_young` |
| Pulsators | Week 10 $\kappa$-strip, P–L | Variability products + parallax | complete: `09-01-pulsators-cmd` → `ch52_pulsators` |
| High-mass outliers | Weeks 15–16 | Luminous / rare CMD outliers | complete: `09-03-high-mass-outliers` (retired from reader) |
| NSS orbits | Week 3 binaries (solutions) | `nss_two_body_orbit` ⋈ `gaia_source` | complete: `09-02-nss-orbits-cmd` → `ch53_nss_overlap` |

## Prioritized sequence (after the POC)

Pedagogy through-line (writeup + analyses): **observe → diverge → correct /
error**. Phases build that arc — Phase~1 observes the CMD and names selection
divergence; Phase~2 isolates populations where the field diverges; Phase~3–4
apply specialised DR4 products as corrections or alternate estimators (NSS vs
RUWE; $A_G$; GSP-Phot labels and distance vs $1000/\varpi$). See
[`STYLE.md`](../STYLE.md) and `writeup/frontmatter.tex`.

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
| — | `09-03-high-mass-outliers` | retired | Weak mass language; dropped from reader |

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

### Exploration — not in the handbook

Closed-form cut versus a second estimator, plus MESA histories already on disk. Figures stay under `analyses/`. They are not gathered into `writeup/`.

| Analysis id | Status | Goal |
| --- | --- | --- |
| `18-01-kinematic-density` | exploration | Hyades-like window vs HDBSCAN on the volume-limited sample |
| `18-02-abundance-mixture` | exploration | $[\mathrm{Mg/Fe}]=0.15$ vs a two-component mixture; Ni control |
| `18-03-variability-separator` | exploration | Logistic vs a small network on the capped `vari_*` sample |
| `18-04-mesa-envelopes` | exploration | Hayashi / Henyey / cool edge on astro-psets MESA tracks vs Upper Sco ages |

### Later / still deferred

Full XP / RVS coefficient spectra and epoch light curves via DataLink (archive endpoint still unreachable), full twenty-element `ap_chem` census, full multi-million-row NSS download (beyond per-type TOP), external 3D dust cubes (Bayestar / SFD).

### ML / data-science curriculum (Open avenues; not handbook figures yet)

Baseline-first and calibration-over-accuracy norms apply to every module.

| Handbook bottleneck | Method | Pitfall |
| --- | --- | --- |
| L8 jackknife / sky structure | HEALPix block CV | Random splits leak dust / scanning law |
| Photometric binaries | Heteroscedastic GMM / XD | Hard cuts conflate $q$, noise, [Fe/H] |
| Volume + `blended` | Anomaly detection post-flag | Artifacts dominate unless audited |
| Pleiades / Upper Sco | 5D HDBSCAN / mixtures | Hyperparams move $N$ like binary cuts |
| GSP-Phot dereddening | Circularity / leakage audit | Isochrone priors inflate scores |
| Spec 14k→421 | Propensity + IPW | Clean sample is MNAR |
| TGE vs $A_{0,\star}$ | Physics-informed $\Delta A_0$ residuals | Inequality constraint without labels |
| Variability classes | Shortcut $(l,b)$ benchmarks | Latitude priors destroy rare-class recall |
| NSS tables | MNAR tabular models | Imputing null RUWE fabricates astrometry |
| Populations | SBI / forward modeling | Separates $f_b$, age, reddening |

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
