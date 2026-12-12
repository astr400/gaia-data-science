# Gaia Data Analysis Handbook

**Review synthesis / claim checklist** for refining the handbook.
Canonical PDF: [`writeups/handbook/main.pdf`](../writeups/handbook/main.pdf) (`uv run build-handbook`).
Thin pointer: [`hr-cmd-study-guide.md`](hr-cmd-study-guide.md). Analysis↔chapter wiring: [`course-concept-roadmap.md`](course-concept-roadmap.md).

**Core Analytical Framework**

- **Concept**: Establish a physical principle and a simple baseline model.
- **Sample**: Define the exact Gaia stellar subset, quality cuts, and underlying rationale.
- **Demonstrate**: Identify regimes where observational data match the baseline model.
- **Diverge**: Identify regimes where astrophysics or selection effects break the ideal model, explicitly stating residual uncertainties without silent corrections.

Chapter subsections in the PDF use **Concept → Terms → Mathematics → Gaia analysis**; the Sample / Demonstrate / Diverge beats live inside Gaia analysis.

## Handbook map

Matches the live five-part spine in [`writeups/handbook/main.tex`](../writeups/handbook/main.tex) / [`STYLE.md`](../STYLE.md).

| Part | Chapter | Writeup | Driving analyses |
| --- | --- | --- | --- |
| I Foundations & sample hygiene | Parent sample | `ch11_parent_sample` | `01-poc-hr-diagram` |
| | Astrometric quality | `ch12_astrometric_quality` | `01-poc-hr-diagram`, `02-02-cmd-selection-bias` |
| | Photometric quality | `ch13_photometric_quality` | `01-poc-hr-diagram`, `02-02-cmd-selection-bias` |
| | Clean local CMD | `ch14_clean_cmd` | `01-poc-hr-diagram`, `03-volume-limited-cmd` |
| II Populations & binaries | Sequences / ridges | `ch21_sequences` | `04-cmd-population-clusters` |
| | Binaries / RUWE | `ch22_binaries` | `05-ruwe-binary-cmd` |
| | Volume vs magnitude bias | `ch23_volume_bias` | `03-volume-limited-cmd`, `02-02-cmd-selection-bias` |
| III Galactic context & benchmarks | Dust / extinction | `ch31_dust` | `06-extinction-sightlines`, `14-01-tge-vs-stellar-extinction` |
| | Open clusters / isochrones | `ch32_clusters` | `07-open-cluster-cmd` |
| | White dwarfs | `ch33_white_dwarfs` | `08-01-local-wd-sequence` |
| | Young stars / cool boundary | `ch34_young` | `08-03-young-association-cmd` |
| IV Stellar parameters & chemistry | Extinction-corrected CMDs | `ch41_extcorr` | `10-01-extinction-corrected-cmd` |
| | Phot vs Spec | `ch42_phot_vs_spec` | `11-01-ap-xp-teaser`, `12-01-ap-rvs-gspspec` |
| | RVS chemistry | `ch43_rvs_chemistry` | `13-01-ap-chem-abundances`, `17-01-ap-chem-multi-element` |
| V Time-domain & variability | Variability classes | `ch51_variability` | `15-01-variability-census` |
| | Pulsators / P–L | `ch52_pulsators` | `09-01-pulsators-cmd` |
| | NSS overlap | `ch53_nss_overlap` | `09-02-nss-orbits-cmd`, `16-01-nss-solution-census` |

## Part I: Building the Observational HR Diagram

### 1. Gaia Observables and Absolute Magnitude

**Physical Principles**

- Luminosity represents distance-independent intrinsic brightness.
- Combining apparent Gaia $G$-band photometry with geometric parallax yields absolute magnitude $M_G$.
- Plotting $M_G$ (bright upward) against colour $BP - RP$ (hot/blue leftward) constructs the observational Hertzsprung-Russell (HR) or colour-magnitude diagram (CMD).
- Noisy or non-positive parallaxes render $M_G$ unreliable, representing the primary divergence prior to population analysis.

**Distance Modulus and Absolute Magnitude**

$$M_G = G - \mu$$

Where $M_G$ is absolute $G$ magnitude at 10 pc, $G$ is observed apparent Gaia $G$ magnitude, and $\mu$ is the distance modulus.

