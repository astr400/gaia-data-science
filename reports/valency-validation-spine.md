# Valency result validation — full spine

Date: 2026-12-08 (Ns refreshed for $1\%$ sky handbook migration). Access: CLI bridge (`scripts/valency_mcp_bridge.py`). Protocol: [valency-handbook-research](../.cursor/skills/valency-handbook-research/SKILL.md) (result-validation tags). Cite audits remain in [valency-handbook-research.md](valency-handbook-research.md). Footprint audit: [sample-footprint-comparison.md](sample-footprint-comparison.md).

**Locked Ns (export metas / TeX, post-$1\%$):** field parent $N=1{,}220{,}183$ ($K=7864$); volume complete $N=273{,}042$; WD box $N=10{,}877$; Phot−Spec clean $N=8{,}096$ ($+0.006$ dex); Mg teaser mild $N=685$; Mg+Si+Ni mild $N=272$; NSS unique $N=38{,}973$; RUWE-by-type ≈86% / 4% / 22%; phot∩RUWE overlap $13{,}619$.

**Pre-$1\%$ published (0.178% / legacy joins):** parent $N=219{,}086$; volume HEALPix $N=21{,}964$; WD $N=801$; Phot−Spec $14{,}209\to421$ ($+0.05$ dex); Mg+Si+Ni $N=316$; phot∩RUWE $1{,}528$. Tags below still apply to the *claim shape*; Ns in claim cells track the current handbook.

Hedging rule: `candidate_novelty` means *no quantified twin found for this handbook design in the searched arXiv hits* — not a discovery claim.

## Tag legend

| Tag | Meaning |
| --- | --- |
| `historic_confirm` | Matches a known classic / Gaia result |
| `consistent_nuance` | Same direction; different sample, cuts, or scale |
| `candidate_novelty` | Design-specific quantified comparison sparsely covered |
| `selection_artifact` | Expected once Sample Card cuts are stated |
| `literature_gap` | Little comparable work; not upgraded to novelty |

---

## Parts I–II

### 1.1 Parent sample

| Claim | Anchors | Tag | Rationale |
| --- | --- | --- | --- |
| HEALPix cluster + cuts → usable parent $N=1{,}220{,}183$ | Everall2022 (`2111.04127`); SF toolbox (`2111.04126`) | `selection_artifact` | Parent $N$ is a design choice; literature validates *stating* selection, not this $K=7864$ ($1\%$ sky) draw. |
| Jackknife SE: $\|b\|<10^\circ$ $0.454\pm0.009$ vs RUWE$>1.4$ $0.0265\pm0.0002$ | RascalC jackknife (`1904.11070`); Gaia SF forward models | `candidate_novelty` | Jackknife covariance is standard in large-scale structure; **no twin** found for HEALPix-*cluster* parent contrasting localised vs near-isotropic flags. |
| Malmquist / volume bias remain | Classic selection; Gaia SF papers | `historic_confirm` | Long-established magnitude / S/N preference for nearby bright stars. |

### 1.2 Astrometric quality

| Claim | Anchors | Tag | Rationale |
| --- | --- | --- | --- |
| $M_G$ from parallax definition | BailerJones2015; Babusiaux2018 | `historic_confirm` | Standard geometric absolute magnitude. |
| $\varpi/\sigma_\varpi\ge 10$ shapes the CMD | Everall2022; Castro-Ginard SF (`2303.17738`) | `historic_confirm` | Quality floors as selection functions are well documented. |
| $\varpi/\sigma_\varpi\sim 5$ admits Lutz–Kelker / ZP | LutzKelker1973; Lindegren2021 | `historic_confirm` | Classic bias + Gaia zero-point literature. |

### 1.3 Photometric quality

| Claim | Anchors | Tag | Rationale |
| --- | --- | --- | --- |
| Graded stacks thin faint red / distant giants first | Everall2022; subsample SF (`2303.17738`) | `historic_confirm` | Selection-function thinning of CMD ends is expected and published. |
| Strict $N$: $226{,}453\to 109{,}535$ | — | `selection_artifact` | Hard number is sample-specific; direction matches SF literature. |
| DR4 `blended` as hygiene (applied in §2.3) | WD–MS XP binary catalogues (`2501.14494`, `2505.15895`) | `consistent_nuance` | Crowding / BP–RP excess contaminants known; **DR4 `blended` flag demo** is release-specific. |

### 1.4 / 2.1 Clean CMD & sequences

