"""Gaia DataLink probes (XP mean spectra, etc.)."""

from __future__ import annotations

from typing import Any


def probe_mean_spectrum_xp(
    source_ids: list[int],
    *,
    data_release: str = "Gaia DR4",
    timeout_note: bool = True,
) -> dict[str, Any]:
    """Try ``MEAN_SPECTRUM_XP`` via astroquery; return a status dict (no raise)."""
    result: dict[str, Any] = {
        "retrieval_type": "MEAN_SPECTRUM_XP",
        "data_release": data_release,
        "n_requested": len(source_ids),
        "ok": False,
        "status_code": None,
        "n_products": 0,
        "error": None,
    }
    try:
        from astroquery.gaia import Gaia
    except ImportError as exc:
        result["error"] = f"astroquery.gaia unavailable ({exc})"
        return result
    try:
        datalink = Gaia.load_data(
            ids=list(source_ids),
            data_release=data_release,
            retrieval_type="MEAN_SPECTRUM_XP",
            linking_parameter="SOURCE_ID",
            data_structure="INDIVIDUAL",
        )
    except Exception as exc:  # noqa: BLE001 — probe must not raise
        msg = str(exc)
        result["error"] = msg[:500]
        if "503" in msg:
            result["status_code"] = 503
        return result
    if not datalink:
        result["error"] = "empty datalink response"
        return result
    result["ok"] = True
    result["status_code"] = 200
    result["n_products"] = len(datalink)
    result["product_keys"] = [str(k) for k in list(datalink.keys())[:20]]
    if timeout_note:
        result["note"] = "DataLink reachable; products not expanded in this probe."
    return result