$$\mu = 5 \log_{10}(d_{\mathrm{pc}}) - 5$$

Where $\mu$ is the distance modulus, and $d_{\mathrm{pc}}$ is geometric distance in pc.

$$d_{\mathrm{pc}} = \frac{1000}{\varpi_{\mathrm{mas}}}$$

Where $d_{\mathrm{pc}}$ is geometric distance in pc, and $\varpi_{\mathrm{mas}}$ is parallax in mas (valid for $\varpi > 0$).

$$M_G = G + 5 \log_{10}(\varpi_{\mathrm{mas}}) - 10$$

Where $M_G$ is absolute $G$ magnitude, $G$ is apparent $G$ magnitude, and $\varpi_{\mathrm{mas}}$ is parallax in mas.

- Parallax signal-to-noise ratio ($\varpi / \sigma_{\varpi}$) quantifies the usability of the inverse-parallax distance conversion.

### 2. Sample Honesty on the Field CMD

**Sampling Bias and Representation**

- Magnitude limits and parallax signal-to-noise thresholds preferentially select bright, nearby stars (Malmquist and volume bias).
- The working field parent is a HEALPix level-8 cluster draw ($7{,}864$ of $786{,}432$ pixels, $1\%$ sky, seed `20261205`): inclusion probability $p\approx 1.00\%$ is uniform per star, with higher design variance for localised populations. Catalogue `random_index` is a natural permutation key, but contiguous windows are too slow on public TAP at these sizes. See [sample-footprint-comparison.md](sample-footprint-comparison.md).
- Residual sky-footprint structure is discrete random pixels under that design, not uniform full-sky coverage.

**Baseline Field Cuts**

- Parallax positivity and precision: $\varpi > 0$ and $\varpi / \sigma_{\varpi} \ge 10$.
- Photometric quality: BP/RP flux signal-to-noise floors and a local colour-error cut.
- Typical retained field sample size: $N=219{,}086$ after the local colour-error cut ($227{,}122$ server-side).
- Resulting density CMD (hexbin of $BP - RP$ vs. $M_G$, coloured by $\log_{10} N$ per hex) reveals the main sequence, giant branch, red clump, and sparse white dwarfs.

### 3. Selection on the CMD

**Graded Quality Cuts**

- Quality cuts act as a selection function; tightening $\varpi / \sigma_{\varpi}$ or colour-error ceilings causes faint main-sequence stars, cool dwarfs, and distant giants to thin first.
- Proper data practice states the cuts and displays what is removed rather than reweighting to claim a complete census.

| Cut Stack Level | Colour-Error Threshold | Parallax $S/N$ Threshold | Retained Sample ($N$) | Observed CMD Effect |
| :--- | :--- | :--- | :--- | :--- |
| Loose | $\sigma_{BP-RP} \le 0.10$ | Parent baseline | 226,453 | Broadest coverage of faint/red ends |
| Baseline | $\sigma_{BP-RP} \le 0.05$ | $\varpi / \sigma_{\varpi} \ge 10$ | 219,086 | Standard field CMD ridges intact |
| Strict | $\sigma_{BP-RP} \le 0.02$ | $\varpi / \sigma_{\varpi} \ge 20$ | 109,535 | Faint, red, and giant ends thin markedly |

## Part II: Populations on the Field CMD

### 1. Local Volume and Luminosity Scales

**Volume-Limited vs. Field Samples**

- A volume limit imposes a hard distance ceiling ($d_{\max}$, equivalent to a minimum parallax $\varpi_{\min}$).
- Within $d < 100$ pc ($\varpi > 10$ mas), a *dedicated* HEALPix cluster draw of that selection yields $N=21{,}964$ (not the sparse nearby stars that happen to fall in the field-parent pixels).
- The volume-limited CMD emphasises nearby faint dwarfs and white dwarfs, whereas the broader magnitude/S/N-limited field ($N=219{,}086$) reaches distant giants and the red clump. Neither view alone is a complete luminosity function.

### 2. Field Sequences and Ridges

**Morphological Decomposition**

- Latent physical parameters (mass, age, metallicity) map onto elongated CMD density ridges: main sequence (MS), red giant branch (RGB), red clump, and white-dwarf sequence.
- Sequence labels derived from CMD boxes and ridges are strictly morphological, not spectroscopic types or dynamical masses.
- Estimating a modal $M_G$ ridge at fixed $BP - RP$ colour and subtracting it yields a residual density map highlighting overdensities where the single-star model leaves stars behind (e.g., 47,810 binary candidates).

