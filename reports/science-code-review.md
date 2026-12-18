# Science and code review: paper spine

Date: 2026-12-18. Scope: the research paper ([`writeups/paper/`](../writeups/paper/)), its four driving analyses (`01-poc-hr-diagram`, `02-02-cmd-selection-bias`, `03-volume-limited-cmd`, `19-02-parent-design-variance`), shared `gaia_common` code, and the build. The handbook and brief are checked only where they repeat paper claims.

Method: each paper claim was traced to its exporter and artefact. All four exporters were re-run against the local cache (`~/.cache/gaia-data-science`) with outputs redirected to scratch. Committed `img/` was not touched. Extra checks used cached rows only; no TAP fetches. Both PDFs were built in a scratch copy.

## TL;DR

1. **Paper Figures 2–3 and their numbers are stale** (blocking). 19-02 was last exported on the pre-migration parent ($N=219{,}086$, 0.178% sky), not the $1\%$ parent the paper names. Re-run on the current parent, the `source_id_window` plane fraction changes from $0.459$ to $0.296$, and the Hyades counts change from 0/0/1 to 1/0/1.
2. **"Luminous giants disappear first" is contradicted by our own table** (blocking: it is in the abstract). Under the strict stack, the share of stars kept falls steadily with $M_G$, from $0.58$–$0.61$ for $M_G<2.5$ to $0.18$ for $M_G>12$. Giants are kept *above* the overall rate ($0.50$). Only "faint dwarfs first" holds.
3. **The single-seed design experiment cannot support its claim.** Over 50 seeds, `source_id_window` plane fraction ranges from $0$ to $1$ (SD $0.25$), against $0.05$ for HEALPix pixel packs. That spread *is* the design-variance result, and the paper doesn't show it. The Hyades window is pure Poisson noise: 30 such stars in the whole parent, so about $0.98$ are expected per 40k draw.
4. **"Clears the spurious WD–MS bridge" is overstated.** `blended=false` *thins* the bridge; it does not clear it (see [`cmd_volume_blended.png`](../analyses/03-volume-limited-cmd/img/cmd_volume_blended.png)). Blended sources look astrometrically spurious, not just photometrically reddened: median RUWE $13$ vs $1.03$, median $\varpi/\sigma_\varpi$ $15$ vs $668$, and $65\%$ at $|b|<10^\circ$ vs $20\%$.
5. **The volume sample is mislabelled and not complete.** It is a full-sky complete fetch, not "HEALPix-targeted". It holds $273{,}042$ stars, about $82\%$ of GCNS's $331{,}312$ within $100\,\mathrm{pc}$, because BP/RP flux and colour-error floors remove faint red dwarfs. It also keeps $1{,}135$ stars at an unphysical $M_G>20$.
6. **The TV ≈ 0.85 headline is robust, but its comparator is mis-described.** The "$G<14$ magnitude-limited" histogram is $G<14$ *within a $\varpi/\sigma_\varpi\ge10$ parent*, and $14$ is a silent clip at the edge of the search grid, not an N-match. TV still stays between $0.76$ and $0.88$ for $G$ limits from 12 to 17, and the N-matched value is $0.83$. The number survives; the wording needs fixing.
7. **The root cause is process, not physics.** The $1\%$ migration (a 287-file commit) had no regeneration gate. Exploration outputs were promoted into the paper without re-running them. Literature validation (Valency) checked claim *shape* against prior work but never checked numbers against current artefacts.

## What went well

**Reproducibility is genuinely good where the pipeline was re-run**

- 01, 02-02 and 03 reproduce **bit-for-bit** from the cache: identical `export_meta.json` and identical PNG hashes.
- The curated paper figures are byte-identical to their `img/` sources.
- Query caches are keyed by a SHA of the ADQL ([`query_cache.py:25`](../common/python/gaia_common/query_cache.py)).
- Manifests record the ADQL, the sha256 and the counts. The volume manifest documents $320{,}548$ server rows $\to 273{,}042$ after the local colour cut.

**The two fetch paths agree**

- The field parent has $2{,}605$ stars with $\varpi>10$.
- The full-sky volume sample has exactly $2{,}605$ stars inside the $1\%$ pixel footprint.

