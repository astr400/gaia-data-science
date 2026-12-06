# 17-01-ap-chem-multi-element

**Status:** complete — Phase-10 multi-element chemistry (α vs iron-peak).

## Goal

Show chemical-evolution fundamentals on Gaia GSP-Spec abundances: Mg and Si
as α tracers versus Ni as an iron-peak tracer. Same-star compare makes the
enrichment channels **diverge**.

## Data

- `gaiadr4.ap_chem` ⋈ `gaiadr4.ap_rvs` ⋈ `gaiadr4.gaia_source`
- Require published Mg, Si, and Ni; quality family $(\mathrm{parallax\_over\_error})\ge 10$

## Deliverables

1. Chemical planes $[X/\mathrm{Fe}]$ vs $[\mathrm{M/H}]$ for Mg, Si, Ni.
2. Si vs Mg (α track) and Ni vs Mg (iron-peak diverge).
3. CMD coloured by Si and Ni.
4. Course-reader chapter `ch51_chemelem`.

## Out of scope

Full twenty-element census; DataLink RVS spectra; claiming true birth abundances.
