# 02-02-cmd-selection-bias — plan

## Learning goal

Quality cuts reshape who appears on the HR diagram (strict vs loose stacks on one parent sample).

## Goal

Show how quality cuts reshape the CMD: compare cut stacks on the same stratified POC sample family and quantify loss on faint MS, red dwarfs, and giants.

## Data

- Reuse `{GAIA_DS_CACHE_ROOT}/01-poc-hr-diagram/` (raw chunks + filtered parquet).
- Cut stacks: loose (raw / relaxed colour), POC baseline, strict (`parallax_over_error` + colour).
- Optional derived tables under `{GAIA_DS_CACHE_ROOT}/02-02-cmd-selection-bias/`.

## Sections

1. Load raw chunks and filtered sample; define cut stacks.
2. Side-by-side density CMDs.
3. Loss-fraction table by CMD region.
4. Notes: selection reshapes the diagram; not a luminosity function.

## Out of scope

New wholesale TAP download; extinction correction; claiming $L(M)$.

## Status

complete — exporter under `scripts/01_*.py`; figures gathered into course reader.