**The jackknife is correct and independently validated**

- The delete-a-pixel formula at [`01_cmd_figures.py:29`](../analyses/01-poc-hr-diagram/scripts/01_cmd_figures.py) is the standard unequal-cluster jackknife.
- Scaling its SE ($0.0086$) to a 40k draw (about 258 of 7,864 pixels) predicts an SD of about $0.047$. The 50-seed HEALPix-pack SD measured here is $0.049$.

**The underlying contrast is real, and larger than stated**

- Design effects are $\mathrm{deff}\approx 360$ for plane fraction against about $2$ for RUWE > 1.4. The paper reports absolute SEs ($0.009$ vs $0.0002$), which understates the point.

**"Faint dwarfs disappear first" is verified**

- The keep fraction falls steadily with $M_G$ under strict cuts (Appendix B).

**Caption honesty habits are strong**

- "Not complete LFs", "offline resamples, not TAP fetches", "a bar at 1 is one star".
- This is the house style working as intended. (See process note P5 for where hedging stood in for fixing the figure.)

**Provenance was documented even where it wasn't enforced**

- [`valency-validation-spine.md`](valency-validation-spine.md) records the pre- and post-migration Ns side by side. The information needed to catch F1 and F7 existed.

**Builds are clean**

- `build-paper` and `build-brief` compile with no undefined references and two sub-8pt overfull boxes.

## Findings

Severity: **blocking** = wrong or stale claim in the paper or abstract; **should-fix** = misleading, fragile or a root-cause gap; **nit** = polish.

### Science

