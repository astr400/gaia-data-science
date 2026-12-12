# Sibling-course theme map (`22-*`)

Survey of freshly pulled [astro-psets](https://github.com/astr400/astro-psets)
and [astro-study](https://github.com/astr400/astro-study) against the Gaia
handbook spine (`01`–`17`) and explorations `18`–`21`. Modules stay out of
`writeups/handbook/` until a later promotion decision. Tracker:
[`course-concept-roadmap.md`](course-concept-roadmap.md).

## Already covered (do not re-explore)

| Theme | Sibling home | Gaia home |
| --- | --- | --- |
| Absolute mag / CMD hygiene | Weeks 1–3 | Parts 1–2 |
| RUWE / NSS / EB unresolved channels | Week 3; PS05 orbit language | `05`, `09-02`, `16`, `20-05`, `ch22`/`ch53` |
| Dust / reddening | Week 11; PS04 | `06`, `10`, `14` (`21-07` Bayestar **cut**) |
| PMS Hayashi / Henyey | Weeks 11–12 | `08-03`, `18-04`, `20-02` |
| Evolutionary ridges / high-mass | Weeks 13–15; PS03 MESA | `20-01`, `09-03`, `20-04` |
| WD cooling sequence | Week 16; PS05 | `08-01`, `20-03` |
| Pulsators / ABL | Week 10 | `09-01`, `21-02` |
| Pop I/II chemo-kinematics | PS04 metallicity language | `21-01` (**cut**) |

## Soft gaps → `22-*` modules

| Id | Sibling pointer | Gaia lever | Support criterion |
| --- | --- | --- | --- |
| `22-01-named-star-space-motion` | PS02 midterm Tau Ceti | DR4 astrometry+RV → $d$, $\mu$, $v_r$, $v_t$, $v_{\mathrm{tot}}$, UVW vs field | Named stars recovered; Tau Ceti space speed within field distribution; UVW panel readable |
| `22-02-40eri-wd-mass-radius` | PS05 40 Eri B | Resolve A/B/C; dynamical masses from published orbit + Gaia $\varpi$; $R$ from $L$/$T_{\mathrm{eff}}$; mass–volume vs Sirius B | Components identified; $M_B$, $R_B$ finite; $MV$ product reported |
| `22-03-wide-resolved-binaries` | Week 3 visual / CPM cell | Volume CPM pairs vs RUWE-excess / NSS unresolved | CPM $N\ge 200$; RUWE$>1.4$ fraction ≪ unresolved channel |
| `22-04-thick-disk-host-locus` | PS04 TOI-561 | Host in GSP-Spec+[M/H]+kinematics (no MESA ages) | Host recovered; low-[M/H] / high-$|v|$ relative to Spec giants |
| `22-05-eb-nss-ruwe-matrix` | Week 3 classification table | EB ∩ NSS ∩ RUWE rates on existing caches | Overlap matrix non-degenerate; EB–RUWE and EB–NSS fractions diverge |

## Out of scope (fence)

- Planck / Saha / atmospheres (PS01–PS02; Weeks 4–5).
- Jeans / disk-formation analytics (PS04 theory).
- SN light curves; NS / BH polytropes; naming stellar-mass BHs (PS05; Week 16).
- New MESA $Z$-grid ages (PS03 / PS04 TOI-561 isochrones).
- All-sky WD DA/DB and IR/ground-spec calibration (Open avenues Tier 3).
- Editing sibling repos.

## Cache pointers

| Cache | Used by |
| --- | --- |
| `01-poc-hr-diagram` field parent | `22-01`, `22-03`, `22-05` backdrop |
| `03-volume-limited-cmd` | `22-02`, `22-03` |
| TAP cone / `source_id` quests under each analysis `cache_dir` | `22-01`, `22-02`, `22-04` |
| `12-01-ap-rvs-gspspec` | `22-04` |
| `15-01-variability-census` | `22-05` |
| `16-01-nss-solution-census` → `nss_all_types.parquet` | `22-03`, `22-05` |

## Verdicts

| Module | Verdict | Note |
| --- | --- | --- |
| `22-01` | **support** | 5/5 teaching stars in 100 pc; Tau Ceti $v_{\rm tot}\approx 37$ km/s (midterm Hα $v_r$); UVW panel vs field |
| `22-02` | **support** | A/B/C identified (B often lacks Gaia $\varpi$); $M_B\approx 0.49\,M_\odot$, $R_B\approx 0.012\,R_\odot$; $MV_B/MV_{\rm Sirius\,B}\approx 1.55$ |
| `22-03` | **support** | $N_{\rm CPM}=5445$; RUWE$>1.4$ fraction 0.058 (CPM) vs 0.80 (NSS cand) / 0.15 (volume) |
| `22-04` | **support** | TOI-561 recovered with GSP-Spec $[\mathrm{M/H}]\approx -0.26$ (below giant median $-0.12$); soft thick-disk prior only |
| `22-05` | **support** | EB $N=6037$; RUWE$>1.4$ frac 0.027 vs EB∩NSS frac 0.311 (channels diverge) |

## Handbook promotion recommendations

Defer until a dedicated promote pass. Strongest handbook fits if promoted later:

1. **`22-01`** → short pedagogy note near Part 3.5 / kinematics (named-star bridge).
2. **`22-02`** → Part 3.3 WD chapter exemplar (mass–volume), not another LF.
3. **`22-03`** → Part 2.2 binary taxonomy (visual/CPM cell).
4. **`22-05`** → Part 5.3 / Week 3 classification matrix.
5. **`22-04`** → optional Spec aside; avoid claiming a MESA age.
