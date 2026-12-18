# Companion explorations (`18-*` / `19-*`)

Exploration modules that test Open-avenue contrasts. Figures stay under
`analyses/` unless a **supported** panel was re-exported by a handbook companion
exporter into the spine (see [course-concept-roadmap.md](course-concept-roadmap.md)).

Skill: [gaia-ml-exploration](../.cursor/skills/gaia-ml-exploration/SKILL.md).

| Analysis id | Avenue | Verdict | One-line result | Spine-promoted |
| --- | --- | --- | --- | --- |
| `18-01-kinematic-density` | Hyades-like window vs HDBSCAN | support | Box and density labels share almost no members on the volume sample | no |
| `18-02-abundance-mixture` | $[\mathrm{Mg/Fe}]$ cut vs mixture | support | Soft mixture disagrees with hard Mg cut on $\sim 25\%$ of rows | no |
| `18-03-variability-separator` | Logistic vs small net | support | Predictions differ on $\sim 10\%$ of holdout | no |
| `18-04-mesa-envelopes` | MESA cool edge vs Upper Sco | support | $\sim 10\,\mathrm{Myr}$ comparison age still meets solar-mass bend | no |
| `19-01-healpix-block-cv` | 1.1 HEALPix block CV | support | Block AUC std rises vs random splits | no |
| `19-02-parent-design-variance` | Parent draw design | support | 50 seeds: plane-fraction design effect $\approx 390$ (pixel packs) vs RUWE $\approx 1.6$; `source_id` window spans $0$–$1$ | no (paper Figs 2–3) |
| `19-03-volume-vs-mag-lf` | Volume vs mag vs S/N LF | support | TV(volume, magnitude) $=0.85$ | yes → §2.3 / `03` |
| `19-04-binary-xd-gmm` | Hard vs soft binary proxy | support | Hard/soft disagree $17\%$ | yes → §2.2 / `05` |
| `19-05-blended-anomaly` | Anomaly post-`blended` | support | $78\%$ of top anomalies unflagged | no |
| `19-06-cluster-5d-membership` | 5D HDBSCAN membership | support | Upper Sco $N$ spread $2232$ | yes → §3.4 / `08-03` |
| `19-07-deredden-leakage` | Deredden circularity | **cut** | Leaky AUC gain only $+0.017$ | no (cut) |
| `19-08-spec-propensity-ipw` | Spec propensity + IPW | support | IPW shifts mean residual vs complete-case | no |
| `19-09-delta-a0-physics` | Physics-informed $\Delta A_0$ | support | Constrained positive-$\Delta$ frac $0.58\to 0.13$ | no |
| `19-10-apchem-more-elements` | Ca/Ti `ap_chem` teaser | support | Ti weakly tracks Mg; Si still cleaner | no |
| `19-11-variability-latitude-shortcut` | $(l,b)$ shortcut ablation | **cut** | CMD+period dominate latitude | no (cut) |
| `19-12-nss-mnar-tabular` | NSS MNAR tabular | support | Imputing null RUWE fabricates Orbital high-RUWE rate | no |
| `19-13-nss-uncapped-mix` | Capped vs $n_{\mathrm{total}}$ mix | support | TV $=0.61$; Orbital $\sim 79\%$ of abundance | yes → §5.3 / `16` |
| `19-14-cmd-population-sbi` | Toy SBI population hinge | support | $f_b$ MAE $0.31\to 0.06$ on sims (not field ages) | no |
| `19-15-datalink-xp-rvs-epoch` | DataLink / `xp_summary` | support | DataLink 503; TAP `xp_summary` fallback | no |
| `19-16-external-3d-dust` | External SFD vs Gaia $A_0$ | support | SFD–TGE corr $0.90$; vs star $0.58$ | yes → §4.4 / `14` |

## Spine promotions (re-export path)

| Handbook section | Exporter | Dest figure |
| --- | --- | --- |
| 2.2 Unresolved binaries | `05-ruwe-binary-cmd` | `ruwe_hard_vs_soft.png` |
| 2.3 Volume bias | `03-volume-limited-cmd` | `volume_mg_lf_estimators.png` |
| 3.4 Young stars | `08-03-young-association-cmd` | `young_window_vs_hdbscan.png` |
| 4.4 Map vs stellar | `14-01-tge-vs-stellar-extinction` | `tge_sfd_vs_gaia.png` |
| 5.3 NSS overlap | `16-01-nss-solution-census` | `nsscensus_abundance.png` |

Cut verdicts (`19-07`, `19-11`) stay out of the PDF except as one-line Open-avenue notes.
