"""GSP-Spec ``flags_gspspec`` hygiene helpers."""

from __future__ import annotations

import pandas as pd

# DR3/DR4 publish a long digit string; leading entries are the active quality
# bits. Trailing / unused slots are often ``9`` (not applicable). The handbook
# clean cut uses the first 13 characters with ``9`` treated as inactive.
_CLEAN_PREFIX = 13


def flags_gspspec_prefix(series: pd.Series) -> pd.Series:
    """Leading quality bits with ``9`` (N/A) mapped to ``0``."""
    s = series.astype(str).str.strip()
    return s.str.slice(0, _CLEAN_PREFIX).str.replace("9", "0", regex=False)


def flags_gspspec_clean(series: pd.Series) -> pd.Series:
    """True where the leading GSP-Spec quality bits are inactive or zero.

    Gaia documents each character as a raised quality bit (``0`` = ok). In DR4
    strings, ``9`` marks an unused / not-applicable slot. This helper takes the
    first 13 characters, maps ``9→0``, and requires an all-zero prefix — the
    conventional clean subset for Spec Kiel / Phot–Spec panels.

    Mg-selected ``ap_chem`` stars often carry non-zero leading bits (vbroad /
    KM-giant style flags); use :func:`flags_gspspec_mild` or plot unflagged
    with an explicit Sample Card note when the strict clean set is empty.
    """
    s = series.astype(str).str.strip()
    present = series.notna() & s.ne("") & s.str.lower().ne("nan") & s.str.lower().ne("none")
    prefix = flags_gspspec_prefix(series)
    return present & prefix.str.fullmatch(r"0+")


def flags_gspspec_mild(series: pd.Series, *, max_digit: int = 1) -> pd.Series:
    """Leading-bit cut allowing mild warnings (max digit ≤ ``max_digit``)."""
    s = series.astype(str).str.strip()
    present = series.notna() & s.ne("") & s.str.lower().ne("nan") & s.str.lower().ne("none")
    prefix = flags_gspspec_prefix(series)
    max_d = prefix.map(lambda x: max((int(c) for c in x), default=9))
    return present & (max_d <= max_digit)