| ID | Severity | Finding | Evidence | Recommended fix |
| --- | --- | --- | --- | --- |
| F1 | blocking | 19-02 figures and numbers come from the pre-migration parent | [`summary.json`](../analyses/19-02-parent-design-variance/img/summary.json) `n_parent=219086`, last committed 2026-12-06, before the 2026-12-08 migration; re-run gives `n_parent=1220183`, window plane $0.296$ | **Resolved 2026-12-18:** re-exported on the current parent; figures re-copied; `results.tex` §2 rewritten |
| F2 | blocking | "luminous giants disappear first" is false on our data | `cut_stack_loss.csv`: `frac_kept_giants=0.58` vs overall $0.50$; Appendix B | **Resolved in paper 2026-12-18:** abstract and Results §3 now say faint stars go first and giants survive above average; keep fractions exported to 02-02 `export_meta.json`. Brief, handbook ch13 and conclusion fixed too; ch13 now notes giants thin with distance (99% kept within 2 kpc, 20% beyond 4 kpc) |
| F3 | blocking | The design experiment is single-seed, so its figure can't show design variance | 50 seeds: window plane range $0$–$1$ (SD $0.25$); pixel packs SD $0.049$; Hyades counts follow Poisson(about 1) in all designs (Appendix C) | **Resolved 2026-12-18:** Fig. 2 now shows 50-seed distributions of plane and RUWE>1.4 fractions; Hyades panel dropped (counts kept in `summary.json`) |
| F4 | should-fix | "Clears" the WD–MS bridge overstates; the mechanism is unexamined | Bridge visibly remains in the right panel; in a crude bridge box only $1{,}152/13{,}396$ are blended; blended RUWE and S/N point to spurious astrometry | **Resolved in paper 2026-12-18:** "thins, does not remove"; blended diagnostics in 03 `export_meta.json`; new Fig. 7. Brief and handbook ch23, ch33 and conclusion fixed too. Fidelity-cut comparison still open |
| F5 | should-fix | Volume sample caption says "HEALPix-targeted"; it is full-sky. "Before hygiene" N already includes a colour-error cut that removed 14.8% | [`results.tex:131`](../writeups/paper/results.tex); [`build_phase1_analyses.py:218`](../scripts/build_phase1_analyses.py); manifest $320{,}548\to273{,}042$ | **Resolved in paper 2026-12-18:** captions and Methods now say all-sky, list the cuts and the 320,548→273,042 colour cut, and give ~82% of GCNS (Smart et al. 2021) |
| F6 | should-fix | The volume sample keeps unphysical sources and the figure hides them | $1{,}135$ at $M_G>20$ (672 blended); `ylim=(-1,16)` hides $6{,}845$ stars without saying so | State the number of stars off-axis in the caption, or add a fidelity cut |
| F7 | should-fix | The "$G<14$ magnitude-limited" comparator is $G<14\ \cap\ \varpi/\sigma_\varpi\ge10\ \cap$ colour cut, and $G=14$ is a grid clip, not an N-match | [`01_volume_figures.py:20`](../analyses/03-volume-limited-cmd/scripts/01_volume_figures.py) grid ends at 14.0; target N was $273{,}042$, achieved $145{,}648$ | **Resolved in paper 2026-12-18:** described as $G<14$ cut of the parallax-limited parent; TV range 0.76–0.88 over $G_\text{lim}$ 12–17 now exported by 03. `_pick_g_lim` clip (C4) still open |
| F8 | should-fix | The design-variance claim is reported as absolute SEs, which confounds it with binomial variance at $p\approx0.5$ | SRS SEs are $0.00045$ / $0.00015$ → deff about $360$ vs $2$ | **Resolved in paper 2026-12-18:** design effects (≈360 / ≈2) and effective sample sizes (≈3,400 / ≈580,000) now exported by 01 and reported, with Kish (1965) |
| F9 | should-fix | The handbook conclusion quotes pre-migration binary cross-tab numbers | [`conclusion.tex`](../writeups/handbook/conclusion.tex): $190{,}048$ common / $1{,}528$ overlap; the brief and Valency spine say $1{,}130{,}541$ / $13{,}619$ | **Resolved 2026-12-18:** conclusion, ch21, ch22 and figure map regenerated from 04/05 export metas; 05 now exports the cross-tab (orphan `phot_ruwe_crosstab.json` removed). Overlap is at chance level (13,619 vs ≈12,500 expected), so "confirming" the q picture was softened |
| F10 | should-fix | The paper's reference list (4 entries) misses the works its claims lean on | No GCNS, no spurious-parallax/fidelity work, no survey-sampling reference | **Resolved in paper 2026-12-18:** added GCNS, the DR4 release paper, Kish (1965) and Rybizki et al. (2022), with the ESA/DPAC acknowledgement. Fabricius (2026) optional |
| F11 | nit | "Inverts the luminosity function" is earned only qualitatively | Mode $M_G$: volume $10.5$, field $4.5$, $G<14$ $3.5$ | **Resolved in paper 2026-12-18:** heading now "Volume and flux limits select different stars"; peaks quoted ($M_G\approx$ 10–11 vs ≈ 4) |

### Code

| ID | Severity | Finding | Evidence | Recommended fix |
| --- | --- | --- | --- | --- |
| C1 | should-fix | No provenance gate: export metas don't record which parent they used, and paper figures are hand-copied | `export_meta.json` lacks the parent sha256 / `n_pixels`; there is no check in [`build_paper.py`](../common/python/gaia_common/build_paper.py) | Write `parent_sha256` + `n_pixels` into every export meta. Have `build-paper`/`build-brief` fail if a curated figure's hash or source meta disagrees with the current parent manifest |
| C2 | should-fix | No test suite | No `test_*.py`; no pytest in the [`pyproject.toml`](../common/python/pyproject.toml) files | Minimal `pytest` covering `absolute_g_magnitude`, the `pixel_clause` ↔ `source_id_to_healpix` round-trip, the jackknife on a synthetic cluster sample with known deff, `colour_uncertainty_mag` |
| C3 | should-fix | The 19-02 verdict rule is tautological | [`explore_figures.py:144`](../analyses/19-02-parent-design-variance/scripts/explore_figures.py): `latitude_strata` forces plane $=0.25$, so `plane_spread>0.05` always holds; `hyades_spread>=1` happens about half the time by Poisson | **Resolved for 19-02:** verdict now needs plane-fraction deff > 4 for a non-engineered design. Other `19-*` verdict rules still need the same audit |
| C4 | should-fix | `_pick_g_lim` clips silently at the grid edge | [`01_volume_figures.py:23`](../analyses/03-volume-limited-cmd/scripts/01_volume_figures.py) | Pick by quantile (`np.sort(G)[N-1]`), or warn and record `n_target` vs `n_achieved` in the meta |
| C5 | should-fix | If the count probe fails, a made-up `n_total` sets the inclusion probability | [`query_cache.py:448`](../common/python/gaia_common/query_cache.py) `max(target_n*200, 1e6)` | Raise, or record `p_is_fallback=true` and have the design-weighted analyses (`21-05`) refuse such inputs |
| C6 | nit | Two writers for one figure | `cmd_volume_vs_poc.png` written by [`build_phase1_analyses.py:275`](../scripts/build_phase1_analyses.py) (dpi 150) and the analysis exporter (dpi 160); last writer wins | One owner per figure: fetch scripts fetch, exporters plot |
| C7 | nit | 02-02 region keep-fractions are normalised to *baseline*, so "loose" shows values > 1 ($1.23$ for red dwarfs) | `cut_stack_loss.csv` | Normalise to loose, matching the paper's "% of loose" wording, and export it as a figure |
| C8 | nit | Video-stills work is uncommitted alongside path changes | `git status` | Commit separately from any review-driven fixes |

