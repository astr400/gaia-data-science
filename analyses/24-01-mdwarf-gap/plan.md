# 24-01-mdwarf-gap

**Status:** complete. G0 and G1 support; G2 no difference detected.

## Question

Does the 100 pc M dwarf sequence show the narrow under-density of
[Jao et al. 2018](https://arxiv.org/abs/1806.07792), who linked it to the onset of full
convection? ([MacDonald & Gizis 2018](https://arxiv.org/abs/1806.11454) attribute it to
helium-3 mixing when the core and envelope convection zones merge.) Does its position depend on kinematics?

## Sample

`03-volume-limited-cmd` cache (no new queries): parallax S/N ≥ 20, RUWE < 1.4,
2.0 ≤ BP−RP < 2.8.

## Method

Search straight strips $M_G = m_0 + s\,(\mathrm{BP-RP} - 2.4)$ over 2.15 ≤ BP−RP < 2.65,
half-width 0.05 mag, with flanks 0.08–0.18 mag away on both sides.
$Z = (E - N)/\sqrt{E}$, where $E$ is the count expected from the flank density.
Grid: $m_0$ 9.9–10.6 (0.01), $s$ 0–2 (0.05). Null: 500 bootstrap resamples with 0.12 mag
Gaussian jitter in $M_G$, each searched over the same grid.

## Readings (written 2027-01-02)

An exploratory residual plot had already shown a diagonal stripe, so G0 is not blind.

| Id | Support if | Otherwise |
| --- | --- | --- |
| G0 | best $Z$ exceeds the null maximum with p < 0.01 | stop |
| G1 | two random halves (`random_index` parity) give $m_0$ within 0.05 mag | position not reproducible |
| G2 | $m_0$ for $v_{tan}$ < 30 and > 50 km/s differs by > 2 bootstrap σ (slope fixed) | no difference detected |

## Out of scope

Interior models, masses, infrared colors.

## Results (2027-01-02, 74,941 stars)

| Id | Result | Verdict |
| --- | --- | --- |
| G0 | best strip Z = 10.6 against a null 99th percentile of 5.0; p = 0.002 (floor for 500 mocks) | support |
| G1 | halves give m0 = 10.10 and 10.11 | support |
| G2 | slow and fast stars both give m0 = 10.11; the fast sample is weak (Z = 3.5, σ = 0.11 mag) | no difference detected |

The strip is $M_G = 10.11 + 0.95\,(\mathrm{BP-RP} - 2.4)$. G2 has little power and does not
show that position is independent of age or metallicity. A straight strip is an
approximation, and the slope has not been compared with published values.

## Comparison with Jao et al. 2018 (checked 2027-01-02)

[arXiv:1806.07792](https://arxiv.org/abs/1806.07792): Gaia DR2, 100 pc, Lindegren et al. (2018)
quality cuts. Script: `02_compare_jao.py`, their per-bin Gaussian method on our sample. Done
after the readings; no verdict changes.

| BP−RP (bin center) | Their gap $M_G$ | Ours, same method | Ours, strip | Their decrement | Our decrement |
| --- | --- | --- | --- | --- | --- |
| 2.325 | 10.04 | 10.05 | 10.04 | 19% | 34% |
| 2.375 | 10.09 | 10.10 | 10.09 | 24% | 28% |
| 2.425 | 10.14 | 10.15 | 10.13 | 28% | 25% |
| 2.475 | 10.19 | 10.25 | 10.18 | 23% | 28% |
| 2.525 | 10.24 | 10.20 | 10.23 | 22% | 26% |
| 2.575 | 10.24 | 10.25 | 10.28 | 14% | 18% |
| 2.625 | 10.29 | 10.45 | 10.32 | 7% | 8% |
| 2.675 | 10.34 | 10.30 | 10.37 | 12% | 17% |

- **Position:** agrees. A line through their table is $10.11 + 0.82\,(\mathrm{BP-RP} - 2.4)$;
  ours is $10.11 + 0.95\,(\mathrm{BP-RP} - 2.4)$. Our two halves gave slopes 0.80 and 0.95.
- **Depth:** both weaken toward red. The one large position difference (2.625) is where the
  decrement is smallest in both.
- Their paper suggests, from the stronger blue end, that low metallicity deepens the gap.
  G2 does not test depth.
- Their width (about 0.05 mag) was not re-measured; our strip width was fixed in advance.

Counts across the strip show a sharp step with a shallow minimum. The flank-based Z
responds to the step as well as the minimum. Promoted to handbook §2.1.
