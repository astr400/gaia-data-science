# 24-03-halo-sequences

**Status:** complete. H0 and H1 support.

## Question

Does the high-velocity main sequence split into a blue and a red sequence, as reported with
Gaia DR2 ([Gaia Collaboration 2018](https://arxiv.org/abs/1804.09378)) and linked to
accreted and heated-disk stars?

## Sample

`01-poc-hr-diagram` 1% parent (no new queries): $v_{tan}$ > 200 km/s, parallax S/N ≥ 20,
RUWE < 1.4, $E(\mathrm{BP-RP})$ < 0.15 (GSP-Phot, dereddened with it and $A_G$).
Main sequence and turnoff: 4 ≤ $M_{G,0}$ < 7.

## Method

Fit a quadratic color–magnitude ridge, take color residuals, and compare one and two
Gaussians plus a flat background (±0.25 mag), as in `23-04`.

## Readings (written 2027-01-02)

A density plot of this region had shown a hint of a split, so H0 is not blind.

| Id | Support if | Otherwise |
| --- | --- | --- |
| H0 | two components beat one by ΔBIC > 10 with means ≥ 0.05 mag apart | stop |
| H1 | median $v_{tan}$ differs between the assigned (posterior ≥ 0.9) blue and red stars, bootstrap 95% interval excluding zero | no difference detected |

GSP-Phot extinction depends on its own models, so also report H0 for |b| > 30° without
dereddening. A split that appears in only one of the two is not believed.

## Results (2027-01-02)

| Id | Result | Verdict |
| --- | --- | --- |
| H0 | dereddened (892 stars): ΔBIC 55, separation 0.102 mag; \|b\| > 30° raw (855): ΔBIC 46, 0.102 mag | support |
| H1 | median $v_{tan}$ 309 km/s blue (294) and 235 km/s red (342); difference 95% interval 62–88 km/s | support |

This matches the reported pattern. It does not establish origin: that needs radial velocities
or abundances. The $v_{tan}$ > 200 km/s cut shapes both velocity distributions.

## Comparison with published work (checked 2027-01-02)

Done after the readings; no verdict changes.

| Item | Published | Ours |
| --- | --- | --- |
| Color shift at turnoff | about 0.1 mag ([Gaia Collaboration 2018](https://arxiv.org/abs/1804.09378), sect. 7) | 0.105 mag for 4 ≤ $M_{G,0}$ < 5 (405 stars) |
| Velocity selection | $v_{tan}$ > 200 km/s | the same |
| Extinction | E(B−V) < 0.015 | GSP-Phot E(BP−RP) < 0.15, then dereddened (median 0.09) |
| Kinematics | red looks like a tail toward high velocity, blue is flat (figure only) | medians 309 (blue), 235 km/s (red) |
| Metallicity | peaks at [M/H] −1.3 (blue) and −0.5 (red) | not measured |

- By magnitude (post hoc): ΔBIC 54 at $M_{G,0}$ 4–5, 16 at 5–6, 2.6 at 6–7. The split is not
  established below $M_{G,0}$ = 6.
- [Gallart et al. 2019](https://arxiv.org/abs/1901.02900) (DR2, $v_{tan}$ > 200 km/s, b > 30°, 3D
  extinction map) find the two sequences coeval and differing in metallicity: blue accreted
  (Gaia-Enceladus), red formed in the Milky Way's progenitor and heated.
- Our extinction handling is weaker than theirs. The raw high-latitude check (0.102 mag)
  is the better guard.

Promoted to handbook §2.1.