### 3. Main-Sequence Width and the Binary Proxy

**Unresolved Binaries and RUWE**

- Unresolved binary systems brighten a source at fixed colour relative to a single star.

$$\Delta M_G = 2.5 \log_{10}(2) \approx 0.75 \text{ mag}$$

Where $\Delta M_G$ is the maximum brightening offset for an equal-mass unresolved binary pair.

- Renormalised Unit Weight Error (RUWE) measures excess astrometric noise relative to a single-star model.
- Splitting the field sample at the conventional threshold $\text{RUWE} = 1.4$ (low RUWE $N = 198{,}865$; high RUWE $N = 5{,}675$ among published values) shows that high-RUWE stars preferentially sit above the single-star main sequence.
- Elevated RUWE is a binary/blend proxy, not a mass-ratio ($q$) cut or a confirmed orbital solution; contaminants remain.

## Part III: Environments and Coeval Systems

### 1. Extinction and the Interstellar Medium (ISM)

**Selective Extinction**

- Interstellar dust both dims (extinction, $A_{\lambda}$) and reddens (colour excess) starlight.

$$A_V = R_V E(B - V)$$

Where $A_V$ is visual extinction, $R_V$ is the total-to-selective extinction ratio, and $E(B - V)$ is the visual colour excess.

- Analogous dimming and reddening shifts occur in Gaia $G$ and $BP - RP$ passbands (with colour- and extinction-dependent $R_G$).

**Sightline Comparison**

- Comparing geometric sightlines without per-star $A_G$ corrections isolates dust effects:
  - Galactic plane ($|b| < 10^\circ$, $N = 14,469$): CMD is systematically redder and more scattered; normalised $BP - RP$ histogram shifts redward.
  - High Galactic latitude ($|b| > 50^\circ$, $N = 13,833$): CMD sequences are tighter and bluer due to lower dust columns.

### 2. Open Clusters and Isochrones

**Coeval Populations**

- An open cluster represents a coeval, nearly single-composition stellar population, justifying comparison with theoretical isochrones (loci of fixed age and composition in the CMD).
- Heuristic membership for the Pleiades uses a parallax window ($\sim 5.5\text{--}9.5$ mas) and proper-motion boxes (retaining 1,097 members from a 2,267-star cone).
- Didactic overlays of solar-$[\mathrm{Fe/H}]$ Gaia-band isochrones at 50, 100, and 150 Myr (with $A_V = 0$) align with the Pleiades cluster sequence.
- Applying the exact same isochrones to the volume-limited local field ($N = 21{,}964$) demonstrates divergence: no single age describes a mixed-age field. Overlays illustrate morphology and are not $\chi^2$ age fits.

### 3. White Dwarfs, Kinematics, and Young Stars

**Targeted Population Selections**

- **White-Dwarf Sequence**: Isolated in the volume-limited sample ($\varpi > 10$ mas) using a photometric box ($N = 901$):
  - Colour range: $-0.5 < BP - RP < 1.0$
  - Absolute magnitude range: $10 < M_G < 15$
  - Diagonal boundary: $M_G > 9 + 4.5(BP - RP)$
- **Kinematic Clumps (Moving Groups)**: Identified as coherent overdensities in proper-motion and parallax space $(\mu_{\alpha*}, \mu_{\delta}, \varpi)$ within the local volume (e.g., heuristic clump of $N = 259$ stars).
- **Pre-Main-Sequence (Young) Stars**: Identified in regions such as Upper Scorpius (2,418 members from a 5,000-star cone) as candidates lying $\ge 1$ mag above the volume-limited field MS median ridge at fixed colour ($N = 1,000$).

## Part IV: Specialised DR4 Products

### 1. Pulsators on the CMD

**Period-Luminosity Relations**

- Classical pulsators (Cepheids from `vari_cepheid` and RR Lyrae from `vari_rrlyrae`) occupy distinct CMD loci.
- Fundamental pulsation period $P$ (from `pf`, in days) orders intrinsic luminosity within each class.
- Plotting $M_G$ against $\log_{10} P$ for well-measured pulsators ($\varpi / \sigma_{\varpi} \ge 5$, $\varpi > 0.2$ mas) demonstrates the period-luminosity relation qualitatively without claiming a calibrated fit.