## Process review

**What worked**

- One parent footprint, fixed seed, and documented HEALPix/`source_id` mapping. This is what made the bit-for-bit re-runs and the footprint cross-check possible.
- Writing honesty into the style guides (claim↔figure alignment, the "not complete LF" language). Reviewers can see *what is being claimed* from the TeX alone.
- Using Valency for a literature pass on every claim, with tags (`historic_confirm`, `selection_artifact`, …) instead of free text.
- The analysis/writeup split: exporters regenerate figures, and TeX only quotes them.

**What to improve**

- P1. **Migrations need a regeneration gate.** The $1\%$ migration updated the Ns in prose (the Valency spine shows this) but did not re-run every exporter that reads the parent. F1 and F9 are both this bug. A `make all-exports` that checks each figure's provenance hash (C1) would have caught both.
- P2. **Promotion from exploration to paper needs a re-run.** 19-02's own [`plan.md`](../analyses/19-02-parent-design-variance/plan.md) says "exploration — not in the Gaia handbook". It went into the paper as-is. Add a promotion checklist: re-run on the current parent, run multiple seeds, check that the verdict rule isn't tautological, add literature anchors.
- P3. **Literature validation is not number validation.** Valency checks were the right tool for "is this claim shape known?" They cannot catch a stale N or a sign error (F2). Pair each claim with a check that compares numbers against `export_meta` (Appendix A is a first cut).
- P4. **Commit granularity.** Five commits touch more than 140 files, including the 287-file migration and the 204-file paper. That makes it hard to bisect when a number changed. Commit the migration, the re-export and the prose separately.
- P5. **Hedging is not a substitute for a better figure.** The Hyades panel caption spends about 40 words explaining why a 0/0/1 bar chart doesn't mean what it looks like. When a caption has to defend a figure, change the figure.
- P6. **Breadth vs depth.** There are 55 modules, and the paper rests on four. One of those four (19-02) was single-seed. Spending one exploration's effort on multi-seed robustness for the paper spine would have bought more credibility than the next new module.
- P7. **Single-seed exploratory verdicts.** The `support`/`cut` verdict pattern should require across-seed evidence. Otherwise it records luck as a finding (C3).

## Recommended next actions (priority order)

1. ~~Re-export 19-02 on the current parent with ≥ 50 seeds~~ — done 2026-12-18 (F1, F3, C3).
2. Fix the abstract, results, conclusion and brief wording:
   - giants (F2)
   - bridge "thins" (F4)
   - full-sky, ~82%-complete volume sample (F5)
   - S/N-floored comparator (F7)
   - mode shift (F11)
3. Report design effects instead of raw SEs. Add the missing references (F8, F10).
4. Add provenance hashes to export metas, and a build-time check against the curated figures (C1). Then regenerate the handbook conclusion numbers (F9).
5. Add a minimal pytest suite (C2). Fix `_pick_g_lim` and the `n_total` fallback (C4, C5).
6. Optional science upgrade: add a fidelity-style astrometric cut to the volume sample and compare it with `blended` (F4, F6).

