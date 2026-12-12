# Gaia Data Analysis Handbook

Single PDF: [`main.pdf`](main.pdf) — seven Arabic parts with `N.M` sections.

| Part | Theme | Chapters |
| --- | --- | --- |
| 1 | Foundations & sample hygiene | `ch11_parent_sample` … `ch14_clean_cmd` |
| 2 | Populations & binaries | `ch21_sequences`, `ch22_binaries`, `ch23_volume_bias` |
| 3 | Galactic context & benchmarks | `ch31_dust` … `ch34_young` |
| 4 | Stellar parameters & chemistry | `ch41_extcorr`, `ch42_phot_vs_spec`, `ch43_rvs_chemistry` |
| 5 | Time-domain & variability | `ch51_variability`, `ch52_pulsators`, `ch53_nss_overlap` |
| 6 | Findings and outlook | `conclusion`, `coda` (§6.1--6.4) |
| 7 | Appendices | `chA_glossary`, `chB_adql_manifest`, `chC_figure_map`, References |

Each science section: **Concept → Terms & DR4 columns → Mathematics → Sample Card → Gaia analysis → Key findings** (beats are hang `\paragraph`, not TOC entries).
TOC also lists Abstract and Introduction (with five frontmatter topics).

```bash
uv run build-handbook
uv run build-handbook --clean
```

House style: [`../../STYLE.md`](../../STYLE.md). TeX guide: [`../../common/tex/style-guide.md`](../../common/tex/style-guide.md).
