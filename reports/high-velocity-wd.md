# High-velocity white dwarfs in the local cache

Search date: 2027-01-01. Data: Gaia DR4 samples already cached under `{GAIA_DS_CACHE_ROOT}`; no new archive queries.

## Summary

- **54 candidates** have tangential velocity $v_\mathrm{tan} > 200\,\mathrm{km\,s^{-1}}$, which is 0.26% of the 20,762 white dwarfs passing quality cuts (median $34\,\mathrm{km\,s^{-1}}$). The threshold is a choice made for this search.
- **36 of the 54** appear in at least one of three published halo or high-velocity lists; **18** appear in none.
- The fastest, `855361055035055104`, reaches $488\,\mathrm{km\,s^{-1}}$ at 58 pc and is listed as DQ8.
- **SIMBAD has not been checked:** the CDS services were unavailable.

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
| O | O'Brien et al. 2024, cached 40 pc table (spectral types only) | 8 |

Unlisted objects worth following up:

- `5863122429179888000` ($391\,\mathrm{km\,s^{-1}}$, parallax S/N 69): third fastest overall.
- `1490688148061362304` (334) and `4731177819694416000` (325): solid parallaxes (S/N 49 and 65).
- `3976098620318789888` (331) and `2235041302272359040` (313, at 571 pc): parallax S/N near 10, much less secure.

![Tangential velocity against distance for the 54 candidates](../analyses/23-03-wd-chromaticity-oddballs/img/high_vt_wd_distance.png)

## Notes

- **Lower limits:** no candidate has a radial velocity, so total space velocity and whether any is unbound are unknown.
- **Not spectroscopic:** "white dwarf" is a photometric locus selection.
- **Not halo membership:** high $v_\mathrm{tan}$, or presence on a list, suggests thick-disk or halo kinematics but does not establish them.
- **Unlisted is not new:** only the lists above were checked. They use DR2 and their own cuts. No 2024–2026 halo sample turned up in a web search, which does not show that none exists.
- **Not a census:** coverage beyond 100 pc comes from partial samples.
- **Cuts remove some objects:** 8 others exceed $200\,\mathrm{km\,s^{-1}}$ but fail quality cuts, and some could be real binaries.
- **Conflicting type:** `6165095738576250624` is DC in T and DA in O.

## Next steps

1. Query SIMBAD for all 54 once CDS is back, starting with the 18 unlisted.
2. Inspect the cached XP spectra of the unlisted objects.
3. Obtain radial velocities for the best unlisted targets.

## Files

Outside the git tree, in `{GAIA_DS_CACHE_ROOT}/23-03-wd-chromaticity-oddballs/`:

- `high_vt_wd_candidates.csv`: astrometry, photometry, flags.
- `high_vt_wd_literature.csv`: list matches and spectral types.

The figures come from [`05_high_vt_figures.py`](../analyses/23-03-wd-chromaticity-oddballs/scripts/05_high_vt_figures.py). The candidate search and list matching were run ad hoc; those scripts are not in the repository, so the two CSV files cannot be regenerated from it.

