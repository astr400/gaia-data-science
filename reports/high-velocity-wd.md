# High-velocity white dwarfs in the local cache

Search date: 2027-01-01. Data: Gaia DR4 samples already cached under `{GAIA_DS_CACHE_ROOT}`; no new Gaia archive queries. SIMBAD was queried on 2027-01-02.

## Summary

- **54 candidates** have tangential velocity $v_\mathrm{tan} > 200\,\mathrm{km\,s^{-1}}$, which is 0.26% of the 20,762 white dwarfs passing quality cuts (median $34\,\mathrm{km\,s^{-1}}$). The threshold is a choice made for this search.
- **37 of the 54** appear in at least one of four published halo or high-velocity lists; **17** appear in none.
- The fastest, `855361055035055104`, reaches $488\,\mathrm{km\,s^{-1}}$ at 58 pc and is listed as DQ8.
- **SIMBAD has 53 of the 54.** It adds radial velocities for three, and its references show that 3 of the 17 "unlisted" objects were already discussed as halo stars or candidates.

## Method

$$
v_\mathrm{tan} = 4.74047\,\frac{\sqrt{\mu_{\alpha*}^2 + \mu_\delta^2}}{\varpi}\ \mathrm{km\,s^{-1}}
$$

with proper motion in $\mathrm{mas\,yr^{-1}}$ and parallax $\varpi$ in mas.

- **Selection:** $M_G > 9.63 + 3.25\,(\text{BP}-\text{RP})$, $M_G < 18$, $\text{BP}-\text{RP} < 2.5$.
- **Quality:** parallax S/N $\geq 10$, RUWE $< 1.4$, `ipd_frac_multi_peak` $\leq 2$ (a missing IPD value passes; a missing RUWE does not).
- **Input:** every cached Parquet table with the needed columns, de-duplicated by `source_id`.

| Step | Objects |
| --- | --- |
| Unique sources in the white dwarf region | 70,722 |
| Parallax S/N $\geq 10$ | 70,531 |
| Passing quality cuts | 20,762 |
| $v_\mathrm{tan} > 100\,\mathrm{km\,s^{-1}}$ | 875 |
| $v_\mathrm{tan} > 150\,\mathrm{km\,s^{-1}}$ | 158 |
| $v_\mathrm{tan} > 200\,\mathrm{km\,s^{-1}}$ | 54 |
| $v_\mathrm{tan} > 300\,\mathrm{km\,s^{-1}}$ | 18 |
| $v_\mathrm{tan} > 500\,\mathrm{km\,s^{-1}}$ | 0 |

![Histogram of tangential velocity for 20,762 white dwarfs, with 54 above 200 km/s](../analyses/23-03-wd-chromaticity-oddballs/img/high_vt_wd_hist.png)

## Findings

- **Mostly cool:** median $\text{BP}-\text{RP}$ is 1.38.
- **Solar motion:** 52 of 54 stay above $200\,\mathrm{km\,s^{-1}}$ after removing the Sun's peculiar motion, $(U, V, W) = (11.1, 12.24, 7.25)\,\mathrm{km\,s^{-1}}$.
- **Nearby:** 51 of 54 lie within 100 pc.
- **Data products:** 51 have cached XP spectra (not yet examined). Two have BP/RP flux excess $|C^*| > 5\sigma$.

![Color-magnitude diagram with the 54 candidates marked by published-list status](../analyses/23-03-wd-chromaticity-oddballs/img/high_vt_wd_cmd.png)

## Comparison with published lists

Matched against tables in each paper's arXiv source, by `source_id` or sky position.

