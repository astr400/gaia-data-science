# 24-04-wide-wd-pairs

**Status:** W0 cut at 50,000 au; at 5,000 au, W2 cut.

## Question

In a wide pair of white dwarfs born together, did the more massive one start cooling first?
A monotonic initial-final mass relation says it should. First step of the wide-binary phase;
white dwarf + main-sequence pairs are deferred.

## Sample and pairing

White dwarfs within 100 pc from `23-03` (no new queries): $M_G$ > 9.63 + 3.25 (BP−RP),
$M_G$ < 18, parallax S/N ≥ 20, RUWE < 1.4. Pairs: projected separation < 50,000 au,
parallax difference < 3σ, and proper motion difference below the bound-orbit limit
$0.44\,\varpi^{3/2}\theta^{-1/2}$ mas/yr plus 3σ. The formula is from
[El-Badry et al. 2021](https://arxiv.org/abs/2101.05282), following El-Badry & Rix (2018).
Their cuts differ from ours: they add 2σ, allow 6σ in parallax below 4 arcsec, and search
to 1 pc. The cache has no proper motion errors, so σ is taken from the
parallax errors. Chance rate: repeat with one star of each trial shifted 0.5° in declination.

## Physics proxy

Blackbody fit to the XP spectrum (400–900 nm) gives $T$ and radius $R$; mass from the
Nauenberg mass–radius relation; cooling age ranked by Mestel, $t \propto (M/L)^{5/7}$.
These are crude: a blackbody is biased for hydrogen atmospheres.

Mass and this age both come from $R$, so the more massive star looks older even in unrelated
pairs. The test is therefore against random pairs, not against 50%.

## Readings (written 2027-01-02)

| Id | Support if | Otherwise |
| --- | --- | --- |
| W0 | chance-alignment rate < 10% | stop |
| W1 | median blackbody mass of the sample lies at 0.5–0.75 $M_\odot$ | proxy unusable; stop |
| W2 | among pairs with mass difference > 0.1 $M_\odot$ (≥ 30, both XP S/N ≥ 10, 4,500 < $T$ < 20,000 K), the fraction with the more massive star older exceeds the 99th percentile of random pairings | cut |

## Results (2027-01-02)

| Id | Result | Verdict |
| --- | --- | --- |
| W0 | 332 pairs, 45 chance matches: 13.6% | **cut** |
| W1 | median blackbody mass 0.73 $M_\odot$, near the upper limit of the window | support |
| W2 | 54 usable pairs | not run (W0) |

Seen after the run, not a verdict. Pairs and chance matches by projected separation:

| Separation (au) | < 1,000 | 1,000–5,000 | 5,000–10,000 | 10,000–20,000 | 20,000–50,000 |
| --- | --- | --- | --- | --- | --- |
| Pairs | 206 | 75 | 13 | 10 | 28 |
| Chance | 0 | 0 | 2 | 6 | 37 |

A limit of 5,000 au would keep 281 pairs with no chance matches in this trial. It would need
a new reading, written as chosen from this table.

## Rerun at 5,000 au (reading written before running, 2027-01-02)

The only change is the separation limit, 50,000 to 5,000 au. **The limit was chosen from
the table above**, so passing W0b is expected and is not independent evidence. W2 has not
been computed at any limit.

| Id | Support if | Otherwise |
| --- | --- | --- |
| W0b | chance-alignment rate < 10% | stop |
| W1 | unchanged (does not depend on pairing) | stop |
| W2 | unchanged: ≥ 30 usable pairs, fraction above the 99th percentile of random pairings | cut |

### Result

| Id | Result | Verdict |
| --- | --- | --- |
| W0b | 281 pairs, 0 chance matches | support (expected, see above) |
| W2 | 51 usable pairs; the more massive star looks older in 47%, random pairings give a median 51% and 99th percentile 67% | **cut** |

No ordering signal. This does not test the initial-final mass relation in any strong sense:
mass and age both come from a blackbody radius, and 51 pairs could only reveal a fraction
near 67% or higher. Output: `img/summary_5000au.json` (`01_pairs.py --max-au 5000`).