This work has made use of data from the European Space Agency (ESA) mission [Gaia](https://www.cosmos.esa.int/gaia), processed by the Gaia Data Processing and Analysis Consortium (DPAC).

## All candidates

Velocities in $\mathrm{km\,s^{-1}}$, distance ($1/\varpi$) in pc. $v_\mathrm{LSR}$ is the tangential speed with solar motion removed. List keys as above.

| Gaia DR4 `source_id` | $v_\mathrm{tan}$ | $v_\mathrm{LSR}$ | $d$ | $G$ | $\text{BP}-\text{RP}$ | $M_G$ | $\varpi/\sigma_\varpi$ | Lists | Spectral type |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 855361055035055104 | 488 | 473 | 58 | 17.67 | 0.32 | 13.86 | 269 | K, T, D | DQ8 (D) |
| 5142197118950177280 | 408 | 406 | 78 | 17.55 | 0.49 | 13.11 | 192 | K, T, D | DA (T), DA6.9 (D) |
| 5863122429179888000 | 391 | 376 | 73 | 19.60 | 1.41 | 15.27 | 69 | none |  |
| 1212348119518459392 | 378 | 377 | 84 | 19.77 | 1.45 | 15.16 | 46 | K, D |  |
| 4243361374159366144 | 371 | 367 | 163 | 17.40 | 0.05 | 11.34 | 106 | K |  |
| 5006232026455470848 | 368 | 354 | 33 | 18.64 | 1.55 | 16.04 | 260 | K, T, D | DC (O) |
| 6471523921227261056 | 365 | 348 | 84 | 19.33 | 1.17 | 14.72 | 53 | K, T, D | DC (T) |
| 5726927573083821440 | 356 | 360 | 61 | 19.49 | 1.39 | 15.57 | 72 | K, T |  |
| 3427482725113315200 | 335 | 327 | 51 | 18.10 | 1.32 | 14.55 | 193 | K, D | DC8 (D) |
| 1490688148061362304 | 334 | 322 | 81 | 20.05 | 1.48 | 15.50 | 49 | none |  |
| 1294793345366747776 | 334 | 327 | 77 | 19.11 | 1.21 | 14.68 | 95 | K, T |  |
| 1161215296909017728 | 332 | 319 | 75 | 15.53 | -0.14 | 11.14 | 550 | K, T, D | DA3.4 (D) |
| 3976098620318789888 | 331 | 329 | 83 | 20.73 | 1.80 | 16.14 | 12 | none |  |
| 4731177819694416000 | 325 | 331 | 64 | 20.02 | 1.93 | 16.01 | 65 | none |  |
| 1612339420228653440 | 321 | 310 | 75 | 20.10 | 1.74 | 15.72 | 49 | K, T |  |
| 2235041302272359040 | 313 | 303 | 571 | 19.66 | -0.13 | 10.87 | 10 | none |  |
| 2205493129867600256 | 313 | 302 | 38 | 17.50 | 1.07 | 14.59 | 540 | K, T | DC (O) |
| 3836593100382315904 | 310 | 295 | 93 | 19.85 | 1.27 | 15.01 | 31 | K, T |  |
| 777395029106166272 | 293 | 285 | 35 | 18.77 | 1.76 | 16.04 | 200 | D | DC (D), DC (O) |
| 3429296884940000000 | 291 | 280 | 36 | 16.90 | 1.20 | 14.12 | 521 | K, D | DC (D), DC (O) |
| 2631967439437024384 | 290 | 290 | 36 | 17.87 | 1.28 | 15.08 | 291 | K, T | DC (T), DC (O) |
| 3074928376114073856 | 283 | 278 | 73 | 20.30 | 1.28 | 15.98 | 28 | none |  |
| 137174319063641216 | 276 | 259 | 65 | 19.39 | 1.40 | 15.33 | 70 | none |  |
| 4130642573109920512 | 275 | 267 | 99 | 20.60 | 1.81 | 15.63 | 14 | none |  |
| 3831362929727997440 | 270 | 263 | 51 | 17.95 | 0.97 | 14.40 | 257 | none |  |
| 6289655356436560896 | 267 | 251 | 99 | 20.63 | 1.29 | 15.64 | 16 | none |  |
| 275427976292339328 | 267 | 249 | 87 | 20.50 | 1.60 | 15.80 | 19 | none |  |
| 2465225951328886400 | 262 | 246 | 95 | 20.50 | 1.30 | 15.61 | 17 | D |  |
| 1737588947276271744 | 257 | 254 | 59 | 19.97 | 1.98 | 16.10 | 44 | K, T |  |
| 1064978578888570496 | 257 | 260 | 46 | 18.46 | 1.36 | 15.15 | 235 | K, T |  |
| 6165095738576250624 | 253 | 246 | 21 | 16.26 | 1.05 | 14.67 | 1409 | K, T | DC (T), DA (O) |
| 2709539840202060800 | 249 | 232 | 87 | 20.45 | 1.86 | 15.75 | 20 | K, T |  |
| 716399690274827392 | 248 | 231 | 81 | 19.98 | 1.61 | 15.44 | 39 | D |  |
| 6121968494487703424 | 242 | 225 | 90 | 20.25 | 1.68 | 15.46 | 29 | none |  |
| 853324381542363136 | 241 | 223 | 99 | 20.41 | 1.17 | 15.44 | 25 | D |  |
| 192454873200555392 | 239 | 223 | 96 | 18.32 | 0.63 | 13.40 | 99 | K, T, D |  |
| 6430390886288472832 | 238 | 225 | 76 | 19.94 | 1.52 | 15.54 | 43 | none |  |
| 5228861484450843648 | 238 | 223 | 42 | 19.21 | 1.56 | 16.08 | 178 | K, T | DC (T) |
| 66837563803594880 | 237 | 222 | 39 | 18.59 | 1.55 | 15.61 | 173 | K, T, D | DC (D), DC (O) |
| 1055533400343235456 | 235 | 225 | 83 | 19.91 | 1.31 | 15.30 | 53 | K, T |  |
| 5894003862490593920 | 233 | 218 | 91 | 19.80 | 1.50 | 15.01 | 39 | none |  |
| 5556349476589422336 | 233 | 229 | 85 | 20.34 | 1.37 | 15.70 | 34 | none |  |
| 5879469761873435776 | 233 | 215 | 79 | 20.26 | 1.38 | 15.78 | 24 | none |  |
| 4616895783694932736 | 223 | 212 | 61 | 19.60 | 1.73 | 15.66 | 96 | K |  |
| 4857106909354185344 | 221 | 221 | 77 | 19.82 | 1.57 | 15.39 | 55 | K, T |  |
| 4420912508966550144 | 221 | 210 | 61 | 20.28 | 1.43 | 16.36 | 31 | D |  |
| 3501922067493606272 | 218 | 202 | 42 | 16.36 | 0.90 | 13.26 | 643 | K |  |
| 3892524535332945280 | 216 | 212 | 86 | 19.75 | 1.22 | 15.07 | 37 | K, T |  |
| 4002174290190652416 | 214 | 203 | 99 | 20.45 | 1.79 | 15.47 | 20 | D |  |
| 1742527816069140992 | 211 | 212 | 85 | 20.59 | 1.83 | 15.94 | 16 | none |  |
| 4484289866726156160 | 210 | 207 | 40 | 18.55 | 1.57 | 15.56 | 228 | K, T | DZ (O) |
| 5065611697758431360 | 205 | 196 | 79 | 18.36 | 0.72 | 13.89 | 131 | K, T, D | DC (D) |
| 6261471162571338112 | 204 | 190 | 73 | 20.02 | 1.22 | 15.71 | 38 | D |  |
| 3126276183314362240 | 203 | 203 | 300 | 18.33 | -0.21 | 10.94 | 27 | none |  |