### 2. NSS Orbits versus the RUWE Proxy

**Orbital Solutions vs. Astrometric Noise**

- Non-Single-Star (NSS) two-body orbital solutions provide orbital period $P$ (`nss_two_body_orbit.period`, in days) and solution type, offering a physical correction path for systems where the single-star astrometric model fails.
- Parent-overlap NSS ($N = 7{,}201$) compared against the high-RUWE field sample ($\text{RUWE} > 1.4$, $N = 5{,}675$) shows that the two selections overlap on the CMD but are not identical.
- Orbital period distributions are examined in $\log_{10}(P / \text{day})$.

### 3. Extinction-Corrected CMDs

**Per-Star Extinction Correction**

$$M_{G,0} = M_G - A_G$$

Where $M_{G,0}$ is extinction-corrected absolute magnitude, $M_G$ is observed absolute $G$ magnitude, and $A_G$ is catalogue extinction in $G$ (`ag`, in mag).

$$(BP - RP)_0 = (BP - RP) - E(BP - RP)$$

Where $(BP - RP)_0$ is dereddened colour, $BP - RP$ is observed colour, and $E(BP - RP)$ is catalogue colour excess (`ebpminrp`, in mag).

- Requiring published $A_G$ and $E(BP - RP)$ values ($N = 218{,}503$ of the $219{,}086$ field parent) introduces its own selection function.

### 4. Astrophysical Parameters from XP Spectra (GSP-Phot)

**Physical Labels and Distance Estimators**

- GSP-Phot derives effective temperature ($T_{\mathrm{eff}}$), surface gravity ($\log g$), and metallicity ($[\mathrm{M/H}]$) from low-resolution BP/RP (XP) spectra under atmospheric models and priors.
- Plotting $\log g$ against $T_{\mathrm{eff}}$ constructs the Kiel diagram.
- Comparing geometric inverse-parallax distance ($d_{\varpi} = 1000 / \varpi_{\mathrm{mas}}$) against `distance_gspphot` ($d_{\mathrm{GSP}}$) on a log-log scale reveals scatter off the 1:1 line, illustrating divergence between two estimators of the same physical quantity.

### 5. GSP-Spec from RVS Spectra

**Spectroscopic vs. Photometric Estimators**

- GSP-Spec derives $T_{\mathrm{eff}}$, $\log g$, $[\mathrm{M/H}]$, and bulk alpha-enhancement $[\alpha/\mathrm{Fe}]$ from higher-resolution Radial Velocity Spectrometer (RVS) spectra.
- Requiring RVS solutions imposes a bright, cool stellar selection.
- Pairwise comparisons on stars with both solutions ($[\mathrm{M/H}]_{\mathrm{Phot}}$ vs. $[\mathrm{M/H}]_{\mathrm{Spec}}$ and $T_{\mathrm{eff,Phot}}$ vs. $T_{\mathrm{eff,Spec}}$) show systematic scatter off the 1:1 line due to differing data, models, and priors.

### 6. Elemental Abundances from GSP-Spec

**Bulk Alpha vs. Individual Elements**

- Bulk $[\alpha/\mathrm{Fe}]$ (from `ap_rvs`) summarises overall alpha-element enhancement, whereas individual elemental ratios such as $[\mathrm{Mg/Fe}]$ and $[\mathrm{Ca/Fe}]$ (from `ap_chem`) trace specific nucleosynthetic species.
- While $[\mathrm{Mg/Fe}]$ tracks $[\alpha/\mathrm{Fe}]$ and $[\mathrm{Ca/Fe}]$ tracks $[\mathrm{Mg/Fe}]$ on the same stars, pipeline differences and spectral line selection leave residual scatter off the 1:1 relation.
- Requiring published Mg abundances selects bright, cool RVS stars.

### 7. Total Galactic Extinction (TGE) Map vs. Stellar Extinction

**Total-Column vs. Foreground Dust**

- The Total Galactic Extinction (TGE) map provides the median monochromatic total-column extinction $A_{0,\mathrm{TGE}}$ along a sightline, indexed by HEALPix level-9 pixel:

