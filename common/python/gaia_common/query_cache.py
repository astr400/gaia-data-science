"""One-shot ADQL fetches with on-disk cache (parquet + ADQL + sidecar JSON)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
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


# Upper bound of gaiadr4.gaia_source.random_index (MAX queried 2026-12).
RANDOM_INDEX_MAX = 2_000_033_275

SAMPLING_MODES = ("complete", "random_index_window", "strip", "cone_complete", "derived")


@dataclass
class SelectionFetch:
    """Result of :func:`fetch_selection`: rows plus how they were drawn."""

    frame: pd.DataFrame
    adql: str
    sampling_mode: str
    n_total: int | None
    n_total_is_estimate: bool
    random_index_hi: int | None

    @property
    def window_fraction(self) -> float:
        if self.random_index_hi is None:
            return 1.0
        return (self.random_index_hi + 1) / (RANDOM_INDEX_MAX + 1)

    def meta(self, name: str) -> dict[str, Any]:
        return {
            "name": name,
            "adql": self.adql,
            "n_rows": int(len(self.frame)),
            "sampling_mode": self.sampling_mode,
            "n_total": self.n_total,
            "n_total_is_estimate": self.n_total_is_estimate,
            "random_index_hi": self.random_index_hi,
            "window_fraction": self.window_fraction,
        }


def _count_cached(from_where: str, *, cache_dir: Path, name: str, verbose: bool) -> int | None:
    query = f"SELECT COUNT(*) AS n\n{from_where}"
    try:
        frame = fetch_adql_cached(query, cache_dir=cache_dir, name=f"{name}_count", verbose=verbose, prefer_sync=True)
    except Exception as exc:  # noqa: BLE001
        if verbose:
            print(f"  count failed for {name} ({exc}); estimating from a window", flush=True)
        return None
    return int(frame["n"].iloc[0])


def _window(column: str, lo: int, hi: int) -> str:
    return f"\n  AND {column} BETWEEN {lo} AND {hi}"


def _fetch_window_bands(
    select: str,
    from_where: str,
    *,
    column: str,
    hi: int,
    n_expected: int,
    rows_per_query: int,
    name: str,
    cache_dir: Path,
    verbose: bool,
) -> pd.DataFrame:
    # Public TAP aborts anonymous jobs at 60 s, and a TOP cap can switch the
    # planner off the random_index index, so fetch uncapped sub-bands instead.
    n_bands = max(1, -(-n_expected // rows_per_query))
    edges = [round(i * (hi + 1) / n_bands) for i in range(n_bands + 1)]
    parts = []
    for i in range(n_bands):
        adql = f"SELECT\n  {select}\n{from_where}{_window(column, edges[i], edges[i + 1] - 1)}"
        parts.append(fetch_adql_cached(adql, cache_dir=cache_dir, name=f"{name}_b{i:03d}", verbose=verbose))
    return pd.concat(parts, ignore_index=True)


def fetch_selection(
    select: str,
    from_where: str,
    *,
    name: str,
    cache_dir: Path,
    target_n: int,
    random_index_column: str = "s.random_index",
    n_total: int | None = None,
    probe_fraction: float = 0.01,
    try_count: bool = True,
    rows_per_query: int = 6000,
    verbose: bool = True,
) -> SelectionFetch:
    """Fetch a selection completely, or completely inside a ``random_index`` window.

    ``select`` is the column list (no ``SELECT``/``TOP``); ``from_where`` starts at
    ``FROM`` and must contain a ``WHERE``. Rows are never truncated by ``TOP``:
    ``COUNT(*)`` queries size the window, then every row in it is fetched in
    uncapped sub-bands. A ``random_index`` window of ``gaia_source`` is a uniform
    random subset, so the window count also estimates the selection total.
    """
    if n_total is None and try_count:
        n_total = _count_cached(from_where, cache_dir=cache_dir, name=name, verbose=verbose)
    estimate = n_total is None
    fetch = dict(
        column=random_index_column, rows_per_query=rows_per_query,
        name=name, cache_dir=cache_dir, verbose=verbose,
    )

    def summary_adql(hi: int | None) -> str:
        window = "" if hi is None else _window(random_index_column, 0, hi)
        return f"SELECT\n  {select}\n{from_where}{window}"

    if n_total is not None and n_total <= target_n:
        frame = _fetch_window_bands(
            select, from_where, hi=RANDOM_INDEX_MAX, n_expected=n_total, **fetch
        )
        return SelectionFetch(frame, summary_adql(None), "complete", n_total, False, None)

    fraction = min(1.0, target_n / n_total) if n_total else probe_fraction
    for _ in range(10):
        hi = max(0, int(fraction * (RANDOM_INDEX_MAX + 1)) - 1)
        fraction = (hi + 1) / (RANDOM_INDEX_MAX + 1)
        n_window = _count_cached(
            from_where + _window(random_index_column, 0, hi),
            cache_dir=cache_dir, name=f"{name}_w{hi}", verbose=verbose,
        )
        if n_window is None:
            raise RuntimeError(f"{name}: window count failed at random_index ≤ {hi}")
        if estimate:
            n_total = int(round(n_window / fraction))
        if fraction >= 1.0 or 0.6 * target_n <= n_window <= 1.4 * target_n:
            break
        fraction = min(1.0, fraction * target_n / max(n_window, 1))
    else:
        raise RuntimeError(f"{name}: could not size a random_index window for target {target_n}")

    frame = _fetch_window_bands(select, from_where, hi=hi, n_expected=n_window, **fetch)
    if fraction >= 1.0:
        return SelectionFetch(frame, summary_adql(None), "complete", len(frame), False, None)
    return SelectionFetch(frame, summary_adql(hi), "random_index_window", n_total, estimate, hi)


def write_simple_manifest(
    *,
    manifest_path: Path,
    output_parquet: Path,
    frame: pd.DataFrame,
    queries: list[dict[str, Any]],
    notes: str,
    table: str = "gaiadr4.gaia_source",
) -> None:
    """Manifest for one-shot caches; each query dict should carry ``sampling_mode``."""
    modes = sorted({q.get("sampling_mode", "unrecorded") for q in queries})
    payload = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "table": table,
        "sampling_modes": modes,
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
