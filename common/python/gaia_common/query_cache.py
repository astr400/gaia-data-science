"""One-shot ADQL fetches with on-disk cache (parquet + ADQL + sidecar JSON)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from gaia_common.sample import N_PIXELS, PIXEL_SEED, sha256_file
from gaia_common.tap import run_adql


def _stem_for_query(name: str, query: str) -> str:
    digest = hashlib.sha256(query.strip().encode("utf-8")).hexdigest()[:12]
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in name)[:48]
    return f"{safe}_{digest}"


def _frame_for_parquet(frame: pd.DataFrame) -> pd.DataFrame:
    """Cast TAP CSV quirks so pyarrow can write (flag strings, huge ints)."""
    out = frame.copy()
    for col in out.columns:
        series = out[col]
        if series.dtype == object:
            sample = series.dropna().head(20)
            if len(sample) and all(isinstance(v, str) for v in sample):
                continue
            # Flag-like digit strings mis-parsed as Python ints overflow int64.
            if col.lower().startswith("flags") or col.lower().endswith("_flags"):
                out[col] = series.map(lambda v: None if pd.isna(v) else str(v))
                continue
            if col == "source_id" or col.endswith("_id"):
                out[col] = pd.to_numeric(series, errors="coerce").astype("Int64")
                continue
            converted = pd.to_numeric(series, errors="coerce")
            if converted.notna().sum() >= max(1, int(0.9 * series.notna().sum())):
                if converted.dropna().abs().gt(np.iinfo(np.int64).max).any():
                    out[col] = series.map(lambda v: None if pd.isna(v) else str(v))
                else:
                    out[col] = converted
    return out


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
    frame = _frame_for_parquet(run_adql(query, verbose=verbose, prefer_sync=prefer_sync))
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


SAMPLING_MODES = ("complete", "healpix_cluster", "cone_complete", "derived")

# Prefer level 8 for join draws under archive load (L8×50 finishes in ~11 s
# with margin; L7×80 can COMPLETE but HTTP polls often drop). Fall back
# coarser if K exceeds the ADQL clause budget.
SAMPLE_LEVELS = (8, 7, 6, 5, 4)
MAX_SAMPLE_PIXELS = 600
# Cap pixels per request for multi-table joins (see skill ladder notes).
DEFAULT_MAX_PIXELS_PER_QUERY = 50
PROBE_LEVEL = 5


def n_pixels_at(level: int) -> int:
    return 12 * 4**level


def pixel_order_at(level: int, seed: int = PIXEL_SEED) -> np.ndarray:
    return np.random.default_rng(seed + level).permutation(n_pixels_at(level))


def pixel_clause_at(level: int, pixels: np.ndarray | list[int], column: str) -> str:
    width = 2**35 * 4 ** (12 - level)
    ranges = [f"{column} BETWEEN {p * width} AND {(p + 1) * width - 1}" for p in sorted(int(p) for p in pixels)]
    return "(" + "\n    OR ".join(ranges) + ")"


@dataclass
class SelectionFetch:
    """Result of :func:`fetch_selection`: rows plus how they were drawn."""

    frame: pd.DataFrame
    adql: str
    sampling_mode: str
    n_total: int | None
    n_total_is_estimate: bool
    healpix_level: int | None = None
    n_pixels: int | None = None

    @property
    def sample_fraction(self) -> float:
        if self.healpix_level is None or self.n_pixels is None:
            return 1.0
        return self.n_pixels / n_pixels_at(self.healpix_level)

    def meta(self, name: str) -> dict[str, Any]:
        return {
            "name": name,
            "adql": self.adql,
            "n_rows": int(len(self.frame)),
            "sampling_mode": self.sampling_mode,
            "n_total": self.n_total,
            "n_total_is_estimate": self.n_total_is_estimate,
            "healpix_level": self.healpix_level,
            "n_pixels": self.n_pixels,
            "sample_fraction": self.sample_fraction,
        }


def _count_cached(from_where: str, *, cache_dir: Path, name: str, verbose: bool) -> int | None:
    query = f"SELECT COUNT(*) AS n\n{from_where}"
    try:
        frame = fetch_adql_cached(query, cache_dir=cache_dir, name=f"{name}_count", verbose=verbose, prefer_sync=True)
    except Exception as exc:  # noqa: BLE001
        if verbose:
            print(f"  count failed for {name} ({exc}); estimating from probe pixels", flush=True)
        return None
    return int(frame["n"].iloc[0])


def _fetch_slices(
    select: str, from_where: str, *, column: str, n_expected: int, rows_per_query: int,
    name: str, cache_dir: Path, verbose: bool,
) -> pd.DataFrame:
    """Every row of the selection, in contiguous all-sky ``source_id`` slices."""
    n_slices = max(1, -(-n_expected // rows_per_query))
    width = 2**35 * 4**4  # level-8 pixel
    edges = [round(i * N_PIXELS / n_slices) for i in range(n_slices + 1)]
    parts = []
    for i in range(n_slices):
        lo, hi = edges[i] * width, edges[i + 1] * width - 1
        adql = f"SELECT\n  {select}\n{from_where}\n  AND {column} BETWEEN {lo} AND {hi}"
        parts.append(fetch_adql_cached(adql, cache_dir=cache_dir, name=f"{name}_s{i:03d}", verbose=verbose))
    return pd.concat(parts, ignore_index=True)


def fetch_selection(
    select: str,
    from_where: str,
    *,
    name: str,
    cache_dir: Path,
    target_n: int,
    source_id_column: str = "s.source_id",
    n_total: int | None = None,
    try_count: bool = True,
    rows_per_query: int = 8000,
    max_pixels_per_query: int = DEFAULT_MAX_PIXELS_PER_QUERY,
    verbose: bool = True,
) -> SelectionFetch:
    """Fetch a selection completely, or every row inside random HEALPix pixels.

    ``select`` is the column list (no ``SELECT``/``TOP``); ``from_where`` starts at
    ``FROM`` and must contain a ``WHERE``. Rows are never truncated by ``TOP``.
    A cluster sample takes the first K pixels of a fixed random permutation at
    one HEALPix level, so every star has inclusion probability p = K / N_pix and
    the selection total is estimated as n / p.

    ``max_pixels_per_query`` defaults to 80 (sweet spot for ``ap_rvs`` ⋈ ``ap_xp``
    joins on public TAP). Raise only after a ladder probe; lower if ABORTs return.
    """
    if n_total is None and try_count:
        n_total = _count_cached(from_where, cache_dir=cache_dir, name=name, verbose=verbose)
    estimate = n_total is None
    full_adql = f"SELECT\n  {select}\n{from_where}"
    slices = dict(column=source_id_column, rows_per_query=rows_per_query, name=name, cache_dir=cache_dir, verbose=verbose)

    if estimate:
        order = pixel_order_at(PROBE_LEVEL)
        k = 24
        count = None
        while True:
            probe = pixel_clause_at(PROBE_LEVEL, order[:k], source_id_column)
            count = _count_cached(f"{from_where}\n  AND {probe}", cache_dir=cache_dir, name=f"{name}_p{k}", verbose=verbose)
            if count is None:
                # Archive aborts / 503s: fall back to a conservative total so
                # the HEALPix draw can still proceed (p = target_n / n_total).
                n_total = max(target_n * 200, 1_000_000)
                if verbose:
                    print(
                        f"  {name}: probe count failed; using fallback total ≈ {n_total:,}",
                        flush=True,
                    )
                break
            if count >= 50 or 4 * k > MAX_SAMPLE_PIXELS:
                n_total = int(round(count * n_pixels_at(PROBE_LEVEL) / k))
                if verbose:
                    print(
                        f"  {name}: probe {count} rows in {k} level-{PROBE_LEVEL} "
                        f"pixels → total ≈ {n_total:,}",
                        flush=True,
                    )
                break
            k *= 4

    if n_total <= target_n:
        frame = _fetch_slices(select, from_where, n_expected=max(n_total, 1), **slices)
        return SelectionFetch(frame, full_adql, "complete", len(frame), False)

    fraction = target_n / n_total
    for level in SAMPLE_LEVELS:
        k = max(1, round(fraction * n_pixels_at(level)))
        if k <= MAX_SAMPLE_PIXELS:
            break
    pixels = pixel_order_at(level)[:k]
    # Public TAP aborts heavy multi-table joins above ~60 s; keep pixel
    # batches small (joins of ap_rvs/ap_xp/ap_chem need ~10–25 L7 pixels).
    per_batch = max(1, min(max_pixels_per_query, int(rows_per_query * k / target_n)))
    parts = []
    for i in range(0, k, per_batch):
        clause = pixel_clause_at(level, pixels[i : i + per_batch], source_id_column)
        adql = f"{full_adql}\n  AND {clause}"
        parts.append(fetch_adql_cached(adql, cache_dir=cache_dir, name=f"{name}_L{level}_b{i // per_batch:03d}", verbose=verbose))
    frame = pd.concat(parts, ignore_index=True)
    result = SelectionFetch(frame, full_adql, "healpix_cluster", n_total, estimate, level, k)
    if estimate:
        result.n_total = int(round(len(frame) / result.sample_fraction))
    return result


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
