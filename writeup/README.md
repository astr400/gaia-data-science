# Gaia Data Analysis Handbook

Single PDF: [`main.pdf`](main.pdf) — five parts with Arabic `N.M` sections, plus glossary / ADQL / figure-map appendices.

| Part | Theme | Chapters |
| --- | --- | --- |
| I | Foundations & sample hygiene | `ch11_parent_sample` … `ch14_clean_cmd` |
| II | Populations & binaries | `ch21_sequences`, `ch22_binaries`, `ch23_volume_bias` |
| III | Galactic context & benchmarks | `ch31_dust` … `ch34_young` |
| IV | Stellar parameters & chemistry | `ch41_extcorr`, `ch42_phot_vs_spec`, `ch43_rvs_chemistry` |
| V | Time-domain & variability | `ch51_variability`, `ch52_pulsators`, `ch53_nss_overlap` |

Each section: **Concept → Terms & DR4 columns → Mathematics → Sample Card → Gaia analysis → Key findings**.
After Part V: **Key analyses → Conclusion → Open avenues**, then the boundaries coda.

```bash
uv run build-writeup
uv run build-writeup --clean
```

House style: [`../STYLE.md`](../STYLE.md). TeX guide: [`../common/tex/style-guide.md`](../common/tex/style-guide.md).
