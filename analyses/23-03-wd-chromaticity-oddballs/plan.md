# 23-03-wd-chromaticity-oddballs

**Status:** exploration, not in the Gaia handbook. Follows `23-02-streak-wd-xp`.
All data fetched (XP finished 2026-12-27); features and review queue computed 2026-12-28.
Human review and `02_figures.py` still to do.

## Prompt

Sixty Symbols, *"A GREEN STAR is Discovered"* (YouTube `4Lo9LTOTZUA`), discussing
Hollands, Gänsicke, Tremblay & Koester (2026), *Any color you like: the diverse
chromaticities of white dwarfs* ([arXiv:2610.18966](https://arxiv.org/abs/2610.18966)).
Points from the video that this plan uses:

- Perceived color has two degrees of freedom: chromaticity $(x, y)$ on the CIE 1931
  diagram. Blackbodies trace the Planckian locus, which never enters the green region.
  Main-sequence stars sit close to it. Red giants sit slightly above it and M dwarfs
  slightly below, because molecular bands distort the spectrum.
- Cool white dwarfs have photospheres dense enough (up to $\sim1\,\mathrm{g\,cm^{-3}}$)
  that metal lines are **pressure-broadened** across hundreds of nm. One of the paper's
  objects is green: a very broad Na I absorption eats the orange part of the spectrum and
  Ca removes the blue and ultraviolet, which leaves a green peak. That star also shows Li
  and is thought to have accreted planetary crust material. Pink, yellow, cyan and purple
  white dwarfs exist too.
- In the 20 pc sample, most white dwarfs lie near the locus (median correlated color
  temperature $\approx6800$ K). Outliers are rare and nearby.

### What the paper says (read 2026-12-21)

- **The green star is WD J1330+6435** (WD J133001.17+643523.69; also called SDSS
  J1330+6435). It is a cool DZ with Li: published $(x, y)=(0.332, 0.404)$, CCT 5531 K,
  hex `#DDFFB8`, described in the paper as "chartreuse green". Broad Na I absorbs the
  orange and Ca absorbs the violet, so the flux peaks near 500 nm. The paper notes that
  its spectrum is noisy. It is the only *vivid* green star among the 36 DZs.
- **WD J0851+1543** is also green, but pale (between green and cyan). Its color comes
  from strong Ca II in the blue plus a steep red tail, not from Na. Other DZs come out
  yellow-green (WD J0744+4649, `#F6FFA3`) or white (WD J1330+3029, `#FFFEFF`, despite
  strong metal lines).
- **WD J2356−2054 is vivid blue, not green** (`#70B4FF`, no CCT). It is the most
  extreme Na-dominated DZ known, so that sodium pushes it past green into blue. The
  paper calls it "a more extreme version of WD J1330+6435" and expects a continuous
  range of green, cyan and blue DZs between the two. That range is what this analysis
  looks for. (This plan first listed it as "WD J2356−209", a green-type control. Both
  points were wrong.)
- **Cyan:** white dwarfs that are faint in the infrared. Collision-induced absorption
  by H$_2$–He removes the red, for example WD J0039+3035 and WD J1403+4533.
- **Pink and purple:** DQ white dwarfs lie *below* the locus because C$_2$ Swan bands
  remove the green. WD J1011+2845 (LHS 2229) is deep salmon pink, "likely the reddest
  star known in terms of perceived color". WD J1333+0016 is the pink star furthest
  from the locus.
- **20 pc sample** (paper Table 6, 151 stars with spectral types): median CCT
  $\approx6800$ K. On average, white dwarfs are white.

### $D_{uv}$ of the published colors

Computed from the paper's $(x, y)$ against the Krystek (1985) Planckian locus; positive
values lie above the locus, toward green:

| Set | $D_{uv}$ |
| --- | --- |
| 20 pc sample, median (2.5–97.5%) | $+0.0014$ ($-0.0054$ to $+0.0045$) |
| 20 pc sample, max / min | $+0.0130$ / $-0.0325$ |
| WD J1330+6435 (green) | $+0.0292$, the highest of all 238 |
| WD J0744+4649 (yellow-green) | $+0.0257$ |
| WD J0851+1543 (pale green) | $+0.0091$, within the 20 pc range |
| Pinkest DQ (WD J1333+0016) | $-0.0382$ |

$D_{uv}$ alone therefore finds *vivid* green stars, but not pale ones such as
WD J0851+1543. Those need the blackbody-residual and line-tag features as well.

## Gap

The 23-01 and 23-02 analyses looked at white dwarfs only as a failure mode of GSP-Phot.
Nothing in the repo asks which white dwarfs have spectra that are far from any
blackbody. These are the objects that are scientifically interesting (pollution by
planetary debris, carbon, magnetism) and the ones worth spectral follow-up.

## Why XP can see this

Gaia XP has very low resolution ($R\sim30$–$100$), so it is blind to ordinary narrow
lines. Pressure-broadened Na I, the Ca II H&K wings and C$_2$ Swan bands in cool white
dwarfs are 50–300 nm wide, which XP resolves. XP also covers 336–1020 nm, which
contains the visual band (380–780 nm), so chromaticity can be computed directly from the
XP sampled spectrum. **Assumption to test:** DR4 XP calibration is good enough below
400 nm and at $G\gtrsim18$. 23-02's calibration check is a prerequisite.

## Baseline

Classify by CMD position alone ($M_G$, BP−RP), as 23-01 did. Under the baseline, every
white dwarf near the cooling track looks the same.

## Second view

From each XP sampled spectrum, compute three things that do not depend on CMD position:

1. **Chromaticity.** Fold the spectrum through the CIE 1931 2° color-matching
   functions to get $(x, y)$, then convert to CIE 1960 $(u, v)$. Report the correlated
   color temperature (CCT) and $D_{uv}$, the signed distance from the Planckian locus.
   Positive $D_{uv}$ (above the locus) means green; negative means pink or purple.
   This reproduces the diagram from the video.
2. **Blackbody residual.** Fit a scaled blackbody to the 400–950 nm range, weighted by
   the XP covariance. Record:
   - $\chi^2_\nu$;
   - the integrated fractional flux deficit;
   - the widest contiguous deficit: the width (nm) and depth of the longest run with
     residual $<-3\sigma$, which measures how broad the line is;
   - the deficit's central wavelength, tagged against Na D 589, Ca II 393/397,
     Ca I 423, C$_2$ 470/516/563, Mg I 517 and H$\alpha$ 656 / H$\beta$ 486.
3. **Coefficient-space anomaly.** Normalize the BP/RP coefficients by flux. Fit PCA on
   the white-dwarf set and use the reconstruction error as the anomaly score, plus an
   isolation-forest score as a cross-check. This stays model-free and catches shapes
   that items 1–2 do not describe.

A blackbody is a crude reference for DA/DB stars, whose Balmer and He lines and
Balmer jump produce real residuals. Calibrate the residual thresholds on the bulk of
the population (median and spread at each CCT), not in absolute terms.

## Data

Use a **complete volume selection**, not a sky-cluster draw. Green-class objects number
about one in the 20 pc sample, so a 1% footprint would hold none.

- Universe: `gaiadr4.gaia_source` with $\varpi>10$ mas (100 pc),
  $\varpi/\sigma_\varpi\geq10$, and the white-dwarf region $M_G>10$, BP−RP $<1.5$
  (wider than 23-01's cut of 1.0, because cool DZ/DQ stars are redder). DR4 has no
  `has_xp_continuous`. XP availability is whatever DataLink returns.
  - **Fetched (blue slice):** 70,670 rows, about 5× the $10^4$ expected. Most are a
    faint ($G\approx19.5$–21) spurious-parallax plume at $M_G$ 17–26, with high RUWE
    and multi-peak IPD.
  - **Red slice added (2026-12-22):** the box BP−RP < 1.5 excluded the green star
    WD J1330+6435 (BP−RP 1.55), WD J2356−2054 (1.94) and WD J1011+2845 (1.71). Na and
    C$_2$ make these stars red in BP−RP. The volume now also includes
    $1.5\le$ BP−RP $<2.5$ with $10+3(\mathrm{BP-RP}-1)<M_G<18$, which keeps M dwarfs
    out. This adds 41,076 rows, for 111,746 in total.
  - **XP cut** (chosen from the CMD): RUWE < 1.4, `ipd_frac_multi_peak` ≤ 2,
    $M_G<18$. It keeps **19,900** stars (17,190 blue, 2,710 red) and **173 of the 181**
    reference stars in the volume, including all 8 must-recover stars. Of the 8 lost,
    4 have no RUWE in DR4 (among them van Maanen 2), and 2 are binaries with high RUWE.
    Admitting stars with no RUWE is an open question. The XP stage fetches all 222
    matched reference stars whatever their cut.
  - **No C\* cut:** the DR3 C\* correction (Riello+21) is offset in DR4. Clean, bright
    white dwarfs sit at C\*/σ ≈ +3, and a 3σ cut would keep only 29 of 172 reference
    stars. C\* stays a review flag.
  - ADQL notes: the archive evaluates `LOG10(parallax)` before the parallax cut (the job
    errors on zero or negative parallax), so the $M_G$ cut is written as
    `parallax > POWER(10, (20 - G)/5)`. Jobs are capped at 50,000 rows and abort
    whole-sky aggregates, so the fetch splits level-0 HEALPix pixels into children on
    failure.
- Reference set: `scripts/hollands26_chromaticity.csv`, transcribed from paper Tables
  3–6. It has 238 rows: 15 IR-faint, 36 DQ, 36 DZ and the 151-star 20 pc sample, each
  with published $(x, y)$, CCT and hex color. The WD J names are positions at epoch
  2000; matching at epoch 2016 recovered only 28 stars, while epoch 2000 gave a median
  separation of 0.05″. Cross-matched to DR4 at ≤1″ after moving DR4 positions to 2000
  (90″ cones for high proper-motion stars): **224/238 matched** (DQ 36/36, DZ 34/36,
  IR-faint 14/15, 20 pc 140/151). Two stars appear in two
  tables, so 222 are unique; 221 of those have XP spectra.
- XP coefficients: `gaia_common.datalink.fetch_mean_spectra_xp` (the 23-02 batch
  cache), run on the compute host.
- Sampled spectra and chromaticity: GaiaXPy (`uv sync --group xp`) plus the CIE CMFs
  (vendored CSV, citing the CIE source).
- Review aids only, never used as selection inputs: O'Brien+2024, Vincent+2024 and
  García-Zamora+2023 classifications and VSX (VizieR), plus whether an SDSS DR18 spectrum
  exists (epoch-propagated positional match). DESI and LAMOST are not checked yet.

Scripts:

| Script | Job |
| --- | --- |
| `00_fetch_wd100.py` | Volume query plus XP coefficients → cache |
| `01_features.py` | Sampled spectra, chromaticity, blackbody residual, PCA/IF → `features.parquet` |
| `02_figures.py` | Figures (list below) + `img/summary.json` |
| `03_review_queue.py` | Ranked candidates → `data/review_queue.csv` + contact sheets |
| `04_error_budget.py` | Per-candidate errors and metal-line test → `data/error_budget.csv` + `img/error_sheet_*` |

Figures:

- the CIE diagram with the locus and all white dwarfs;
- $D_{uv}$ against CCT;
- deficit width against CCT, colored by the line tag;
- positive controls highlighted on each plot;
- contact sheets of candidate spectra.

## Hygiene cuts (stated before looking)

Faint XP spectra develop wiggles in the basis functions that look like absorption
features. 23-01 found that faint white dwarfs attract junk solutions. Apply these cuts:

- `bp_n_measurements` and `rp_n_measurements` $\geq15$;
- `bp_relative_shrinking`/`rp_relative_shrinking` and $\chi^2$ inside the population's
  99th percentile;
- corrected BP/RP flux excess (Riello+21) $|C^*|<3\sigma$, computed from the G, BP
  and RP fluxes because DR4 has no `phot_bp_rp_excess_factor`;
- RUWE $<1.4$;
- `ipd_frac_multi_peak` $\leq2$;
- no neighbor brighter than $G+3$ within 3″.

Report candidates that fail hygiene in a separate list. Do not drop them silently.

## Positive controls

The 224 matched stars from the Hollands+26 reference set replace the hand-picked
list. They are used in two ways:

- **Calibration (the 20 pc sample, 140 matched):** compare XP-derived $(x, y)$ with the
  published values, star by star. Being spectral types from spectra, these are also
  the truth labels for DA/DC/DZ/DQ.
- **Recovery (DZ, DQ, IR-faint):** these must land in the anomaly ranking.
  - Must recover: WD J1330+6435 (green), WD J2356−2054 (blue, extreme Na),
    WD J0744+4649 (yellow-green), WD J1011+2845 and WD J1333+0016 (pink DQs),
    WD J0039+3035 and WD J1403+4533 (cyan).
  - Should recover: WD J0851+1543 (pale green, Ca II).

Further Li/Na DZs from outside the paper, as cross-checks: WD J1644−0449 = Gaia DR2
4353607450860305024 (Kaiser+21, [2012.12900](https://arxiv.org/abs/2012.12900));
WD J2317+1830, WD J1824+1213 (also in the paper) and LHS 2534 (Hollands+21,
[2101.01225](https://arxiv.org/abs/2101.01225); Kaiser+24,
[2412.01878](https://arxiv.org/abs/2412.01878)).

Most DZ, DQ and IR-faint reference stars lie beyond 100 pc. They are fetched by
source_id and plotted, but they do not count in the volume statistics.

## Reading (stated before the full fetch)

- **XP chromaticity agrees with the published values:** support if, for the matched
  20 pc stars with XP, the median $|\Delta D_{uv}|$ (XP minus published) is $<0.003$
  and XP CCT correlates with the published CCT at $r\geq0.9$. The 20 pc spread
  ($\pm0.005$) is the scale to beat. If XP fails, the blue end is suspect: stop and fix
  calibration before ranking anything.
- **The population is white:** support if the hygiene-passing volume has a median CCT
  within ±1500 K of 6800 K and a median $|D_{uv}|<0.005$.
- **XP sees the green star:** support if WD J1330+6435 (if it has XP) has an XP
  $D_{uv}>+0.015$, above every 20 pc star, and a Na-tagged deficit at least 100 nm wide
  centerd within 30 nm of 589 nm. The paper calls its spectrum noisy, so report its XP
  S/N with the result.
- **XP recovers the peculiar types:** support if at least 5 of the 7 must-recover stars
  that have XP rank in the top 2% of the anomaly score, and the DQs have
  $D_{uv}<-0.02$.
- **There is a new green star in the volume:** support if any hygiene-passing source
  not in the reference set has $D_{uv}>+0.015$. If none does, report the maximum
  $D_{uv}$ and which object it is. That is the honest result. A pale green like
  WD J0851+1543 ($+0.009$) would not pass this cut. Such stars come through the review
  queue instead.
- **Wide-line candidates are not noise:** support if the deficit width of the top 50
  candidates does not correlate with $G$ (|Spearman ρ| < 0.3). A strong
  correlation means the ranking is picking up faint-source wiggles. That is 23-02's
  "noise attractor" result, and the queue would then need a magnitude-stratified rank.

## Results (2026-12-28, `01_features.py`)

XP spectra: 18,849, of which 18,801 belong to the 19,900 volume stars passing the XP cut.
Verdicts below apply the criteria above, unchanged, to the first run (all S/N ranked together).

| Reading | Result | Verdict |
| --- | --- | --- |
| XP agrees with published colors | 137 stars within 20 pc: median $\lvert\Delta D_{uv}\rvert$ 0.0005; CCT $r=0.98$ | support |
| Population is white | median CCT 6235 K; median $\lvert D_{uv}\rvert$ 0.0019 | support |
| XP sees the green star | WD J1330+6435: $D_{uv}=-0.004$ (published $+0.029$), no wide Na deficit, S/N 1.7 | cut |
| Peculiar types recovered | 3 of 7 in the top 2%, one of them at S/N 1.6. Both pink DQs have $D_{uv}<-0.02$ | cut |
| New green star in the volume | 841 stars above $+0.015$, but 826 have S/N < 5 | not established |
| Wide-line candidates are not noise | top 50: median S/N 0.7, Spearman $\rho=-0.69$ with $G$ | cut |

**S/N tiers, added after seeing these results (not pre-registered).** Tier A is S/N ≥ 10
(10,503 stars, the ranked list), tier B is 5–10 (3,626, listed separately), and tier C is
< 5 (4,198, not ranked). The PCA is fitted on tier A, and percentiles are taken within a tier.

- The tier A top 50 now has median S/N 23 and $G$ 17.8. $\rho$ is still $-0.60$, so the
  original criterion still fails (see *Dip width redefined*).
- Of the 7 DZ reference stars in tier A, 5 rank in the top 2%; of the 24 DQs, 8 do.
- WD J1330+6435, WD J2356−2054 and WD J0039+3035 are in tier C. XP cannot test them, so this
  search is not sensitive to green stars that faint.
- A percentile cannot exceed $100(1-1/n)$ in a CCT bin of $n$ stars. Below 4000 K in tier A
  that is 98.4, which hides WD J1011+2845 and WD J1333+0016 from a global top-2% cut. The
  queue must take the top $k$ per CCT bin.

**Tier A stars with $D_{uv}>+0.015$ (three):**

- Gaia DR4 568089105130012800: $D_{uv}=+0.023$, $G=19.0$, S/N 11, deficit tagged Ca I.
  Its XP flux drops steeply below 450 nm, as in the known DZ WD J0916+2540, so it is a
  plausible Ca-rich DZ. There is no clear Na deficit, and the spectrum is wiggly at this
  S/N. Not in the paper's tables, but **not new**: Vincent et al. (2024) classify it as DZ
  from Gaia XP (probability 0.95). No spectroscopic type found. Best lead.
- Gaia DR4 2273583445431091584: $D_{uv}=+0.016$, S/N 39, but $M_G=12.3$ at BP−RP 1.71, well
  above the white-dwarf sequence. Its XP flux is flat in the blue and rises in bands to the
  red, which suggests a white dwarf + M dwarf pair, not a green star.
- WD J2253−0646: in the paper, described as yellow.

**Dip width redefined (2026-12-28, after the results above).** A dip is now a run where the
smoothed fractional residual is below −5%, detected at 5σ, instead of a run below −3σ. Its
width is the equivalent width divided by the maximum depth.

- Noise test: 95 bright stars with strong dips, degraded to lower S/N. Where the same dip was
  recovered, the median width ratio is 0.92 at S/N 25 and 0.77 at S/N 12. The old definition
  gave 0.57 and 0.24. At S/N 12 only 33% of these dips were recovered, so faint stars with
  dips are still missed.
- Over all 3,003 detected tier A dips, width and $G$ are uncorrelated ($\rho=0.02$). In the
  tier A top 50, $\rho=-0.67$, so the original criterion still fails as written. The strongest
  dips in that list belong to bright white dwarf + M dwarf pairs.
- Line tags are the nearest label, not identifications. Dips wider than 40 nm no longer get a
  Balmer tag, because blended C$_2$ bands were being tagged H$\beta$.
- Stars past 15,000 K no longer get a $D_{uv}$ percentile; there it measures distance from
  the end of the locus.

**Review queue** (`03_review_queue.py`): 50 tier A and 15 tier B stars, in
`data/review_queue.csv` with sheets in `img/review_sheet_*.png`.

- 37 likely white dwarf + M dwarf pairs are set aside in `data/review_wd_mdwarf.csv` (rule
  added after the first queue, where they took about 10 slots).
- 42 of the 65 have no spectroscopic type in the tables checked (O'Brien+2024 40 pc sample,
  Hollands+2026). That does not make them new. DESI, LAMOST and SIMBAD were not checked
  (SIMBAD was down), and most have a machine prediction from Gaia XP.
- Independent check: the queue picked Gaia DR4 2208124536065383424 for apparent Balmer
  emission. It is NSV 25966, listed in VSX as a nova-like variable.

`hyg_fit` treats low `bp/rp_relative_shrinking` as bad. In these data it falls with S/N
($\rho=0.92$ for BP), which supports that reading.

## Error budget per candidate (2026-12-28, `04_error_budget.py`)

**How the spectra were corrected.** DPAC corrects each transit for background, CCD response,
line spread and dispersion, then combines transits into one mean spectrum stored as 51 BP and
55 RP coefficients (De Angeli et al. 2026, arXiv:2612.18888). GaiaXPy adds a non-linearity
correction and converts the coefficients to flux and wavelength (Montegriffo et al. 2026,
arXiv:2612.03817). What that means here:

- Wiggles are expected: coefficient noise becomes noise correlated over long wavelength ranges.
- `01_features.py` and `review_sheet_*` use GaiaXPy's default bases, which ring. The authors
  recommend the value-added bases for spectra and the smooth bases for faint featureless stars.
- For faint white dwarfs the residuals are 1.133 times the formal errors.
- No extinction correction is applied; stars are within 100 pc.

**Test.** Flux deficit at Ca, Mg and Na compared with spectroscopic DA/DB/DC stars of the same
red color (600-640 vs 780-900 nm). Errors: photon noise with full covariance, the spread
between four calibrations, and star-to-star scatter. *Metal-like* means at least 3 sigma in both
385-440 nm and Ca I, with Ca I deeper than the C$_2$ bands. The rule was chosen on labeled stars.

- Labeled stars: 16 of 108 polluted stars pass, 5 of 761 ordinary stars pass. Most polluted
  white dwarfs have lines too weak for XP, so **a non-detection does not rule metals out**.
- Scatter of z for ordinary stars is 0.6-0.9, so errors are slightly too large on average.
- Changed after the first queue run: z for noisy stars was up to 3 times too large, because an
  ordinary star with the same noise scatters more. z is now divided by that scatter.
- Photon noise is the largest term for 50 of 65 stars.

| Result | Stars |
| --- | --- |
| metal-like | 9 |
| C$_2$-region deficit | 20 |
| broad blue deficit (infrared-faint or magnetic stars can do this) | 3 |
| no strong metal deficit | 6 |
| too noisy to tell | 20 |
| no comparison stars | 7 |

The 9 metal-like stars are 4 known DZs, 1 star with a published DC spectrum (A31,
5652718097353105664: a false alarm or missed metals) and 4 without a spectroscopic type:

| Star | Gaia DR4 | violet | Ca I | Mg | Na | Note |
| --- | --- | --- | --- | --- | --- | --- |
| A1 | 6852872246369917056 | 5.7 | 4.6 | 5.2 | 5.5 | all three metals; most specific pattern |
| A17 | 568089105130012800 | 8.8 | 8.3 | 1.6 | -0.6 | green lead; sharp edge near 450 nm |
| A22 | 503422703132016384 | 8.1 | 6.6 | 3.3 | -0.2 | smoother, like A31; weaker case |
| B7 | 3534053469454724224 | 3.8 | 4.3 | 0.7 | 0.9 | S/N 8; tentative |

**Limits.** XP cannot separate Ca from other violet absorbers, so these are candidates, not
identifications. Vincent et al. (2024) predict DZ for all four, from the same kind of data, so
that is not independent. Not tested: DZ model spectra, epoch spectra, and the BP/RP join near
640 nm, where some faint stars show a step (B3, B5, B6).

## Archive spectra (2027-01-02, `11_archive_spectra.py`)

For A1, A17, A22 and B7: ESO, SDSS DR18, DESI DR1 and LAMOST DR9, each with a control
position that returned data. Only A1 has spectra: ESO X-Shooter, programme 114.272S.001
(Rogers, Bonsor, Hawkins, Sanders, Blouin, Dunlap, Kao), observed October 2024, public
since October 2025. Its blue and visible arms show broad Na D, Mg and Ca absorption, as the
XP test indicated; the XP spike near 650 nm is absent. This is our reading of the plot, not
a specialist's, and no verdict is entered. No publication using these spectra was found or
ruled out. SIMBAD gives `DZ:` for A1, A22 and B7 and `D` for A17.

## Selecting candidates for spectral review

Goal: a short list a human can inspect, and that could support a follow-up proposal,
without merely rediscovering known objects.

1. **Score.** Rank by the strongest of three normalized signals, each expressed as
   a percentile within its CCT bin: $|D_{uv}|$, deficit width × depth, and PCA
   reconstruction error. Use the maximum rather than the sum so that a strong single
   signature (such as the green star) is not diluted.
2. **Stratify.** Use S/N tier A only, with tier B as a separate list (see Results). Take
   the top $k$ in each CCT bin, in each of 3 $G$ bins (<17, 17–18.5, >18.5) and in
   each line tag (Na, Ca, C$_2$, H, untagged). This keeps faint spectra from filling
   the queue and keeps rare kinds of anomaly visible.
3. **Label for novelty.** Mark each candidate as one of: *known peculiar* (already has
   a spectral type with Z/Q/H/P), *known ordinary* (typed DA/DB/DC, so a disagreement
   is interesting), or *untyped*. Also record whether an archival spectrum exists.
   - Review priority: untyped with no archival spectrum, then typed ordinary with a
     strong anomaly, then known peculiar (used as a check).
4. **Review packet**, one row per candidate:
   - the XP spectrum with its 1σ band and the blackbody fit;
   - the residual with the deficit marked and tagged;
   - a CIE inset;
   - a CMD inset;
   - hygiene flags;
   - the archival spectrum, if any, overplotted at XP resolution.

   Contact sheets hold 12 per page. The human verdict goes in `review_queue.csv`
   (`real` / `artifact` / `unsure` + note).
5. **Budget.** About 50 candidates in the first pass. After review, estimate precision
   (the fraction marked `real`) for each score bin and each $G$ bin, and use that to
   set thresholds before any larger run (for example, the 200 pc volume or DR4
   epoch spectra).

**Review guide** (`review.md`, written by `scripts/09_review_guide.py`): the order to work
through, what each verdict means, and a tally by tier, magnitude and score. No verdicts are
filled in yet. `img/expert_summary.pdf` (`scripts/10_expert_summary.py`) is a one-page version
for an outside specialist, covering the four untyped metal-like stars.

## Out of scope

- White-dwarf model-atmosphere fitting and abundances.
- Proposing telescope time.
- Resolved-disk rendering or limb darkening (part of the paper, not needed here).
- Handbook text (promote only if the readings support it).
- RVS spectra (white dwarfs are too faint).
