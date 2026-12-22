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
            data_structure="DATAMODEL_STANDARD",  # INDIVIDUAL is deprecated (server 500)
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


# Columns kept from a MEAN_SPECTRUM_XP product (coefficients + fit hygiene).
XP_COLUMNS = (
    "source_id",
    "bp_n_parameters", "bp_n_measurements", "bp_n_rejected_measurements",
    "bp_standard_deviation", "bp_chi_squared", "bp_n_relevant_bases", "bp_relative_shrinking",
    "bp_basis_function_id", "bp_coefficients", "bp_coefficient_errors", "bp_coefficient_correlations",
    "rp_n_parameters", "rp_n_measurements", "rp_n_rejected_measurements",
    "rp_standard_deviation", "rp_chi_squared", "rp_n_relevant_bases", "rp_relative_shrinking",
    "rp_basis_function_id", "rp_coefficients", "rp_coefficient_errors", "rp_coefficient_correlations",
    "spec_proc_flag",
)


def fetch_mean_spectra_xp(
    source_ids,
    *,
    cache_dir,
    name: str = "xp",
    batch_size: int = 200,
    data_release: str = "Gaia DR4",
    retries: int = 3,
    verbose: bool = True,
):
    """Download XP mean-spectrum coefficients via DataLink, cached per batch.

    Returns one row per source with the BP/RP coefficient arrays stored as lists
    (Parquet-safe). Batches already on disk are reused, so a rerun resumes. Sources
    without an XP product are simply absent from the result.
    """
    import hashlib
    import time
    from pathlib import Path

    import numpy as np
    import pandas as pd
    from astroquery.gaia import Gaia

    cache = Path(cache_dir) / "xp_batches"
    cache.mkdir(parents=True, exist_ok=True)
    ids = [int(s) for s in source_ids]
    parts = []
    for start in range(0, len(ids), batch_size):
        batch = ids[start : start + batch_size]
        # Key the cache by the ids themselves so a reordered or resized request never
        # reuses a batch holding different sources.
        digest = hashlib.sha1(",".join(map(str, sorted(batch))).encode()).hexdigest()[:12]
        path = cache / f"{name}_{digest}_{len(batch)}.parquet"
        if path.is_file():
            parts.append(pd.read_parquet(path))
            continue
        for attempt in range(1, retries + 1):
            try:
                products = Gaia.load_data(
                    ids=batch,
                    data_release=data_release,
                    retrieval_type="MEAN_SPECTRUM_XP",
                    linking_parameter="SOURCE_ID",
                    data_structure="DATAMODEL_STANDARD",
                    verbose=False,
                )
                break
            except Exception as exc:  # noqa: BLE001 — archive hiccups are retried
                if attempt == retries:
                    raise
                if verbose:
                    print(f"  batch {start // batch_size}: {str(exc)[:120]} — retry {attempt}", flush=True)
                time.sleep(10 * attempt)
        rows = []
        for value in (products or {}).values():
            for item in value if isinstance(value, list) else [value]:
                table = item.to_table() if hasattr(item, "to_table") else item
                for row in table:
                    rec = {}
                    for col in XP_COLUMNS:
                        if col not in table.colnames:
                            continue
                        v = row[col]
                        if np.ndim(v):
                            rec[col] = np.ma.filled(np.ma.asarray(v, dtype=float), np.nan).tolist()
                        else:
                            rec[col] = None if np.ma.is_masked(v) else v.item() if hasattr(v, "item") else v
                    rows.append(rec)
        frame = pd.DataFrame(rows)
        frame.to_parquet(path, index=False)
        parts.append(frame)
        if verbose:
            print(f"  batch {start // batch_size}: {len(frame)}/{len(batch)} spectra", flush=True)
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=list(XP_COLUMNS))