| Claim | Anchors | Tag | Rationale |
| --- | --- | --- | --- |
| Field density CMD shows MS, giants, RC, sparse WD | Babusiaux2018 (`1804.09378`) | `historic_confirm` | Archetypal Gaia observational HR diagram. |
| Residual density → $35{,}683$ above single-star ridge | Binary-sequence CMD modelling (`2008.04684`); Belokurov RUWE | `consistent_nuance` | Binary / blend excess above MS is historic; residual-count metric is sample-specific. |
| Morphological boxes ≠ spectral types | Babusiaux2018 | `historic_confirm` | Explicit in Gaia HRD practice. |

### 2.2 Binaries / RUWE

| Claim | Anchors | Tag | Rationale |
| --- | --- | --- | --- |
| High-RUWE stars sit above single-star MS | Belokurov2020 (`2003.05467`); Penoyre2022 (`2202.06963`) | `historic_confirm` | Core RUWE-as-companion result. |
| $32{,}319/1{,}137{,}021$ ($2.8\%$) above RUWE$=1.4$ | Lindegren2018 threshold; Belokurov2020 | `consistent_nuance` | Threshold conventional; fraction is parent-specific. |
| Phot ridge-excess ∩ RUWE share only $13{,}619$; $q$-space anti-correlation | Belokurov2020; CastroGinard2024 (`2404.14127`); hierarchical / period papers | `candidate_novelty` | Literature treats RUWE *or* photometric binaries; **quantified crosstab + $q$-space framing on this HEALPix parent** not found as a twin metric. |

### 2.3 Volume bias

| Claim | Anchors | Tag | Rationale |
| --- | --- | --- | --- |
| Dedicated $d<100\,\mathrm{pc}$ vs field parent answer different questions | Truncated LFs (`1712.07937`); WD space-density SF (`2106.07653`); Everall2022 | `historic_confirm` | Volume vs magnitude-limited diverge is classic. |
| `blended=false` removes faint red WD–MS bridge ($N=7{,}888$ blended) | WD–MS binary / XP catalogues | `candidate_novelty` | Contaminant bridge conceptually known; **DR4 `blended` on the complete $100\,\mathrm{pc}$ sphere** is design-specific pedagogy. |
| $M_G$ fraction histograms disagree at $\mathrm{TV}=0.85$ | Selection-function / truncated-LF papers | `candidate_novelty` | Direction historic; **total-variation statistic on these two draws** not found as a published twin. |

---

## Part III

### 3.1 Dust

| Claim | Anchors | Tag | Rationale |
| --- | --- | --- | --- |
| Plane redder / more scattered than poles | Chen2019 (`1807.02241`); high-latitude extinction (`2311.03199`) | `historic_confirm` | Plane dust and relative pole transparency are long-standing. |
| $N=553{,}582$ vs $72{,}032$ colour histograms | — | `selection_artifact` | Counts follow parent geometry + $|b|$ cuts. |

### 3.2 Open clusters

| Claim | Anchors | Tag | Rationale |
| --- | --- | --- | --- |
| Pleiades ~1,097 aligns with 50–150 Myr overlays; field fails single isochrone | Alfonso2023; Heyl2021; MiMO CMD mixtures (`2112.08028`) | `historic_confirm` | Coeval cluster vs mixed field is textbook; Gaia membership papers confirm. |

### 3.3 White dwarfs

| Claim | Anchors | Tag | Rationale |
| --- | --- | --- | --- |
| Local WD box $N=10{,}877$ isolates cooling sequence | Babusiaux2018; 40-pc WD samples (`2006.00874`, `2312.02735`) | `historic_confirm` | Local WD locus is a Gaia showcase. |
| Q-branch / DA–DB need larger typed samples | Tremblay2019 (`1908.00370`) | `historic_confirm` | Crystallisation pile-up established; handbook correctly refuses overclaim at $N\sim 10^3$. |

### 3.4 Young stars

| Claim | Anchors | Tag | Rationale |
| --- | --- | --- | --- |
| Upper Sco members above field MS | Luhman2020 (`2005.10128`); Sco-Cen PMS (`1810.01517`) | `historic_confirm` | PMS locus above ZAMS in Sco-Cen is well known. |
| Of $1{,}304$ above ridge: $1{,}231$ cool/faint, $5$ hot/bright | Luhman2020; Upper Sco SFH (`2205.01735`) | `consistent_nuance` | Cool PMS dominance expected; **exact colour-bin split** is this cone + ridge definition. |
| MESA bend ages order-of-magnitude only | Hayashi1961; Henyey1955; Paxton2011 | `historic_confirm` | Theory-lane caveat is correct pedagogy. |

