# 18-04-mesa-envelopes

**Status:** exploration — not in the Gaia handbook.

## Goal

Mark Hayashi, Henyey, and any later cool edge on MESA histories that already exist in astro-psets, then set the Hayashi-bend ages beside Upper Scorpius and the 50 Myr Gaia-band isochrone.

## Tracks

Read-only `history.data` (MESA r26.4.1). No new MESA run. astro-psets is not edited.

| Label | Mass | $Z$ | File |
| --- | --- | --- | --- |
| solar | 1 | 0.0165 | `ps03-mesa-stellar-evolution/data/solar/LOGS/history.data` |
| 2msun | 2 | 0.02 | `ps03-mesa-intro/data/2msun/LOGS/history.data` |
| 5msun | 5 | 0.02 | `ps03-mesa-intro/data/5msun/LOGS/history.data` |
| m13 solar | 13 | 0.0165 | `ps03-mesa-stellar-evolution/data/m13_solarZ/LOGS/history.data` |
| m13 low | 13 | 0.008 | `ps03-mesa-stellar-evolution/data/m13_lowZ/LOGS/history.data` |
| m13 high | 13 | 0.03 | `ps03-mesa-stellar-evolution/data/m13_highZ/LOGS/history.data` |
| tutorial | 15 | not mirrored | `ps03-mesa-intro/data/tutorial/LOGS/history.data` |

## Segment rules

Applied the same way to every track. The plane is $\log T_{\mathrm{eff}}$ and $\log L$. These files have no Gaia magnitudes, so the handbook CMD is a separate panel.

- **Hayashi.** Opening cool stretch while `conv_mx1_top` $\ge 0.9$. In these logs that column saturates at 1, so it is read as a mass fraction. The segment ends at the last point within $0.02\,\mathrm{dex}$ of the coolest `log_Teff` on that stretch.
- **Henyey.** From the next point until the first later index where the surface convection zone has been gone for two steps, or `center_h1` has fallen by 0.005. For the $15\,M_\odot$ file that marker arrives before central hydrogen changes; the run itself stops still unburned.
- **Later cool edge.** After `center_h1` falls below 0.01, the coolward drop of at least $0.05\,\mathrm{dex}$ in `log_Teff`, if the run actually turns back.
- **Envelope.** Minimum `log_Teff` on the Hayashi segment versus mass. The 13 $M_\odot$ metallicity trio is the shift of that edge.

## Gaia comparison ages

$10\,\mathrm{Myr}$ is an order-of-magnitude Upper Scorpius age (not a fit). $50\,\mathrm{Myr}$ is the youngest schematic isochrone in `common/data/isochrones/`. The question is whether the bend ages sit near $10\,\mathrm{Myr}$ or are already over before $50\,\mathrm{Myr}$.

## Notes

- CPU only.
- `08-03` calls every Upper Scorpius member $\ge 1\,\mathrm{mag}$ above the field main sequence a PMS / Hayashi–Henyey candidate. Bend ages are what support or cut that wording.

## Result

Hayashi-bend ages: $6.0\,\mathrm{Myr}$ at $1\,M_\odot$, $0.95\,\mathrm{Myr}$ at $2\,M_\odot$, $0.010\,\mathrm{Myr}$ at $5\,M_\odot$, and $6.7\times 10^{-4}\,\mathrm{Myr}$ at 13 and $15\,M_\odot$. The $1\,M_\odot$ surface-convection marker is $36\,\mathrm{Myr}$, so a $10\,\mathrm{Myr}$ association can still sit near the solar-mass bend and is already past it for $2\,M_\odot$ and above. The $50\,\mathrm{Myr}$ isochrone is past that $1\,M_\odot$ marker.

At $13\,M_\odot$ the cool edge moves from $\log T_{\mathrm{eff}} = 3.642$ at $Z = 0.008$ to $3.616$ at $Z = 0.03$. The $1\,M_\odot$ history never turns cooler by $0.05\,\mathrm{dex}$ after central hydrogen is exhausted. The $2$, $5$, and solar-$Z$ $13\,M_\odot$ runs do. The $15\,M_\odot$ file ends at $0.091\,\mathrm{Myr}$ with `center_h1` still $0.70$; its convection-zone marker is not hydrogen ignition.

Verdict: **support** for keeping the age comparison. The blanket Hayashi label on every Upper Scorpius star $\ge 1\,\mathrm{mag}$ above the field main sequence does not survive it.
