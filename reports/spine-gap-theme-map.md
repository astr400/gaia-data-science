# Spine-gap explorations (`21-*`)

Second-wave explorations for handbook gaps identified after the `20-*`
late-course pass. Modules reuse existing caches, return `support` / `cut`, and
stay out of `writeups/handbook/` until a later promotion decision. Tracker:
[`course-concept-roadmap.md`](course-concept-roadmap.md).

## Gaps → modules

| Id | Gap | Handbook target | Verdict |
| --- | --- | --- | --- |
| `21-01-pop-i-ii-chemo-kinematics` | Pop I/II Spec+kinematics | Parts 2.1 / 4.2 | **cut** |
| `21-02-abl-pulsator-pl` | ABL vs hard-cut P–L | Part 5.2 | **support** |
| `21-03-5d-membership-bridge` | 5D membership (from `19-06`) | Parts 3.2 / 3.4 | **support** |
| `21-04-moving-groups-readiness` | Moving-groups orphan (`08-02`) | Part III note | **support** |
| `21-05-design-weighted-densities` | Design weights ($p=0.01$) | Parts 1–2 / Open avenues | **support** |
| `21-06-remnant-catalogue-xmatch` | External remnant `source_id` join | Parts 2.2 / 5.3 | **support** (clean null) |
| `21-07-bayestar3d-dust` | Bayestar 3D vs SFD | Parts 3.1 / 4.4 | **cut** (maps missing) |

**Note for a later handbook PR:** Open avenues still cite $p=1400/786432$; design weights here use the 1% parent $p=7864/786432=0.01$.

## Cache pointers

| Cache | Used by |
| --- | --- |
| `12-01-ap-rvs-gspspec` + `01` PM join | `21-01` |
| `09-01-pulsators-cmd` | `21-02` |
| `07-open-cluster-cmd`, `08-03-young-association-cmd` | `21-03` |
| `03-volume-limited-cmd` | `21-04` |
| `01-poc-hr-diagram`, `03-volume-limited-cmd` | `21-05` |
| `data/remnant_source_ids.csv`, `16-01`, `01`, `03` | `21-06` |
| `14-01-tge-vs-stellar-extinction`, `dustmaps` | `21-07` |

## Verdicts

| Module | Key numbers | Note |
| --- | --- | --- |
| `21-01` | N_halo=32 281, N_disk=131 266; $v_{\mathrm{tan}}$ IQR ≈64/62; med $\|b\|$ halo *lower* than disk | GSP-Spec∩parent giants are selection-biased; $[\mathrm{M/H}]$ cut does **not** yield a hotter/high-$|b|$ Pop II signature here → **cut** |
| `21-02` | Cepheid/RR already poe-truncated (gain=0); ABL slopes diverge (RR $-2.01$→$-3.05$) | Estimator diverge on the teaching sample → **support** |
| `21-03` | Pleiades spread 1101; Upper Sco spread 2232 | Confirms `19-06`; handbook-ready $N(\theta)$ + CMD panels → **support** |
| `21-04` | Window N=2558; HDBSCAN overlap 285; tighter CMD vs random | Ready for a short Part III moving-groups note → **support** |
| `21-05` | TV≈0.045; peak $M_G$ 4.77→4.36 with $p=0.01$×completeness proxy | Shape diverge without claiming a true LF → **support** |
| `21-06` | 6 curated IDs; 0 hits on 1% parent/NSS/volume | Documented **clean null** (BH1/BH2/BH3 outside footprint) → **support** |
| `21-07` | SFD ok; Bayestar2019/2017 `.h5` missing under dust cache | Infrastructure-blocked (same class as `19-16` Dataverse) → **cut** |

## Handbook promotion recommendations

1. **`21-03` → promoted** into Parts 3.2 / 3.4 ($N(\theta)$ + window vs HDBSCAN).
2. **`21-02` → promoted** into Part 5.2 (ABL foil); Open avenues Tier 1 marked demonstrated.
3. **`21-05` → promoted** into Part 2.3; Open avenues $p$ fixed to $0.01$.
4. **`21-04` → promoted** as new Part 3.5 moving-groups chapter (with `08-02`).
5. **`21-06` → stay exploration** (clean null; useful beside `20-05`).
6. **`21-01` → not promoted** (Spec giants lack hotter/high-$|b|$ signal).
7. **`21-07` → blocked** (Bayestar `.h5` missing); SFD/`19-16` remains the dust baseline.