---

## Part IV

### 4.1 Extinction-corrected CMDs

| Claim | Anchors | Tag | Rationale |
| --- | --- | --- | --- |
| $A_G$ / $E(BP-RP)$ tighten sequences | Danielski2018 (`1802.01670`) | `historic_confirm` | Catalogue extinction corrections are standard practice. |
| Multimodality ↔ model-coupled priors, not dust alone | Andrae GSP-Phot; Gaia+APOGEE extinction (`2601.10595`) | `consistent_nuance` | Pipeline–prior coupling discussed; **multimodal $A_G$ reading on this parent** is interpretive pedagogy. |
| Requiring published $A_G$ is a selection ($N=218{,}503$) | Everall2022 | `selection_artifact` | Label-availability MNAR is SF literature. |

### 4.2 Phot vs Spec

| Claim | Anchors | Tag | Rationale |
| --- | --- | --- | --- |
| Phot/Spec organise CMD/Kiel but tilt off 1:1 | Andrae2023; RecioBlanco2023; Gaia-ESO vs Spec (`2407.04204`) | `historic_confirm` | Pipeline disagreement is published. |
| Median $\Delta[\mathrm{M/H}]=+0.006$ dex on clean $N=8{,}096$ | Comparative Spec papers | `consistent_nuance` | Offsets expected; **+0.006 on this $1\%$ HEALPix join** is sample-specific (was $+0.05$ on the legacy target\_n join). |
| $280{,}175\to 8{,}096$ flag cut = MNAR survival | RecioBlanco2023 flags; metal-poor Spec caveats (`2212.11639`) | `selection_artifact` | Flag attrition as population filter is the honest data-science result. |

### 4.3 RVS chemistry

| Claim | Anchors | Tag | Rationale |
| --- | --- | --- | --- |
| Mg tracks $\alpha$; Si follows Mg; Ni near solar | RecioBlanco2023; chemical cartography (`2206.05534`) | `historic_confirm` | $\alpha$ vs iron-peak separation is standard Galactic archaeology. |
| Clean flags remove spurious high [Mg/Fe] | RecioBlanco2023 | `selection_artifact` | Flag-conditioned chemistry, not the Galaxy. |

### 4.4 Map vs stellar $A_0$

| Claim | Anchors | Tag | Rationale |
| --- | --- | --- | --- |
| TGE vs stellar $A_{0,\star}$ disagree; $\Delta A_0$ toward plane | Delchambre2023; Andrae GSP-Phot; verifying extinction (`1801.07392`) | `consistent_nuance` | Map vs star extinction tension is known in spirit. |
| $A_{0,\star}\lesssim A_{0,\mathrm{TGE}}$ modulo clumpiness; excesses flag $T_{\mathrm{eff}}$–$A_0$ degeneracy | GSP-Phot papers | `consistent_nuance` | Degeneracy discussed in XP extinction work. |
| Plane-concentrated positive $\Delta A_0$ map ($N=65{,}000$) | — | `candidate_novelty` | **Spatial residual map on this HEALPix join** not found as a quantified twin in the search set. |

---

## Part V

### 5.1 Variability classes

| Claim | Anchors | Tag | Rationale |
| --- | --- | --- | --- |
| Classes occupy distinct CMD / P–L loci | Eyer2018 (`1804.09382`); Rimoldini2023; Eyer2023 | `historic_confirm` | Gaia variability HRD is a headline DR2/DR3 result. |
| Cepheid $\|b\|\sim 2^\circ$; YSO $\sim 7^\circ$; RR $\sim 11^\circ$ | YSO validation (`2206.05796`); RR/Cep processing papers | `consistent_nuance` | Disk vs thick-disk/halo latitude trends historic; medians are draw-specific. |
| EB $P$ vs $P/2$ aliases | Mowlavi2023; EB detectability (`1703.09362`) | `historic_confirm` | Period aliasing is a known EB catalogue diverge. |

### 5.2 Pulsators

| Claim | Anchors | Tag | Rationale |
| --- | --- | --- | --- |
| Cepheids / RR separate; $\varpi/\sigma_\varpi\ge 5$ admits LK/ZP | LutzKelker; Ripepi2019 | `historic_confirm` | Expected under relaxed S/N. |
| Absolute Wesenheit ($R=1.90$) reduces Cepheid vertical spread | Madore1982; Gaia PWZ (`2201.01126`, `2210.02086`) | `historic_confirm` | Wesenheit extinction mitigation is classic and Gaia-calibrated. |

