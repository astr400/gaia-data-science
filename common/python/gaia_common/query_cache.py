"""One-shot ADQL fetches with on-disk cache (parquet + ADQL + sidecar JSON)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from gaia_common.sample import sha256_file
from gaia_common.tap import run_adql


def _stem_for_query(name: str, query: str) -> str:
    digest = hashlib.sha256(query.strip().encode("utf-8")).hexdigest()[:12]
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in name)[:48]
    return f"{safe}_{digest}"


def fetch_adql_cached(
    query: str,
    *,
    cache_dir: Path,
    name: str,
    verbose: bool = True,
    prefer_sync: bool = False,
) -> pd.DataFrame:
    """Run ADQL once; cache under ``cache_dir/quests/`` keyed by name+query hash."""
    quests = cache_dir / "quests"
    quests.mkdir(parents=True, exist_ok=True)
    stem = _stem_for_query(name, query)
    parquet_path = quests / f"{stem}.parquet"
    if parquet_path.is_file():
        if verbose:
            print(f"[cache hit] {parquet_path.name}", flush=True)
        return pd.read_parquet(parquet_path)

    if verbose:
        print(f"[quest] {name} → TAP …", flush=True)
    frame = run_adql(query, verbose=verbose, prefer_sync=prefer_sync)
    tmp = quests / f"{stem}.parquet.tmp"
    frame.to_parquet(tmp, index=False)
    tmp.replace(parquet_path)
    (quests / f"{stem}.adql").write_text(query.strip() + "\n", encoding="utf-8")
    meta = {
        "cached_utc": datetime.now(timezone.utc).isoformat(),
        "name": name,
        "n_rows": int(len(frame)),
        "parquet": parquet_path.name,
        "sha256": sha256_file(parquet_path),
        "columns": list(frame.columns),
    }
    (quests / f"{stem}.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    if verbose:
        print(f"  cached → {parquet_path.name} ({len(frame)} rows)", flush=True)
    return frame


def write_simple_manifest(
    *,
    manifest_path: Path,
    output_parquet: Path,
    frame: pd.DataFrame,
    queries: list[dict[str, Any]],
    notes: str,
    table: str = "gaiadr4.gaia_source",
) -> None:
    """Minimal manifest for non-stratified / cone / cut-stack caches."""
    payload = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "table": table,
        "n_rows": int(len(frame)),
        "parquet": output_parquet.name,
        "sha256": sha256_file(output_parquet) if output_parquet.is_file() else None,
        "columns": list(frame.columns),
        "queries": queries,
        "notes": notes,
        "credits": (
            "This work has made use of data from the European Space Agency (ESA) "
            "mission Gaia (https://www.cosmos.esa.int/gaia), processed by the Gaia "
            "Data Processing and Analysis Consortium (DPAC)."
        ),
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
