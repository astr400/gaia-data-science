# Gaia DR4 release briefing

Dataset briefing for people who query Gaia Data Release 4. Column definitions for `gaia_source` and this repository’s HEALPix draws stay in the [field guide](gaia-dr4-gaia-source-fields.md). Worked samples stay in the handbook, [`writeups/handbook/main.pdf`](../writeups/handbook/main.pdf).

Sources for the numbers below: the [DR4 content page](https://www.cosmos.esa.int/web/gaia/dr4) (inventory last updated 14 September 2026), the [DR4 documentation](https://gea.esac.esa.int/archive/documentation/GDR4/) release 1.0 (30 November 2026), the [known-issues page](https://www.cosmos.esa.int/web/gaia/dr4-known-issues) (items dated 2 December 2026), and the archive description (arXiv:2612.02808). The September inventory and the November documentation agree at the level used here; where a count is exact, it is the content-page inventory.

## Abstract

Gaia Data Release 4 is the public catalogue for the nominal mission plus the first six months of the extended mission. The observations run from 25 July 2014 (10:30 UTC) through 20 January 2020 (22:00 UTC), 66 months in all. The nominal phase ends on 16 July 2019. Positions and proper motions are given at the reference epoch J2017.5 (2 July 2017, 09:00:00 TCB).

The processing publishes results for about 2.79 billion sources. The table `gaia_source` is the high-quality subset with both astrometry and photometry: 2,000,033,276 rows, 586 GB. About 85 million of those sources also have a valid radial velocity. Basic astrophysical parameters cover about one billion sources, and star / galaxy / quasar classifications cover about 1.6 billion.

The full set of Parquet files weighs 426 TB. The [content page](https://www.cosmos.esa.int/web/gaia/dr4) rounds the same release to about 400 TB. Gaia DR3 was 10 TB. Almost all of the new volume is epoch data: individual CCD samples, transit photometry, and transit spectra. The source catalogues are a few terabytes.

A `gaia_source` row is a consolidated, source-level summary of a flux-limited scanning survey. It is the chosen model for one celestial source after 66 months of windows, calibrations, and pipeline selection. Reading it as a volume-complete stellar census, or as the raw CCD record, misstates what DPAC published.

## What changed relative to earlier releases

Earlier Gaia catalogues kept only the sources the pipelines were willing to publish. DR4 publishes a result for every processed source, about 2.79 billion, in the `all_source_*` tables. `gaia_source` remains a quality subset, now defined as sources with both high-quality astrometry and high-quality photometry.

Parameters inside `gaia_source` are consolidated. Several modules may have solved the same source (a single-star astrometric model, a non-single-star model, a crowded-field image, a source-environment detection). Consolidation picks one origin for each block of parameters. A binary-star solution can replace the default single-star solution. The columns `astrometry_origin`, `g_photometry_origin`, and `colour_origin` record which module supplied the block. The documentation summarises this step in §18.3 and in Gaia Collaboration et al. (2026b), “Content and properties”.

DR4 is also the first release that publishes, at full scale, the time series underneath those summaries: epoch astrometry, epoch photometry, epoch BP/RP spectra, epoch RVS spectra, and the CCD sample images those measurements come from. Access for those products is DataLink, described by de Bruijne et al. (2026). Mean spectra, variability classifications, non-single-star orbits, and astrophysical parameters were already part of the DR3 design; the DR4 versions cover the longer time base and, for many of them, a larger source list. The [papers index](https://www.cosmos.esa.int/web/gaia/dr4-papers) is the map from product to processing paper. The documentation itself is more than 2500 pages and is complementary to about 60 processing papers.

Solar-system objects follow a separate path and do not appear in `gaia_source`. They are in `sso_source` (436,551 objects). Very bright stars that saturate the default windows are in `bright_source_astrometry` (49 of the 51 brightest stellar sources). Crowded-field and source-environment pipelines add sources that the main astrometric list does not contain.

**Notes**

- A DR3 `source_id` is not a join key into DR4. The content page states that the neighbourhood of a DR4 source can contain none, one, or several E/DR3 counterparts. Use `dr3_neighbourhood` (2,448,832,159 rows).
- `all_source_astrometry` and `all_source_photometry` are the core-pipeline view. Sources that exist only in the crowded-field list or the source-environment list are absent from those two tables. `all_source_match` records the associations among `all_source_astrometry`, `gaia_source_environment`, and `crowded_field_source`.
- Simulation tables (`gum_mw`, `gum_galaxy`, `gum_qso`, `gum_sn`, `gaia_source_simulation`) are Gaia Universe Model and Gaia Object Generator realisations. They sit in the same archive and are not observations.

## Size and where the bytes live

DPAC labels products by data level:

| Level | What a record is |
| --- | --- |
| DL1 | CCD sample values (image data), after pre-processing |
| DL2 | One transit or one CCD crossing (epoch data) |
| DL3 | One source: a summary of the accepted observations |
| DL4 | A derived quantity that folds in an astrophysical model or prior |

Two protocols serve them. TAP tables are the summaries and the smaller catalogues (`gaiadr4.gaia_source` and the rest). DataLink serves products that do not fit a modest table: epoch series, spectra, images, and Markov-chain samples.

The inventory below is the part of the release a user is most likely to mistake for “the catalogue”. Volumes are the 14 September 2026 content table. The November documentation’s single total for the Parquet collection is 426 TB.

| Product | Level | Access | Rows | Volume |
| --- | --- | --- | --- | --- |
| `gaia_source` | DL3 | TAP | 2,000,033,276 | 586 GB |
| `all_source_astrometry` | DL3 | TAP | 2,793,009,568 | 610 GB |
| `all_source_photometry` | DL3 | TAP | 2,793,009,568 | 755 GB |
| `all_source_flags` | DL3 | TAP | 2,793,009,568 | 44 GB |
| `all_source_rvs` | DL3 | TAP | 312,247,580 | 28 GB |
| `epoch_astrometry` | DL2 | DataLink | 129,625,750,708 | 62 TB |
| `epoch_photometry` | DL2 | DataLink | 121,845,163,512 | 7.2 TB |
| `epoch_photometry_ccd` | DL2 | DataLink | 121,845,163,512 | 23 TB |
| `epoch_image` | DL1 | DataLink | 129,754,155,338 | 113 TB |
| `xp_epoch_spectrum` | DL2 | DataLink | 121,070,897,406 | 119 TB |
| `xp_continuous_mean_spectrum` | DL3 | DataLink | 1,824,229,813 | 22 TB |
| `rvs_epoch_spectrum` | DL2 | DataLink | 6,910,785,949 | 49 TB |
| `rvs_mean_spectrum` | DL3 | DataLink | 250,022,127 | 1.8 TB |
| `mcmc_samples_gsp_phot` | DL4 | DataLink | 998,981,564 | 9.3 TB |

Epoch images, epoch BP/RP spectra, and epoch RVS spectra dominate the disk. The table most CMD and kinematic work starts from, `gaia_source`, is 586 GB.

A second copy of the release exists as a bulk-download repository of VOParquet files (archive paper, arXiv:2612.02808). That repository omits the transit-level astrometric and spectroscopic products and the CCD-level photometric products, together 367 TB. Those files stay on the archive via DataLink. The bulk repository does include bright “golden sample” subsets of the six largest epoch products, 34 TB in total, limited to $G \le 16$ (astrometry and photometry) or $G_{\mathrm{RVS}} \le 14$.

This repository does not download the release. Samples are HEALPix cluster draws, complete fetches of small selections, or cone-complete cuts, as in the [field guide](gaia-dr4-gaia-source-fields.md).

## Instrument

Gaia carries two telescopes whose lines of sight are separated by a basic angle of $106.5^\circ$. The angle is large so that one spin measures both narrow pairs and stars on opposite sides of the sky, and it is deliberately not a simple fraction of $360^\circ$ so that the scan does not close on itself too quickly. The Basic Angle Monitor is a metrology interferometer that tracks changes in that angle; its observations are published as `bam_observation` (about 2.3 TB). A drift in the basic angle couples directly into the parallax zero-point. Mora et al. (2026) describe the DR4 processing of the monitor; Lindegren et al. (2026) give the parallax-bias recipe.

Both telescopes feed one focal plane, read out in time-delayed integration: the charge packets shift in step with the star images as the satellite spins. The focal-plane assembly has 106 CCDs. In scan order a source crosses a sky-mapper strip (detection and a first magnitude), the astrometric field (the along-scan positions that become the astrometry and the $G$ flux), then the blue and red slitless spectrophotometers (BP and RP), and, for sources that send enough light into the spectrograph, the Radial Velocity Spectrometer (RVS). The design is set out in Gaia Collaboration et al. (2016b); the RVS optical train is Cropper et al. (2018). Radiation damage to the CCDs over the mission is Crowley et al. (2026).

The spacecraft does not take pointed full-frame images. A full focal-plane readout would be far more than the downlink can carry. On-board processing keeps a window around each confirmed detection, bins most windows across the scan, and compresses the result. The window class depends on an on-board $G$ estimate. The faintest ordinary class covers magnitudes up to $G = 21$; brighter classes keep more samples and, for the brightest stars, a two-dimensional window. Stars bright enough to saturate the default windows use a separate gating mode, and 49 of the brightest sources were reduced by a dedicated pipeline (`bright_source_astrometry`; Delgado et al. 2026).

The mission performance pages quote a completeness near $G \approx 20.7$ in uncrowded sky for point sources. In crowded fields the on-board window assignment keeps the brighter objects, so the faint limit moves brightward. The published CCD samples (`epoch_image`) are pre-processed and sky-projected. They are the calibrated windows, not the telemetry stream.

## Observations

The attitude over the 66 months is the commanded scanning law in `commanded_scan_law`. Two laws were used, both with solar-aspect angle $\xi = 45^\circ$ and spin rate $\omega = 59.9605$ arcsec s$^{-1}$ (documentation Table 1.10).

For the first month the satellite followed the ecliptic-pole scanning law, a calibration pattern that returns repeatedly to the ecliptic poles so that geometry and the line-spread function can be bootstrapped. For the rest of the interval it followed the nominal scanning law: a spin period of six hours, and a 63-day precession of the spin axis around the solar direction at $\xi = 45^\circ$. Most of the mission uses forward precession. Reverse precession was used only in one data segment (documentation §1.1.4 and §1.3.2). The difference between the commanded attitude and the true attitude is under about 30 arcsec; the reduction uses the reconstructed attitude, not the command.

The three motions — spin, precession, and the annual orbit around the Sun — give full-sky coverage in at least two scan directions every six months. The documentation quotes about 70 astrometric and photometric focal-plane transits per source, on average, over the nominal five-year mission. Each focal-plane transit crosses a strip of CCDs, so the CCD-level series is several times longer than the field-of-view light curve. The average hides a strong pattern: the ecliptic poles are crossed more often than the ecliptic plane, and the opening month of pole scanning adds still more pole transits. Dead intervals that the pipelines ignored are listed in `gaia_gap` (30,162 rows), separately for astrometry, photometry, and spectroscopy.

The same $45^\circ$ aspect angle keeps solar-system objects out of both fields when they lie within $45^\circ$ of the Sun or of opposition. Main-belt asteroids are therefore always observed at a non-negligible phase angle, and the signal-to-noise of a given body changes from transit to transit (documentation §1.1.4).

Detection itself is a flux cut. The on-board sky mapper confirms a window only for sources bright enough, and isolated enough, to win a window. The coding of the on-board $G$ estimate runs from about $G = 5$ to $G = 21$ (datamodel for `onboard_detection_af_xp`). RVS and the higher-level uses of BP/RP are sparser than the $G$-band list: `all_source_rvs` has 312 million rows, mean RVS spectra cover 250 million sources, and mean BP/RP spectra cover 1.82 billion. Those are still flux-selected subsets of the 2.79 billion astrometric sources, not a second complete survey.

## From samples to rows

Downlinked windows enter daily initial treatment and then a set of cyclic pipelines. The documentation overview is §1.2.3; each box below has a DR4 paper that carries the real procedure. The diagram is the user-level chain, not the iteration schedule inside DPAC.

```mermaid
flowchart LR
  windows[Onboard windows]
  idt[Daily initial treatment]
  agis[AGIS astrometry]
  phot[G BP RP photometry]
  xp[BP/RP spectra]
  rvs[RVS]
  special[Crowded fields SEAPipe bright stars SSO]
  derived[NSS variability Apsis]
  consol[Consolidation]
  windows --> idt --> agis
  idt --> phot --> xp
  idt --> rvs
  agis --> special
  agis --> derived
  phot --> derived
  rvs --> derived
  xp --> derived
  special --> consol
  derived --> consol
  agis --> consol
  consol --> gaiaSource[gaia_source]
  agis --> allAst[all_source_astrometry]
```

**Astrometry.** The Astrometric Global Iterative Solution (AGIS; documentation §4.1.2, Hernandez et al. 2026) adjusts source parameters, the satellite attitude, the geometric calibration, and a small set of global parameters to the CCD observations. Only primary sources enter that joint fit: about 27 million for DR4, among them well over one million quasars tied to the ICRF. Primary sources are chosen to be well observed, apparently single or quasars, and spread in position, magnitude, and colour. Once attitude and calibration are fixed, every other source gets a secondary solution. The line-spread and point-spread model used to locate those images is Rowell et al. (2026). The celestial frame built from the quasars is Gaia-CRF4 (Gaia Collaboration et al. 2026h).

**Photometry and BP/RP.** Integrated $G$, $G_{\mathrm{BP}}$, and $G_{\mathrm{RP}}$ photometry is Evans et al. (2026). The low-resolution slitless spectra are De Angeli et al. (2026), with pre-processing in Busso et al. (2026) and the external calibration, including the passbands, in Montegriffo et al. (2026). A mean magnitude or a mean spectrum is the combination of the transits the pipeline accepted. It is not a single exposure, and it is not the mean of every window the sky mapper opened.

**RVS.** Mean and epoch spectra, radial velocities, and line-broadening parameters are Sartoretti et al. (2026); the radial-velocity validation is Katz (2026). Epoch RVS spectra are published in the solar barycentric frame; mean RVS spectra are rest-frame and normalised. Double-lined transits, emission-line spectra, and blends have their own papers (Damerdji 2026a, Frémat et al. 2026, Seabroke et al. 2026).

**Special source lists.** Crowded fields are reduced from calibrated images rather than from the default one-dimensional windows (Gaia Collaboration et al. 2026, crowded-field papers). Source Environment Analysis stacks windows around main-catalogue sources and looks for faint neighbours (Harrison et al. 2026b); the same stacks produced residual images, with the central point source removed, for sources at $G < 13$ (Harrison et al. 2026a). Bright-star astrometry is Delgado et al. (2026). Solar-system objects are a separate orbit-and-reflectance chain (Gaia Collaboration et al. 2026q) and never join `gaia_source`.

**Derived catalogues.** Non-single-star processing (Arenou 2026 for unresolved astrometric solutions; Dsilva et al. 2026 for resolved pairs) tests acceleration, orbital, and variability-induced-mover models against the epoch data. Variability processing first marks variables in a general detection step (about 281 million stars; Gavras et al. 2026) and then classifies a subset (27 million stars in 36 types; Eyer et al. 2026). Astrophysical parameters (Apsis; Creevey et al. 2026a) fit the mean BP/RP spectra and the mean RVS spectra with synthetic libraries (Korn et al. 2026). GSP-Phot and GSP-Spec are those two fits. FLAME turns a subset into luminosity, mass, and age. The RVS chemical catalogue lists abundances for 20 species. Discrete source classification supplies the star / galaxy / quasar probabilities. These products are DL4: the fit includes the library and the prior.

**Consolidation.** The last step that builds `gaia_source` chooses, per source, which module’s astrometry and photometry to publish, and copies a selection of classifications and parameters alongside them. `all_source_astrometry` (2,793,009,568 rows) keeps the core astrometric pipeline, including sources that did not meet the `gaia_source` quality cut. `all_source_photometry` is the core photometric pipeline on the same source list. `all_source_rvs` is the core spectroscopic pipeline and is shorter (312 million rows) because many sources have no RVS result.

## What a row represents

A row of `gaia_source` is one celestial source after cross-match and duplicate suppression, carrying the parameters of the single module consolidation chose for each block. Duplicate suppression aimed to drop pairs closer than 120 mas; the known-issues page records the pairs that remain (see below). The join key to other DR4 tables is `source_id`. That identifier encodes a HEALPix pixel. It does not encode “the same astrophysical object as this DR3 source”.

`parallax`, `pmra`, and `pmdec` on that row are the consolidated astrometric solution at J2017.5, with formal uncertainties from that solution. `ruwe` (renormalised unit weight error) summarises how badly a single-star model fits the along-scan residuals. A large RUWE is a hint that the residuals are not those of an isolated point source; it is not itself a binary classification. When `astrometry_origin` names an NSS table, the orbit or acceleration model lives in that table, and the `gaia_source` columns are whatever consolidation copied.

`phot_g_mean_mag`, `phot_bp_mean_mag`, `phot_rp_mean_mag`, and `bp_rp` are mean fluxes over accepted transits, on the Vega system, after the photometric calibration. They are not a contemporaneous colour measured at the reference epoch. Epoch photometry (`epoch_photometry` at field-of-view level in $G$, BP, and RP; `epoch_photometry_ccd` at CCD level in $G$) is the time series those means compress.

Epoch astrometry and `epoch_image` are the closer-to-detector layer. Both are still ground-processed: the images are electronically de-biased and astrometrically calibrated sample values inside the on-board windows. The table `onboard_detection_af_xp` (155 billion rows, 1.9 TB) is the broader detection log, including windows that were deleted on board, lost in transmission, or rejected on the ground as spurious. Those extra detections do not have `epoch_image` or `epoch_astrometry` rows.

An `ap_xp` or `ap_rvs` row is a fit of a synthetic library to a mean spectrum, optionally pushed through an isochrone step in FLAME. The atmospheric parameters and abundances are properties of that fit. GSP-Phot also publishes the Markov chains (`mcmc_samples_gsp_phot`, 9.3 TB) for sources where the posterior, not only the point estimate, matters. Training sets used by the classifiers are themselves tables (`training_sources_dsc`, `training_sources_uca_oa`).

**Notes**

- Formal errors are the pipeline’s internal uncertainties. External checks (Fabricius 2026 and the product validation papers) are where residual systematics are quantified. The parallax zero-point is the clearest example: a published recipe sits on top of the formal $\sigma_\varpi$.
- Mean BP and RP magnitudes can be biased by crowding and by blends even when $G$ is well measured. DR4 carries a `blended` flag on the high-quality table for that failure mode; the field guide records how this repository uses it.
- `all_source_rvs` having a row does not mean `gaia_source.radial_velocity` is filled. The documentation’s “about 85 million” valid radial velocities is the `gaia_source` subset, not the 312 million RVS pipeline rows.

## Selection and sampling bias

Three different selections sit between the sky and a plot. Mixing them up produces the usual over-confident HR diagram.

**Survey selection.** Gaia recorded sources the sky mapper could window. The faint edge in uncrowded sky is near $G \approx 20.7$, and the on-board coding stops at $G = 21$. Crowding, gating of very bright stars, and the special bright-star list move that edge. Scan-law density means the poles have more transits than the ecliptic, so a cut on the number of observations, or on signal-to-noise, keeps a different sky than a cut on $G$ alone. RVS parameters, chemical abundances (`ap_chem` has 35,825,564 rows), and GSP-Phot parameters (`ap_xp` has 999,939,280 rows) each impose a brighter, cleaner subset than `all_source_astrometry`. Publishing `gaia_source` as the high-quality intersection of astrometry and photometry is a further cut: about 0.79 billion processed sources are in the `all_source_*` tables and not in `gaia_source`.

**Estimator bias.** Parallaxes in DR4 still carry a zero-point that varies with magnitude, colour, and sky position. Lindegren et al. (2026) give the correction; the known-issues page discusses residuals of the form $\varpi - \texttt{tentative\_parallax\_bias}$, including subsets of quasars and galaxies whose corrected parallaxes sit systematically negative when the source is extended. A cut $\varpi > 0$, or a cut on $\varpi / \sigma_\varpi$, keeps nearby and high-signal stars and drops much of the distant Galaxy. That is a property of the estimator and the cut, on top of the survey’s flux limit. Absolute magnitude in this repository uses the geometric parallax,

$$
M_G = G + 5\log_{10}(\varpi_{\mathrm{mas}}) - 10,
$$

implemented in `gaia_common.cmd.absolute_g_magnitude`, and it is only defined for $\varpi > 0$. Scan-angle systematics are a second estimator problem: the satellite’s repeating scan directions imprint spurious periods and spurious astrometric signals. The table `spurious_signal` (about 1.98 billion rows) collects statistics for that test, and the known-issues page warns that variability samples are affected.

**This repository’s sample design.** Analyses here do not read the 2.79 billion rows. The field parent is a HEALPix level-8 cluster draw: a fixed random subset of pixels, every source inside those pixels, so each source has the same inclusion probability and the footprint is patchy on the sky. Quality cuts inside an analysis (parallax signal-to-noise, flux signal-to-noise, colour error) then thin that parent toward nearby, high-signal stars. The procedure, the seed, and the current sample size are in the [field guide](gaia-dr4-gaia-source-fields.md). A selection function for the plots in the handbook is the survey selection, then the cluster draw, then those cuts.

**Notes**

- A HEALPix cluster sample answers “what does this quality cut do on a fair sky sample?”. It does not undo the magnitude limit or the parallax zero-point.
- Open-cluster and cone selections in the analyses are complete inside a geometric boundary. They are not interchangeable with the field parent.

## Limitations to check before trusting a column

The [known-issues page](https://www.cosmos.esa.int/web/gaia/dr4-known-issues) is part of the release documentation and is still growing. The items below were published on 2 December 2026. Re-read the live page before a result depends on a flag, a bright binary, or an epoch uncertainty. Fabricius (2026) is the validation summary that belongs next to that page.

Defects that change ordinary catalogue work:

- **NSS astrometry missing from `gaia_source`.** Sources whose astrometry was taken from the non-single-star pipeline can appear with null `parallax`, `pmra`, and `pmdec`. The note lists 2,995,624 JerkColour solutions, 539,790 OrbitalPoorlyConstrained solutions, and 1,108 AstroSpectroSB2 solutions (the page heads the item as nearly 3 million). The values are in `nss_acceleration_astro` and `nss_two_body_orbit`. The query in the note selects them with `astrometry_origin` and `parallax is null`. The same bug disturbed epoch propagation for a handful of `dr3_neighbourhood` matches, including at least one well-known high-proper-motion white dwarf.
- **Duplicate sources inside `gaia_source`.** 118,920 pairs sit closer than 120 mas, the separation at which one member was supposed to be dropped. Most are crowded-field and source-environment sources that were both inserted. A few thousand pairs share identical astrometry because one crowded-field solution replaced several main-catalogue sources.
- **Unreliable $G$ flags disagree.** Where `g_photometry_origin` is the core photometry, `unreliable_g_photometry` on `gaia_source` and `unreliable_g` on `all_source_photometry` can differ. For almost 9 million sources the `gaia_source` flag is the stricter one (fewer than 10 $G$-band CCD observations). For nearly 33 thousand sources the `gaia_source` flag is wrongly clear and the photometry should have been replaced by `all_source_astrometry.raw_g_mean_mag`.
- **Epoch photometry errors need a renormalisation.** DPAC published the coefficients as DR4 auxiliary data (“Gaia DR4 coefficients for photometric error renormalization”). The formal epoch uncertainties in the DataLink light curves are not the final errors until that factor is applied.

Shorter items on the same page, easy to miss and costly if the column is the science:

- `sso_observation.phase_angle` is stored in radians; the unit in the datamodel text is degrees. Asteroid (433) Eros is duplicated in `sso_source`.
- 51 residual images are empty (the flux map is zeros). 10,119 Gaia-CRF4 cross-matches to DR3 `source_id` values point at identifiers that do not exist in DR3.
- After the tentative parallax bias is removed, some quasar and galaxy subsets with signs of a resolved host still show a systematically negative mean parallax, often by $100\,\mu\mathrm{as}$ or more. The shift is typically a fraction of the single-source random error and shows up in the mean of a large subsample.
- Variability maps retain scanning-law and scan-angle signals. The rotational-modulation sky map shows the Kepler footprint. Several `vari_*` tables contain null or inconsistent columns; the page lists them table by table.
- `gaia_source_environment` has 21,584 sources with a parallax or a proper-motion component set to zero, and 942 spurious sources closer than 75 mas to another environment source. The `non_single_star` flag omits some binary solution types.

**Notes**

- A known issue is a processing or documentation defect. The parallax zero-point, the flux limit, and the scan-law density are properties of the survey even when every flag is correct.
- Auxiliary data and software (passbands, the bolometric-correction tool, the parallax-bias tool, NSS tools) are linked from the documentation entry point, not shipped in this repository.

## How this repository uses the release

Queries go to the ESA Archive TAP endpoint through `gaia_common.tap`, with the schema prefix `gaiadr4.`. The usual science table is `gaiadr4.gaia_source`. Joins to variability, non-single-star, and astrophysical-parameter tables use `source_id`. Epoch products are out of scope for the default samples; a later analysis that needs a light curve or a mean spectrum should treat DataLink as a different access path and a different volume.

Column roles, the absolute-magnitude definition, and the HEALPix cluster recipe are the [field guide](gaia-dr4-gaia-source-fields.md). The handbook chapters take those samples and show what survives the cuts. Start from [`reports/hr-cmd-study-guide.md`](hr-cmd-study-guide.md) if the goal is the PDF rather than the archive.

**Credits.** This description uses data and documentation from the European Space Agency (ESA) mission *Gaia*, processed by the *Gaia* Data Processing and Analysis Consortium (DPAC). Cite the DR4 papers for the products you use, and follow the [Gaia citation guidelines](https://www.cosmos.esa.int/web/gaia-users/credits).

## Sources

- [Gaia DR4 content and inventory](https://www.cosmos.esa.int/web/gaia/dr4) — table list, row counts, volumes; inventory dated 14 September 2026.
- [Gaia DR4 documentation, release 1.0](https://gea.esac.esa.int/archive/documentation/GDR4/) — 30 November 2026. Mission and scanning law §1.1 and §1.3; processing overview §1.2.3; AGIS §4.1.2; consolidation §18.3; datamodel chapter 25.
- [DR4 papers](https://www.cosmos.esa.int/web/gaia/dr4-papers) — processing and performance-verification papers cited in the documentation by short name.
- [DR4 known issues](https://www.cosmos.esa.int/web/gaia/dr4-known-issues) — live list; entries used here are dated 2 December 2026.
- Gaia Collaboration et al. (2016b) for the spacecraft; Cropper et al. (2018) for RVS; Lindegren et al. (2026) for the parallax zero-point; Fabricius (2026) for the validation overview; de Bruijne et al. (2026) and arXiv:2612.02808 for archive and bulk-download access.
- [Mission science performance](https://www.cosmos.esa.int/web/gaia/science-performance) and the [FAQ](https://www.cosmos.esa.int/web/gaia/faqs) for the $106.5^\circ$ basic angle, the 106-CCD focal plane, and the $G \approx 20.7$ uncrowded completeness. Those pages describe the mission design; DR4’s time span is the 66 months above, not the five-year round number used in the older performance note.