## Appendix A: claim ledger (paper)

| Claim (location) | Source | Status |
| --- | --- | --- |
| Parent $n_\text{pix}=7{,}864$, $p\approx1\%$, $N=1{,}220{,}183$ (abstract, methods, results §1) | 01 `export_meta.json` | verified (re-run identical) |
| Plane fraction $0.454\pm0.009$; RUWE>1.4 $0.0265\pm0.0002$ (results §2) | 01 jackknife | verified; framing should use deff (F8) |
| Equal-N design draws resample "that parent" (methods, results §2) | 19-02 `summary.json` | **stale**: drawn from a 219,086 parent (F1) |
| Hyades window counts 0/0/1 (results §2, Fig. 2) | 19-02 | **stale** (now 1/0/1) and uninformative (F3) |
| loose $1{,}261{,}049$ → strict $609{,}149$, $51.7\%$ removed (results §3) | 02-02 `export_meta.json` | verified |
| Faint dwarfs disappear first (results §3) | `cut_stack_loss.csv`, Appendix B | verified |
| Luminous giants disappear first (abstract, results §3) | same | **contradicted** (F2) |
| Volume $N=273{,}042$, $d<100\,\mathrm{pc}$ (results §4) | 03 manifest | number verified; "HEALPix-targeted" **mis-stated**; completeness unstated (F5) |
| $G<14$ $N=145{,}648$; S/N≥50 $N=252{,}730$ (results §4) | 03 `export_meta.json` | verified; comparator mis-described (F7) |
| TV ≈ 0.85 (abstract, results §4) | 03 `export_meta.json` | verified ($0.8456$); robust ($0.76$–$0.88$) |
| Blended removes $7{,}888$ ($2.9\%$) → $265{,}154$ | 03 `export_meta.json` | verified |
| Blended "clears a spurious WD–MS bridge" | `cmd_volume_blended.png` (not in paper) | **overstated**; no paper figure (F4) |
| Volume "inverts" the $M_G$ distribution | modes $10.5$ vs $3.5$ | supported qualitatively (F11) |

The same TV, blended and giants claims are repeated in [`brief/main.tex`](../writeups/brief/main.tex) (lines 78–83), [`ch23_volume_bias.tex`](../writeups/handbook/ch23_volume_bias.tex) and [`conclusion.tex`](../writeups/handbook/conclusion.tex). Fix them together.

## Appendix B: strict-stack keep fraction by $M_G$ (relative to baseline)

| $M_G$ bin | ≤ 0 | 0–2.5 | 2.5–4 | 4–6 | 6–8 | 8–10 | 10–12 | > 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| kept | 0.58 | 0.61 | 0.57 | 0.51 | 0.47 | 0.39 | 0.23 | 0.18 |

Overall keep fraction: $0.50$. Giants region ($M_G<2.5$, $\text{BP}-\text{RP}>0.8$): $0.58$.

## Appendix C: 50-seed 19-02 re-run on the current parent

Now produced by the committed exporter ([`explore_figures.py`](../analyses/19-02-parent-design-variance/scripts/explore_figures.py)); see its `summary.json`.

| Design | Plane fraction mean | SD | Range | Hyades-like mean |
| --- | --- | --- | --- | --- |
| HEALPix pixel packs | 0.450 | 0.049 | 0.32–0.55 | 1.08 |
| `source_id` window | 0.472 | 0.251 | 0.00–1.00 | 0.86 |
| $\vert b\vert$ strata | 0.250 | 0 (by construction) | — | 1.12 |

Notes:

- The parent holds 30 Hyades-like stars, so the expected count per 40k draw is $\approx0.98$.
- Other checks used throwaway scripts (`rerun.py`, `checks.py`) against the cache; they are not committed.
- The WD–MS "bridge box" in F4 is a crude linear box ($0.3<\text{BP}-\text{RP}<2.0$, $2.5c+10.5<M_G<3c+12.5$), used only for a rough fraction.
