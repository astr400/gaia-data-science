---
name: gaia-hr-cmd
description: >-
  Builds Gaia colour–magnitude / HR diagrams from G, BP−RP, and parallax. Use
  when computing absolute_g_mag, plotting M_G vs bp_rp, choosing CMD quality
  filters, or explaining selection bias on the main sequence and giants.
---

# Gaia HR / colour–magnitude diagram

## Absolute magnitude (SSOT)

Implementation: `gaia_common.cmd.absolute_g_magnitude` / `add_absolute_g_mag`. TeX: `\MG`, `\parallax` in `gaiads.sty`. With parallax $\varpi$ in mas:

$$
M_G = G + 5\log_{10}(\varpi_{\mathrm{mas}}) - 10
$$

Variables: `parallax`, `phot_g_mean_mag`, `absolute_g_mag` — never `pi`. Distance modulus: $M_G = G - \mu$, $\mu = 5\log_{10}(d_{\mathrm{pc}}) - 5$, $d_{\mathrm{pc}} = 1000/\varpi_{\mathrm{mas}}$.

## Axes

- $x$: $\mathrm{BP}-\mathrm{RP}$ (`bp_rp`), blue/hot **left**.
- $y$: $M_G$ (`absolute_g_mag`), bright **up** → `ax.invert_yaxis()`.
- Prefer density (hexbin / 2D hist) for $N \gtrsim 10^5$.
- Helpers: `gaia_common.plotting.plot_cmd`, `annotate_cmd_ridges` — qualitative ridges, not fitted isochrones.

## Quality filters

`gaia_common.cmd_filters.apply_cmd_exploration_cuts` for interactive / exploration stacks. Stratified TAP cuts: [gaia-representative-sample](../gaia-representative-sample/SKILL.md). Plane vs high-$|b|$ colour shifts are in scope for extinction *sightlines*; full extinction-corrected CMDs stay out of scope unless requested.

Course-reader chapters that own dedicated figures:

| Theme | Analysis | Writeup |
| --- | --- | --- |
| Cut stacks / selection | `02-02-cmd-selection-bias` | `ch13_selection` |
| Volume limit ($\varpi>10$) | `03-volume-limited-cmd` | `ch21_volume` |
| RUWE binary proxy | `05-ruwe-binary-cmd` | `ch23_binaries` |
| Plane vs pole | `06-extinction-sightlines` | `ch31_extinction` |
| Local WD box | `08-01-local-wd-sequence` | `ch33_populations` |
| Kinematic clump | `08-02-moving-groups-kinematics` | `ch33_populations` |
| Young assoc. / PMS | `08-03-young-association-cmd` | `ch33_populations` |
| Pulsators / P–L | `09-01-pulsators-cmd` | `ch41_pulsators` |
| NSS vs RUWE | `09-02-nss-orbits-cmd` | `ch42_nss` |
| Luminous outliers | `09-03-high-mass-outliers` | `ch43_highmass` |
| Extinction-corrected CMD | `10-01-extinction-corrected-cmd` | `ch44_extcorr` |
| AP/XP GSP-Phot teaser | `11-01-ap-xp-teaser` | `ch45_apxp` |
| GSP-Spec (RVS) teaser | `12-01-ap-rvs-gspspec` | `ch46_gspspec` |
| ap_chem abundances | `13-01-ap-chem-abundances` | `ch47_apchem` |
| TGE vs stellar $A_0$ | `14-01-tge-vs-stellar-extinction` | `ch48_tge` |
| Variability census | `15-01-variability-census` | `ch49_varicensus` |
| NSS solution census | `16-01-nss-solution-census` | `ch50_nsscensus` |

## Bias notes

High $\varpi/\sigma_{\varpi}$ favours nearby stars; colour S/N cuts remove faint/red extremes. The CMD is **not** an unbiased luminosity function. Say so in every notebook Notes cell and in writeup Analysis sections.
