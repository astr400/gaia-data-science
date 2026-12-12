# Valency literature audit — Part IV

Date: 2026-12-06. Access: CLI bridge. Protocol: [valency-handbook-research](../.cursor/skills/valency-handbook-research/SKILL.md). Master: [valency-handbook-research.md](valency-handbook-research.md).

Claims from live `writeups/handbook/ch41`–`ch43`. Heavy **DR3 proxy** tagging expected.

## 4.1 Extinction-corrected CMDs (`ch41_extcorr`)

**Claims.** Per-star catalogue $A_G$ / $E(BP-RP)$ tighten sequences; multimodality consistent with pipeline priors; requiring published extinction is a selection ($N=12{,}000$ teaching subsample).

| Paper | Tag | Why |
| --- | --- | --- |
| Danielski et al. 2018 — Empirical Gaia $G$-band extinction coefficient (`1802.01670`) | supports | Grounds catalogue $A_G$ as a calibrated product, not a free dust map. |
| Everall & Boubert 2022 (`2111.04127`) | supports | Selection-function warning when requiring published labels. |
| Castro-Ginard et al. 2023 SF (`2303.17738`) | supports | Subsample cuts reshape who has extinction. |
| GSP-Spec extinctions catalogue (`2606.03541`) | nuance / DR3–DR4 | Alternate extinction product; Open avenue. |
| EDR3 colour corrections (`2101.07409`) | nuance | Photometric systematics after dereddening. |

**Cite actions.** **Add now:** Danielski2018. Cross-cite Everall2022 already in refs.

## 4.2 Phot vs Spec (`ch42_phot_vs_spec`)

**Claims.** GSP-Phot vs GSP-Spec organise CMD/Kiel; median $[\mathrm{M/H}]_{\mathrm{Phot}}-[\mathrm{M/H}]_{\mathrm{Spec}}=+0.05$ dex on clean Spec $N=421$ (post-rebuild); Andrae2023 / RecioBlanco2023 already cited.

| Paper | Tag | Why |
| --- | --- | --- |
| Andrae et al. 2023 GSP-Phot (`2206.06138` / A&A) | supports | Already cited — **DR3 proxy**. |
| Recio-Blanco et al. 2023 GSP-Spec (`2206.05541` / A&A) | supports | Already cited — **DR3 proxy**. |
| Gaia-ESO vs GSP-Spec comparative (`2407.04204`) | nuance | External check on Spec metallicities. |
| Disc RGB/RC with GSP-Spec (`2402.01522`) | nuance | Population structure with Spec labels. |
| Metal-poor GSP-Spec improvements (`2212.11639`) | nuance | Known Spec failure modes. |

**Cite actions.** None required for pipeline papers; optional later: GaiaESO2024 comparative if prose expands on external validation.

## 4.3 RVS chemistry (`ch43_rvs_chemistry`)

**Claims.** Mg/Si ($\alpha$) vs Ni (iron-peak) under bright/cool high-S/N selection; TGE vs stellar $A_0$ estimator disagreement; RecioBlanco2023 / Delchambre2023 already available.

| Paper | Tag | Why |
| --- | --- | --- |
| Recio-Blanco et al. 2023 GSP-Spec / RVS | supports | Already cited — abundances + flags. |
| Delchambre et al. 2023 Apsis non-stellar / TGE-adjacent | supports | Already cited — map products. |
| Gaia+APOGEE extinction (`2601.10595`) | nuance | External dust vs catalogue $A_0$. |
| Mg/Ca characterisation libraries (`2302.03979`) | nuance | Element-specific systematics. |

**Cite actions.** None required; Open avenue already points at fuller `ap_chem` sets and external 3D dust.

## Cite summary (Part IV)

| Key | Action |
| --- | --- |
| Danielski2018 | add now → 4.1 |
| Andrae2023 / RecioBlanco2023 / Delchambre2023 / Everall2022 | already cited |
| External Spec validation (`2407.04204`) | later |
