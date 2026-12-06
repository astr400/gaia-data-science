"""GSP-Spec ``flags_gspspec`` hygiene helpers."""

from __future__ import annotations

import pandas as pd


def flags_gspspec_clean(series: pd.Series) -> pd.Series:
    """True where ``flags_gspspec`` is present and every character is ``0``.

    Gaia DR3/DR4 document the string as raised quality bits; all-zero is the
    conventional clean subset for Spec chemistry / Kiel panels.
    """
    s = series.astype(str).str.strip()
    present = series.notna() & s.ne("") & s.str.lower().ne("nan") & s.str.lower().ne("none")
    return present & s.str.fullmatch(r"0+")
