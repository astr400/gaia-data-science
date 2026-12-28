# Most striking Gaia figures

Ranked for posts, talks and covers: what each figure shows, and what not to claim from it.
First compiled 2026-12-21; checked against the figures and their summary files 2026-12-28.

| Rank | Figure | Best use | LinkedIn slide |
| --- | --- | --- | --- |
| 1 | [Dust removed, before and after](#1-dust-removed-before-and-after) | Lead image | first, slide 3 |
| 2 | [Temperature and surface gravity](#2-temperature-and-surface-gravity) | Hook, with a caveat | Kiel, slide 1 |
| 3 | [Stars coloured by metal content](#3-stars-coloured-by-metal-content) | Hook, with a caveat | no |
| 4 | [Kiel diagram before and after cuts](#4-kiel-diagram-before-and-after-cuts) | Lead image for data readers | Kiel, slide 4 |
| 5 | [Same stars drawn two ways](#5-same-stars-drawn-two-ways) | Plotting lesson | Kiel, slide 2 |
| 6 | [Stellar models against the gravity edge](#6-stellar-models-against-the-gravity-edge) | Technical readers | no |
| 7 | [Spectroscopy moves the misplaced stars](#7-spectroscopy-moves-the-misplaced-stars) | Simple explainer | no |
| 8 | [How sure the pipeline claims to be](#8-how-sure-the-pipeline-claims-to-be) | Supporting figure | no |
| 9 | [1.2 million stars, labelled](#9-12-million-stars-labelled) | General audience lead | first, slide 1 |
| 10 | [Outside the main sequence](#10-outside-the-main-sequence) | Dark, dramatic image | no |
| 11 | [The Milky Way's plane in dust](#11-the-milky-ways-plane-in-dust) | Abstract image | no |

Both carousels redraw their figures from the same samples: the
[first](../exports/linkedin_carousel/gaia_dr4_carousel.pdf) is for a general audience, the
[Kiel one](../exports/linkedin_carousel_kiel/gaia_dr4_kiel_carousel.pdf) for a data audience.

**Two stories to tell**

- *General audience:* 9, then 1. One picture of the stars, then what dust hides.
- *Data audience:* 2, 5, 4. A beautiful picture, and what is really in it. Figure 6 is the
  payoff for specialists.

"Kiel diagram" means surface gravity ($\log g$) against temperature. GSP-Phot is the Gaia
pipeline that fits both from low-resolution spectra.

## Lead images

### 1. Dust removed, before and after

![Observed and dust-corrected colour-magnitude diagrams](../analyses/10-01-extinction-corrected-cmd/img/cmd_obs_vs_corrected.png)

The same 1,216,615 stars before and after subtracting Gaia's dust estimate for each one. The
main sequence sharpens and the giants gather into a clear branch.

**Don't claim** that all the sharpening is dust removal. The estimates are fitted with stellar
models, which pull stars towards the model tracks.

### 2. Temperature and surface gravity

![CMD coloured by temperature, and Kiel diagram](../analyses/11-01-ap-xp-teaser/img/cmd_teff_kiel.png)

2,343,516 stars coloured by fitted temperature (left) and by metal content (right).

**Don't claim** that every feature is real. In the right panel:

- The red block (6,000–7,300 K, $\log g$ 2.5–3.5) is 6,745 stars, 93% of them within 10° of
  the Galactic plane, with a median fitted dust dimming of 4.2 mag. Many are misfitted.
- The blue streak near $\log g$ 1.1 is 96% white dwarfs. Half its stars have a fitted
  temperature within about 4 K of each other, near 6,500 K.
- The wall at 6,000 K is the lower limit of one of the model libraries.

### 3. Stars coloured by metal content

![CMD coloured by metallicity](../analyses/11-01-ap-xp-teaser/img/cmd_mh.png)

A strong red and blue split across the main sequence.

**Don't claim** that this is a clean map of metal content. Metal-rich stars do sit redder, but
the values come from the same pipeline and carry its artefacts.

## The Kiel story

### 4. Kiel diagram before and after cuts

![Kiel diagram before and after quality cuts](../analyses/23-01-kiel-gspphot-artefacts/img/kiel_before_after_cuts.png)

Median metal content per bin, for all stars (left) and after quality cuts (right). The block and
streak almost disappear: 10% and 1% of their stars survive. Bins with fewer than three stars are
left blank, so the surviving block stars barely show. More than half of the full sample is
removed too (2,343,516 to 1,048,421).

### 5. Same stars drawn two ways

![Scatter and star-count versions of the Kiel diagram](../analyses/23-01-kiel-gspphot-artefacts/img/kiel_scatter_vs_density.png)

A scatter plot next to a star-count map. The dramatic red block holds only 0.3% of the stars.
A few thousand scattered dots can fill a large area.

### 6. Stellar models against the gravity edge

![PARSEC isochrones over the Kiel diagram](../analyses/23-01-kiel-gspphot-artefacts/img/logg_edge_parsec.png)

Model tracks over the hot stars. For Sun-like metal content and ages of about 0.5–1.3 billion
years, the main sequence ends near $\log g$ 3.5, where the sharp edge lies.

**Don't claim** that this proves the cause. Older and metal-poor tracks end at higher
$\log g$ (about 3.6–3.7). The edge is much weaker in an estimate based on parallax, which points
to the pipeline's models sharpening it.

### 7. Spectroscopy moves the misplaced stars

![Block stars in GSP-Phot and GSP-Spec](../analyses/23-01-kiel-gspphot-artefacts/img/block_vs_gspspec.png)

The 1,990 block stars that also have higher-resolution spectra. They fill a neat box on the left
and scatter on the right, with a median temperature of 5,465 K instead of 6,715 K.

**Don't claim** that they are all giants. Only 25% meet the cool-giant definition, and these
stars are brighter than the block as a whole.

### 8. How sure the pipeline claims to be

![Pipeline uncertainty across the Kiel diagram](../analyses/23-01-kiel-gspphot-artefacts/img/kiel_posterior_width.png)

Dark means a small claimed uncertainty. The block and streak are as dark as well-fitted stars, so
the claimed uncertainty does not reveal the bad fits.

## Classic views

### 9. 1.2 million stars, labelled

![Field colour-magnitude diagram](../analyses/01-poc-hr-diagram/img/cmd_density.png)

1,220,183 stars from 1% of the sky, with the main sequence, giants, red clump and white dwarfs
labelled. Not corrected for dust.

### 10. Outside the main sequence

![Residual colour-magnitude diagram](../analyses/04-cmd-population-clusters/img/cmd_residual.png)

The main sequence and other known groups are masked to black, leaving what lies around them.

**Don't claim** that the glow is all binary stars. Its 194,808 "binary candidates" are chosen by
position alone, and dust also moves stars into that region.

### 11. The Milky Way's plane in dust

![Dust map minus stellar dust estimate against latitude](../analyses/14-01-tge-vs-stellar-extinction/img/a0_residual_vs_b.png)

A map of all the dust along each line of sight, minus the dust estimated for each star. It spikes
at the Galactic plane, where much of the dust lies behind the stars.

## Not ready to use

[kiel_by_library.png](../analyses/23-01-kiel-gspphot-artefacts/img/kiel_by_library.png) has an empty
third panel: the "OB" models start at 15,000 K, outside the plot window.

## Credit

This work has made use of data from the European Space Agency (ESA) mission *Gaia*
(<https://www.cosmos.esa.int/gaia>), processed by the *Gaia* Data Processing and Analysis Consortium
(DPAC).