| Key | List | Matches |
| --- | --- | --- |
| K | [Kilic et al. 2019](https://arxiv.org/abs/1810.03536), DR2 halo white dwarfs | 29 |
| T | [Torres et al. 2021](https://arxiv.org/abs/2101.03341), halo candidates within 100 pc | 23 |
| D | [arXiv:2007.05153](https://arxiv.org/abs/2007.05153), high-velocity and halo candidates | 18 |
| I | [Igoshev et al. 2023](https://arxiv.org/abs/2209.09915), DR3 hypervelocity and hyper-runaway candidates | 4 |
| O | O'Brien et al. 2024, cached 40 pc table (spectral types only) | 8 |

See the reference review below before treating any unlisted object as new or unstudied.

![Tangential velocity against distance for the 54 candidates](../analyses/23-03-wd-chromaticity-oddballs/img/high_vt_wd_distance.png)

## SIMBAD check

Queried through the Harvard mirror by Gaia DR3 `source_id`; all 53 matches have the same ID as in DR4. `3976098620318789888` was not found, by ID or by position.

| SIMBAD status of the 17 unlisted | Count |
| --- | --- |
| White dwarf, type DA | 4 |
| White dwarf, type DC | 3 |
| White dwarf candidate, no type | 9 |
| Not found | 1 |

- **Already published:** `4731177819694416000` is WD J0351-564; its SIMBAD name and references tie it to Oppenheimer, Hambly & Digby 2001 (`2001Sci...292..698O`), a halo white dwarf survey not among the lists above.
- **Possible pair:** `137174319063641216` is LSR J0254+3419A, catalogued with a companion, B.

| Object | $v_\mathrm{tan}$ | SIMBAD radial velocity | SIMBAD quality |
| --- | --- | --- | --- |
| LP 93-21 (`855361055035055104`, DQ8) | 488 | +306 | C |
| LAWD 56 (`1161215296909017728`, DA) | 332 | $-107$ | A |
| `4484289866726156160` (DZ) | 210 | $-140$ | B |

[Kawka et al. 2020](https://arxiv.org/abs/1910.13053) argue LP 93-21 is a merger product on a highly retrograde halo orbit; earlier work had proposed an unbound supernova remnant. They use a radial velocity of $462\,\mathrm{km\,s^{-1}}$, not SIMBAD's 306, and note that velocities are hard to measure for this type of star.

## Reference review of the unlisted objects

SIMBAD references for the 17 unlisted objects it holds. The arXiv text of 16 selected papers was searched for these objects.

| Object | $v_\mathrm{tan}$ | Prior discussion |
| --- | --- | --- |
| `4731177819694416000` (WD J0351$-$564) | 325 | Halo candidate from Oppenheimer et al. 2001. That sample's halo interpretation was disputed, though [Bergeron 2003](https://arxiv.org/abs/astro-ph/0211569) shows this star as an outlier from the disk stars. |
| `3831362929727997440` (LP 610-10 = LHS 282) | 270 | Halo candidate since the late 1980s, as cited by Bergeron 2003. SIMBAD types it DC; a table in [Kilic et al. 2009](https://arxiv.org/abs/0902.4004) says DA. |
| `1742527816069140992` (SDSS J2137+1050) | 211 | Very cool halo candidate in [Kilic et al. 2010](https://arxiv.org/abs/1004.0958). |

Of the other 14 unlisted objects, 13 have only catalog or bulk-survey references (judged by title) and one is not in SIMBAD. The four DA types among the 13 appear to come from automated classification of XP spectra.

Better follow-up targets:

- `1490688148061362304` (334): parallax S/N 49, typed DA.
- `3074928376114073856` (283): no spectral type.
- `137174319063641216` (276, LSR J0254+3419A): no type, has a cataloged companion.
- `4130642573109920512` (275): no type.

`5863122429179888000` (VVV J1256$-$6202, $391\,\mathrm{km\,s^{-1}}$) is listed through Igoshev et al. It is also a halo white dwarf with an L subdwarf companion, for which [Zhang et al. 2024](https://arxiv.org/abs/2407.19219) give a total space velocity of $406\,\mathrm{km\,s^{-1}}$.

## Notes

- **Lower limits:** $v_\mathrm{tan}$ omits the radial component. The Gaia cache has no radial velocities and SIMBAD has three; no orbits were computed here. White dwarf radial velocities also include gravitational redshift.
- **SIMBAD types:** their sources were not traced, so some may not come from follow-up spectroscopy. Older papers and large catalogs were not read, and one 2001 paper was not found, so absence from this review does not show a star is new.
- **Not spectroscopic:** "white dwarf" is a photometric locus selection.
- **Not halo membership:** high $v_\mathrm{tan}$, or presence on a list, suggests thick-disk or halo kinematics but does not establish them.
- **Unlisted is not new:** only the lists above were checked. They use DR2 or DR3 and their own cuts. No 2024–2026 halo sample turned up in a web search, which does not show that none exists.
- **Not a census:** coverage beyond 100 pc comes from partial samples.
- **Cuts remove some objects:** 8 others exceed $200\,\mathrm{km\,s^{-1}}$ but fail quality cuts, and some could be real binaries.
- **Conflicting type:** `6165095738576250624` is DC in T and DA in O.

## Next steps

1. Inspect the cached XP spectra of the follow-up targets.
2. Obtain radial velocities for the follow-up targets.

## Files

Outside the git tree, in `{GAIA_DS_CACHE_ROOT}/23-03-wd-chromaticity-oddballs/`:

- `high_vt_wd_candidates.csv`: astrometry, photometry, flags.
- `high_vt_wd_literature.csv`: list matches and spectral types.
- `high_vt_wd_simbad.csv`: SIMBAD names, types, radial velocities and bibcodes.

Run in this order to regenerate them and the figures:

1. [`06_high_vt_search.py`](../analyses/23-03-wd-chromaticity-oddballs/scripts/06_high_vt_search.py): candidates, from cached samples.
2. [`07_high_vt_lists.py`](../analyses/23-03-wd-chromaticity-oddballs/scripts/07_high_vt_lists.py): list matches; downloads the four papers' arXiv sources.
3. [`08_high_vt_simbad.py`](../analyses/23-03-wd-chromaticity-oddballs/scripts/08_high_vt_simbad.py): SIMBAD lookup.
4. [`05_high_vt_figures.py`](../analyses/23-03-wd-chromaticity-oddballs/scripts/05_high_vt_figures.py): figures.

These were rewritten from the original ad hoc scripts. On 2027-01-02 they reproduced all three CSV files value for value. The reference review above was done by hand and is not scripted. SIMBAD changes over time, and the candidate list depends on which samples are cached.

This work has made use of data from the European Space Agency (ESA) mission [Gaia](https://www.cosmos.esa.int/gaia), processed by the Gaia Data Processing and Analysis Consortium (DPAC).

## All candidates

Velocities in $\mathrm{km\,s^{-1}}$, distance ($1/\varpi$) in pc. $v_\mathrm{LSR}$ is the tangential speed with solar motion removed. List keys as above.

| Gaia DR4 `source_id` | $v_\mathrm{tan}$ | $v_\mathrm{LSR}$ | $d$ | $G$ | $\text{BP}-\text{RP}$ | $M_G$ | $\varpi/\sigma_\varpi$ | Lists | Spectral type | SIMBAD name |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 855361055035055104 | 488 | 473 | 58 | 17.67 | 0.32 | 13.86 | 269 | K, T, D, I | DQ8 (D) | LP   93-21 |
| 5142197118950177280 | 408 | 406 | 78 | 17.55 | 0.49 | 13.11 | 192 | K, T, D, I | DA (T), DA6.9 (D) | EGGR 467 |
| 5863122429179888000 | 391 | 376 | 73 | 19.60 | 1.41 | 15.27 | 69 | I |  | VVV J125644.42-620208.1 |
| 1212348119518459392 | 378 | 377 | 84 | 19.77 | 1.45 | 15.16 | 46 | K, D, I |  | SDSS J151530.72+191130.9 |
| 4243361374159366144 | 371 | 367 | 163 | 17.40 | 0.05 | 11.34 | 106 | K |  | LSPM J2017+0240 |
| 5006232026455470848 | 368 | 354 | 33 | 18.64 | 1.55 | 16.04 | 260 | K, T, D | DC (O) | Gaia ID only |
| 6471523921227261056 | 365 | 348 | 84 | 19.33 | 1.17 | 14.72 | 53 | K, T, D | DC (T) | Gaia ID only |
| 5726927573083821440 | 356 | 360 | 61 | 19.49 | 1.39 | 15.57 | 72 | K, T |  | Gaia ID only |
| 3427482725113315200 | 335 | 327 | 51 | 18.10 | 1.32 | 14.55 | 193 | K, D | DC8 (D) | LSR J0549+2329 |
| 1490688148061362304 | 334 | 322 | 81 | 20.05 | 1.48 | 15.50 | 49 | none |  | Gaia ID only |
| 1294793345366747776 | 334 | 327 | 77 | 19.11 | 1.21 | 14.68 | 95 | K, T |  | [MFL2000] J150003.51+360030.5 |
| 1161215296909017728 | 332 | 319 | 75 | 15.53 | -0.14 | 11.14 | 550 | K, T, D | DA3.4 (D) | LAWD 56 |
| 3976098620318789888 | 331 | 329 | 83 | 20.73 | 1.80 | 16.14 | 12 | none |  | not found |
| 4731177819694416000 | 325 | 331 | 64 | 20.02 | 1.93 | 16.01 | 65 | none |  | [OHD2001] WD J0351-564 |
| 1612339420228653440 | 321 | 310 | 75 | 20.10 | 1.74 | 15.72 | 49 | K, T |  | SDSS J150303.46+550941.8 |
| 2235041302272359040 | 313 | 303 | 571 | 19.66 | -0.13 | 10.87 | 10 | none |  | Gaia ID only |
| 2205493129867600256 | 313 | 302 | 38 | 17.50 | 1.07 | 14.59 | 540 | K, T | DC (O) | Gaia ID only |
| 3836593100382315904 | 310 | 295 | 93 | 19.85 | 1.27 | 15.01 | 31 | K, T |  | PSO J151.3094+02.9046 |
| 777395029106166272 | 293 | 285 | 35 | 18.77 | 1.76 | 16.04 | 200 | D | DC (D), DC (O) | SDSS J110217.48+411315.4 |
| 3429296884940000000 | 291 | 280 | 36 | 16.90 | 1.20 | 14.12 | 521 | K, D | DC (D), DC (O) | LSR J0544+2603 |
| 2631967439437024384 | 290 | 290 | 36 | 17.87 | 1.28 | 15.08 | 291 | K, T | DC (T), DC (O) | EGGR 555 |
| 3074928376114073856 | 283 | 278 | 73 | 20.30 | 1.28 | 15.98 | 28 | none |  | Gaia ID only |
| 137174319063641216 | 276 | 259 | 65 | 19.39 | 1.40 | 15.33 | 70 | none |  | LSR J0254+3419A |
| 4130642573109920512 | 275 | 267 | 99 | 20.60 | 1.81 | 15.63 | 14 | none |  | Gaia ID only |
| 3831362929727997440 | 270 | 263 | 51 | 17.95 | 0.97 | 14.40 | 257 | none |  | LP  610-10 |
| 6289655356436560896 | 267 | 251 | 99 | 20.63 | 1.29 | 15.64 | 16 | none |  | Gaia ID only |
| 275427976292339328 | 267 | 249 | 87 | 20.50 | 1.60 | 15.80 | 19 | none |  | Gaia ID only |
| 2465225951328886400 | 262 | 246 | 95 | 20.50 | 1.30 | 15.61 | 17 | D |  | Gaia ID only |
| 1737588947276271744 | 257 | 254 | 59 | 19.97 | 1.98 | 16.10 | 44 | K, T |  | Gaia ID only |
| 1064978578888570496 | 257 | 260 | 46 | 18.46 | 1.36 | 15.15 | 235 | K, T |  | SDSS J094128.10+651141.2 |
| 6165095738576250624 | 253 | 246 | 21 | 16.26 | 1.05 | 14.67 | 1409 | K, T | DC (T), DA (O) | PM 13391-3400 |
| 2709539840202060800 | 249 | 232 | 87 | 20.45 | 1.86 | 15.75 | 20 | K, T |  | Gaia ID only |
| 716399690274827392 | 248 | 231 | 81 | 19.98 | 1.61 | 15.44 | 39 | D |  | Gaia ID only |
| 6121968494487703424 | 242 | 225 | 90 | 20.25 | 1.68 | 15.46 | 29 | none |  | Gaia ID only |
| 853324381542363136 | 241 | 223 | 99 | 20.41 | 1.17 | 15.44 | 25 | D |  | Gaia ID only |
| 192454873200555392 | 239 | 223 | 96 | 18.32 | 0.63 | 13.40 | 99 | K, T, D |  | Gaia ID only |
| 6430390886288472832 | 238 | 225 | 76 | 19.94 | 1.52 | 15.54 | 43 | none |  | Gaia ID only |
| 5228861484450843648 | 238 | 223 | 42 | 19.21 | 1.56 | 16.08 | 178 | K, T | DC (T) | Gaia ID only |
| 66837563803594880 | 237 | 222 | 39 | 18.59 | 1.55 | 15.61 | 173 | K, T, D | DC (D), DC (O) | [HSH97] WD 0346+246 |
| 1055533400343235456 | 235 | 225 | 83 | 19.91 | 1.31 | 15.30 | 53 | K, T |  | SDSS J110115.17+633354.6 |
| 5894003862490593920 | 233 | 218 | 91 | 19.80 | 1.50 | 15.01 | 39 | none |  | Gaia ID only |
| 5556349476589422336 | 233 | 229 | 85 | 20.34 | 1.37 | 15.70 | 34 | none |  | Gaia ID only |
| 5879469761873435776 | 233 | 215 | 79 | 20.26 | 1.38 | 15.78 | 24 | none |  | Gaia ID only |
| 4616895783694932736 | 223 | 212 | 61 | 19.60 | 1.73 | 15.66 | 96 | K |  | Gaia ID only |
| 4857106909354185344 | 221 | 221 | 77 | 19.82 | 1.57 | 15.39 | 55 | K, T |  | [OHD2001] WD J0345-362 |
| 4420912508966550144 | 221 | 210 | 61 | 20.28 | 1.43 | 16.36 | 31 | D |  | Gaia ID only |
| 3501922067493606272 | 218 | 202 | 42 | 16.36 | 0.90 | 13.26 | 643 | K |  | LP  853-15 |
| 3892524535332945280 | 216 | 212 | 86 | 19.75 | 1.22 | 15.07 | 37 | K, T |  | SDSS J115131.08+015957.6 |
| 4002174290190652416 | 214 | 203 | 99 | 20.45 | 1.79 | 15.47 | 20 | D |  | Gaia ID only |
| 1742527816069140992 | 211 | 212 | 85 | 20.59 | 1.83 | 15.94 | 16 | none |  | SDSS J213730.87+105041.6 |
| 4484289866726156160 | 210 | 207 | 40 | 18.55 | 1.57 | 15.56 | 228 | K, T | DZ (O) | Gaia ID only |
| 5065611697758431360 | 205 | 196 | 79 | 18.36 | 0.72 | 13.89 | 131 | K, T, D | DC (D) | LP  886-43 |
| 6261471162571338112 | 204 | 190 | 73 | 20.02 | 1.22 | 15.71 | 38 | D |  | Gaia ID only |
| 3126276183314362240 | 203 | 203 | 300 | 18.33 | -0.21 | 10.94 | 27 | none |  | Gaia ID only |