$$\mathrm{HEALPix}_9 = \left\lfloor \frac{\text{source\_id}}{2^{35} \times 64} \right\rfloor$$

Where $\mathrm{HEALPix}_9$ is the level-9 sky pixel index, and $\text{source\_id}$ is the Gaia source identifier.

$$\Delta A_0 = A_{0,\mathrm{TGE}} - A_{0,*}$$

Where $\Delta A_0$ is the extinction residual, $A_{0,\mathrm{TGE}}$ is the TGE map total-column extinction, and $A_{0,*}$ is the GSP-Phot extinction to the star.

- Positive residuals ($\Delta A_0 > 0$) concentrate strongly toward the Galactic plane ($|b| \approx 0^\circ$), where significant dust lies behind the star. Substituting total-column map extinction for stellar extinction introduces systematic error.

### 8. Variability Classes on the CMD

**Multi-Class Loci and Periods**

- Overlaying multiple `vari_*` families on the field CMD demonstrates that distinct evolutionary and binary regimes occupy separate loci:
  - Cepheids ($N = 725$) and RR Lyrae ($N = 3,692$): period from `pf` (days).
  - Eclipsing binaries ($N = 4,000$): period derived from frequency via $P = 1/\nu$ (days), where $P$ is orbital period and $\nu$ is frequency.
  - Young Stellar Objects (YSO, $N = 2,999$) and flaring stars ($N = 2,995$): young/active candidates.

### 9. NSS Solution Types

**Data Paths and RUWE Overlap**

- NSS solutions are partitioned by `solution_type` (2,500 stars per teaching subset), reflecting distinct observational pathways:
  - `Orbital` and `OrbitalAlternative`: astrometric orbits.
  - `EclipsingBinary`: photometric eclipsing binaries.
  - `SB1`: single-lined spectroscopic binaries.
  - `AstroSpectroSB1`: combined astrometric and spectroscopic solutions.
- Solution families diverge in CMD locus, orbital period distribution (spanning $10^{-1}$ to $10^{4}$ days), and fractional overlap with $\text{RUWE} > 1.4$.

### 10. Multi-Element Chemistry: Alpha vs. Iron-Peak

**Nucleosynthetic Enrichment Channels**

- Core-collapse supernovae enrich alpha elements (Mg, Si) relative to Fe at early galactic times, whereas iron-peak elements (Ni) track Fe more closely.
- Requiring simultaneous Mg, Si, and Ni measurements ($N = 6,000$) imposes a bright, cool RVS selection.
- In chemical planes ($[\mathrm{X/Fe}]$ vs. $[\mathrm{M/H}]_{\mathrm{Spec}}$) and element-to-element comparisons:
  - $[\mathrm{Si/Fe}]$ tracks $[\mathrm{Mg/Fe}]$ along the 1:1 alpha-enrichment locus.
  - $[\mathrm{Ni/Fe}]$ diverges from $[\mathrm{Mg/Fe}]$, remaining flat near solar ratios as an iron-peak tracer.

## Scope and Methodological Boundaries

- **Stellar Structure**: No stellar interior modelling or MESA microphysics; isochrones appear strictly as didactic overlays for coeval clusters.
- **Mass-Luminosity**: No mass-luminosity law is inferred from $G$, $BP - RP$, and $\varpi$ alone.
- **Completeness**: No complete luminosity function is claimed; every sample carries a stated selection function.
- **Model Dependence**: Specialised labels and corrections replace proxies but do not eliminate model dependence; Phot/Spec, elemental/bulk, and map/stellar estimators can still disagree on identical stars.
- **Catalogue Scope**: Analysis uses selected subsamples rather than full specialised catalogues; raw XP/RVS spectra, epoch light curves, and external 3D dust maps are out of scope.

## Master Glossary

