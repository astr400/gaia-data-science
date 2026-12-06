"""Selection filters for interactive / cut-stack CMD exploration."""

from __future__ import annotations

import numpy as np
import pandas as pd

from gaia_common.sample import colour_uncertainty_mag


def apply_cmd_exploration_cuts(
    frame: pd.DataFrame,
    *,
    parallax_over_error_min: float = 10.0,
    ruwe_max: float | None = None,
    parallax_min_mas: float = 0.0,
    g_mag_max: float = 21.0,
    colour_error_max: float | None = 0.05,
    abs_b_min_deg: float = 0.0,
    bp_rp_min: float = -1.0,
    bp_rp_max: float = 5.0,
    require_ruwe: bool = False,
) -> pd.DataFrame:
    """Return a copy filtered by CMD-exploration sliders (Gaia ``gaia_source`` columns).

    Mass/radius ratios are not columns on ``gaia_source``; use quality, distance,
    photometry, and sky cuts that actually reshape the observed CMD.
    """
    out = frame
    mask = pd.Series(True, index=out.index)

    if "parallax_over_error" in out.columns:
        mask &= pd.to_numeric(out["parallax_over_error"], errors="coerce") >= parallax_over_error_min
    if "parallax" in out.columns:
        mask &= pd.to_numeric(out["parallax"], errors="coerce") > parallax_min_mas
    if "phot_g_mean_mag" in out.columns:
        mask &= pd.to_numeric(out["phot_g_mean_mag"], errors="coerce") <= g_mag_max
    if "bp_rp" in out.columns:
        colour = pd.to_numeric(out["bp_rp"], errors="coerce")
        mask &= colour.between(bp_rp_min, bp_rp_max)
    if "b" in out.columns and abs_b_min_deg > 0:
        mask &= pd.to_numeric(out["b"], errors="coerce").abs() >= abs_b_min_deg

    if colour_error_max is not None and {
        "phot_bp_mean_flux_over_error",
        "phot_rp_mean_flux_over_error",
    }.issubset(out.columns):
        bp = pd.to_numeric(out["phot_bp_mean_flux_over_error"], errors="coerce")
        rp = pd.to_numeric(out["phot_rp_mean_flux_over_error"], errors="coerce")
        cerr = colour_uncertainty_mag(bp.to_numpy(), rp.to_numpy())
        mask &= bp.gt(0) & rp.gt(0) & np.isfinite(cerr) & (cerr <= colour_error_max)

    if "ruwe" in out.columns:
        ruwe = pd.to_numeric(out["ruwe"], errors="coerce")
        if require_ruwe:
            mask &= ruwe.notna()
        if ruwe_max is not None:
            mask &= ruwe.isna() | (ruwe <= ruwe_max)

    return out.loc[mask].copy()
