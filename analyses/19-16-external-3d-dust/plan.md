# 19-16-external-3d-dust

**Status:** exploration — SFD $E(B-V)$ vs Gaia $A_0$ / TGE (Bayestar deferred; Dataverse fetch blocked).

## Avenue

External dust map vs $A_G$ / TGE / $A_{0,\star}$.

## Goal

Compare Schlegel–Finkbeiner–Davis (SFD) $E(B-V)$ to handbook TGE $A_{0,\mathrm{TGE}}$ and GSP-Phot $A_{0,\star}$ on the `14-01` sample.

## First principle

Handbook TGE vs stellar $A_0$ (`14-01`).

## Second estimator

SFD $E(B-V)$ at each $(\ell,b)$, converted with a stated factor $A_{V,\mathrm{SFD}}=R_V\,E(B-V)$ ($R_V=3.1$) as a rough $A_0$ proxy. Residual vs $|b|$.

## Data

`14-01-tge-vs-stellar-extinction` cache; SFD FITS under `GAIA_DS_CACHE_ROOT/../dustmaps/sfd` (GitHub `kbarbary/sfddata` mirror; Harvard Dataverse DOI fetch returned 403).

## Reading

Large TV / correlation diverge between SFD and TGE/stellar, especially in the plane → **support**.

## Notes

- SFD is a 2D integrated map (not a 3D cube); Bayestar-style 3D remains a follow-on.
- Conversion $A_V=3.1\,E(B-V)$ is didactic, not a Gaia bandpass law.
- Optional deps: `uv sync --group dust`.

## Result

On `14-01` ($N\approx65$k): SFD–TGE corr **0.90**, SFD–stellar **0.58** (TGE–stellar 0.67). Residuals grow toward the plane. Verdict: **support**.