| Term / Symbol | Units / Conversion | Definition |
| :--- | :--- | :--- |
| Parallax ($\varpi$) | mas; $d_{\mathrm{pc}} = 1000 / \varpi_{\mathrm{mas}}$ | Annual angular shift used to derive geometric distance for $\varpi > 0$ |
| Apparent $G$ ($G$) | mag | Observed Gaia broadband apparent magnitude |
| Absolute $G$ ($M_G$) | mag | Intrinsic $G$ magnitude at 10 pc; $M_G = G + 5\log_{10}(\varpi_{\mathrm{mas}}) - 10$ |
| Colour ($BP - RP$) | mag | Gaia blue minus red photometry (`bp_rp`) |
| Distance modulus ($\mu$) | mag | Difference between apparent and absolute magnitude; $\mu = 5\log_{10}(d_{\mathrm{pc}}) - 5$ |
| Proper motion ($\mu_{\alpha*}$, $\mu_{\delta}$) | mas yr$^{-1}$ | Angular motion on the sky; never bare $\mu$ in this guide |
| Density CMD | $\log_{10} N$ per hex | Hexbin plot of $(BP - RP, M_G)$ with bright stars upward and hot/blue stars leftward |
| `random_index` | Dimensionless integer | Catalogue permutation key; contiguous windows unused for the field parent (HEALPix cluster instead) |
| Selection bias | — | Systematic alteration of the retained CMD population caused by quality or magnitude cuts |
| Volume limit | pc (or mas) | Hard maximum distance ceiling $d_{\max}$ (minimum parallax $\varpi_{\min}$) |
| Ridge | mag | Modal density track along an evolutionary sequence at fixed colour |
| RUWE | Dimensionless | Renormalised Unit Weight Error; excess astrometric noise vs. single-star model ($\text{RUWE} > 1.4$ binary/blend proxy) |
| Mass ratio ($q$) | — | Secondary-to-primary mass ratio in a binary; not measured by RUWE alone |
| Isochrone | Myr / Gyr | Theoretical CMD locus of fixed age and chemical composition |
| $A_G$, $E(BP - RP)$ | mag | Catalogue extinction in $G$ (`ag`) and colour excess (`ebpminrp`) |
| $M_{G,0}$, $(BP - RP)_0$ | mag | Extinction-corrected absolute magnitude ($M_G - A_G$) and dereddened colour |
| NSS | — | Non-Single-Star orbital solutions (`nss_two_body_orbit`) |
| `solution_type` | — | NSS orbit family label (e.g., `Orbital`, `EclipsingBinary`, `SB1`, `AstroSpectroSB1`) |
| GSP-Phot | K, cgs, dex | Astrophysical parameters ($T_{\mathrm{eff}}$, $\log g$, $[\mathrm{M/H}]$) and distances derived from XP spectra |
| GSP-Spec | K, cgs, dex | Astrophysical parameters ($T_{\mathrm{eff}}$, $\log g$, $[\mathrm{M/H}]$, $[\alpha/\mathrm{Fe}]$) derived from RVS spectra |
| Kiel diagram | $\log g$ (cgs) vs. $T_{\mathrm{eff}}$ (K) | Spectroscopic analogue of the HR diagram |
| `dex` | — | Decimal exponent; logarithmic abundance unit |
| `cgs` | — | Centimetre–gram–second units (surface gravity) |
| ICRS | — | International Celestial Reference System (Gaia sky coordinates) |
| HEALPix | — | Hierarchical Equal Area isoLatitude Pixelisation; TGE uses level 9 |
| Teaching subset / query cap | — | Fixed-$N$ ADQL subsample for reproducible notebooks; not a complete class census |
| `ap_chem` | dex | Individual elemental abundance ratios (e.g., $[\mathrm{Mg/Fe}]$, $[\mathrm{Ca/Fe}]$, $[\mathrm{Si/Fe}]$, $[\mathrm{Ni/Fe}]$) |
| Alpha / Iron-peak | dex | Nucleosynthetic enrichment channels: core-collapse tracers (Mg, Si) vs. Fe-tracking species (Ni) |
| TGE map ($A_{0,\mathrm{TGE}}$) | mag | Total Galactic Extinction HEALPix level-9 map median monochromatic total-column extinction |
| $A_{0,*}$ | mag | GSP-Phot monochromatic extinction to an individual star |

## Priority Fixes (this revision)

1. ~~Expand thin Gaia analysis sections~~ — §1.2, §1.4, §2.3, §5.2 deepened; handbook closes with Key analyses / Conclusion / Open avenues (`conclusion.tex`) before the boundaries coda.
2. Keep Sample Cards aligned with gathered figures; teaching-cap disclosure where equal-$N$ draws appear.
3. Light copy-edit pass on remaining chapters as needed; do not import `18-*` exploration results into Key analyses.
