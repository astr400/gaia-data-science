# Valency literature audit — Part III

Date: 2026-12-06. Access: CLI bridge (`scripts/valency_mcp_bridge.py`). Protocol: [valency-handbook-research](../.cursor/skills/valency-handbook-research/SKILL.md). Master index: [valency-handbook-research.md](valency-handbook-research.md).

Claims from live `writeups/handbook/ch31`–`ch34`.

## 3.1 Dust (`ch31_dust`)

**Claims.** Plane ($|b|<10^\circ$, $N=96{,}100$) redder/more scattered than high latitude ($|b|>50^\circ$, $N=13{,}713$); sightline geometry before per-star $A_G$.

| Paper | Tag | Why |
| --- | --- | --- |
| Chen et al. 2019 — 3D dust reddening maps of the Galactic plane (`1807.02241`) | supports | Plane dust structure; motivates plane vs pole diverge. |
| High-latitude extinction quantification (`2311.03199`) | supports | Poles are not extinction-free; handbook still contrasts relative scatter. |
| Gaia+APOGEE high-fidelity extinction (`2601.10595`) | nuance | Per-star curves; Open avenue vs TGE/stellar $A_0$. |
| Open-cluster differential reddening (`2608.13313`) | out of scope | Cluster-specific; Part 3.2 adjacent. |

**Gaps.** Few papers use the exact $|b|$ splits of the Sample Card; literature is map- or star-based.

**Cite actions.** **Add now:** Chen2019 for plane reddening context.

## 3.2 Open clusters (`ch32_clusters`)

**Claims.** Heuristic Pleiades membership $\approx 1{,}097$; didactic solar-[Fe/H] overlays 50–150 Myr (not $\chi^2$ fits); same tracks fail on mixed-age volume field ($N=21{,}964$).

| Paper | Tag | Why |
| --- | --- | --- |
| Alfonso & García-Varela 2023 — Gaia astrometric view of Pleiades/Praesepe/Blanco 1 (`2304.00164`) | supports | Modern Gaia membership / astrometric cluster view. |
| Heyl et al. 2021 — Reconstructing the Pleiades with Gaia EDR3 (`2110.03837`) | supports | Volume reconstruction / membership honesty. |
| Benchmarking Apsis with Hyades/Pleiades (`2306.03132`) | nuance | Pipeline params on clusters; Part IV adjacent. |
| Empirical isochrone colour corrections (`2411.12987`) | nuance | Supports “overlays ≠ fits” caution. |

**Cite actions.** **Add now:** Alfonso2023 (or Heyl2021) for Pleiades Gaia membership framing.

## 3.3 White dwarfs (`ch33_white_dwarfs`)

**Claims.** Local photometric box $N=801$; DA/DB and Q-branch need larger/typed samples; Tremblay2019 / Babusiaux2018 already cited.

| Paper | Tag | Why |
| --- | --- | --- |
| Tremblay et al. 2019 (`1908.00370` / Nature) | supports | Already cited — crystallisation pile-up. |
| Gaia cooling anomaly / ultramassive WDs (`1905.12710`, `2001.04483`) | nuance | Physics beyond the local box demo. |
| Cooling of massive WDs from EDR3 (`2110.00598`) | nuance | Sample-size diverge language. |

**Cite actions.** None required; Tremblay2019 + Babusiaux2018 suffice.

## 3.4 Young stars (`ch34_young`)

**Claims.** Upper Sco $N=3{,}010$ members; $1{,}304$ ≥1 mag above truncated ridge ($1{,}231$ cool/faint, $5$ hot/bright); MESA bend ages order-of-magnitude only; Hayashi/Henyey/Paxton already cited.

| Paper | Tag | Why |
| --- | --- | --- |
| Luhman & Esplin 2020 — Refining Upper Sco census with Gaia (`2005.10128`) | supports | Gaia association census; ~10 Myr / ~145 pc context. |
| Sco-Cen PMS with Gaia DR2 (`1810.01517`) | supports | PMS locus above field MS. |
| Upper Sco star-formation history / kinematics (`2205.01735`, `2107.08057`) | nuance | Substructure; handbook stays observational bins. |

**Cite actions.** **Add now:** Luhman2020 for Upper Sco Gaia census.

## Cite summary (Part III)

| Key | Action |
| --- | --- |
| Chen2019 | add now → 3.1 |
| Alfonso2023 | add now → 3.2 |
| Luhman2020 | add now → 3.4 |
| Tremblay2019 / Babusiaux2018 / Hayashi / Henyey / Paxton | already cited |