### 5.3 NSS overlap

| Claim | Anchors | Tag | Rationale |
| --- | --- | --- | --- |
| `solution_type` families diverge in CMD / period | Arenou2023; Mowlavi2023 | `historic_confirm` | Multiplicity teaser / EB catalogue establish family differences. |
| RUWE$>1.4$: ≈86% Orbital vs ≈4% EB vs ≈22% SB1 | Arenou2023; Belokurov2020; Penoyre thresholds | `consistent_nuance` | Direction matches (astrometric orbits ↔ high RUWE; short-P EBs ↔ weak wobble); **shared-$1\%$ sky percentages** are design-specific. |
| AstroSpectroSB1 missing single-star RUWE | Arenou2023 pipeline design | `selection_artifact` | Structural MNAR, not a binary-fraction measurement. |
| Capped mix vs `n_total` abundance $\mathrm{TV}=0.61$ | — | `candidate_novelty` | Pedagogy metric for equal-target panels; not a published science result — correctly framed as diverge from abundances. |

---

## Summary: historic confirmation (pedagogy wins)

These handbook results **validate historic observations** (or standard Gaia DR2/DR3 showcase science):

1. Observational HR diagram morphology (MS, giants, RC, WD) — Babusiaux lineage.
2. Parallax S/N / Lutz–Kelker / zero-point caveats — Bailer-Jones, Lutz–Kelker, Lindegren.
3. Selection functions reshape who appears on the CMD — Gaia-verse / subsample SF papers.
4. RUWE as unresolved-companion / blend proxy above the MS — Belokurov / Penoyre.
5. Plane vs pole reddening — Chen and extinction-map literature.
6. Coeval cluster vs mixed field isochrones — open-cluster Gaia papers.
7. Local WD cooling sequence; Q-branch needs large typed samples — Tremblay et al.
8. Upper Sco / Sco-Cen PMS above the field MS — Luhman and Sco-Cen Gaia censuses.
9. Phot vs Spec pipeline disagreement — Andrae / Recio-Blanco.
10. $\alpha$ (Mg, Si) vs iron-peak (Ni) chemistry — GSP-Spec chemical cartography.
11. Variability classes on the CADM; Wesenheit P–L — Eyer / Rimoldini / Madore / Ripepi.
12. NSS family differences; EB weak RUWE vs Orbital high RUWE — Arenou / Mowlavi.

## Summary: candidate novelty / under-documented (watch list)

Hedged: *not found as a quantified twin for this HEALPix / DR4 HQ design in the Valency arXiv searches.* Suitable for Open avenues or methods notes — **not** discovery language in the handbook.

| Item | Section | Why watch |
| --- | --- | --- |
| Jackknife SE contrast (plane fraction vs RUWE fraction) | 1.1 | Design-variance pedagogy unique to cluster parent |
| Phot∩RUWE crosstab $1{,}528$ + $q$-space anti-correlation framing | 2.2 | Crosstab of independent phot vs astrometric proxies under-documented as a single metric |
| Volume vs field $M_G$ histogram $\mathrm{TV}=0.85$ | 2.3 | Scalar diverge between two stated draws |
| DR4 `blended=false` clearing local WD–MS red bridge | 2.3 | Flag-specific hygiene on volume CMD |
| TGE−stellar $\Delta A_0$ plane-concentrated residual map | 4.4 | Spatial estimator-disagreement figure on this join |
| NSS RUWE-by-type % under HEALPix-targeted draws | 5.3 | Not all-sky rates; teaching-draw percentages |
| Capped vs `n_total` abundance $\mathrm{TV}=0.61$ | 5.3 | Explicit anti-abundance teaching metric |

Phot−Spec $+0.05$ dex and flag MNAR are **`consistent_nuance` + `selection_artifact`**: they validate known pipeline behaviour on a new join, not new Galactic chemistry.

## Explicit non-claims

This validation pass does **not** support handbook prose that would:

- Claim first detection of RUWE binaries, PMS above MS, WD Q-branch, or Wesenheit P–L.
- Treat HEALPix-targeted NSS or variability fractions as Galaxy-wide rates.
- Treat Phot−Spec $+0.05$ dex as a new metallicity scale without external calibration.
- Upgrade `literature_gap` / design pedagogy metrics to “discoveries.”

## Sources

Valency `list_sources` (arXiv primary for this pass); citation graph ≈484M edges.
