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

from gaia_common.sample import (
    HEALPIX_LEVEL,
    N_PIXELS,
    PIXEL_SEED,
    pixel_order,
    sha256_file,
)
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
    retries: int = 4,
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
    frame = _frame_for_parquet(
        run_adql(query, verbose=verbose, prefer_sync=prefer_sync, retries=retries)
    )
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
# with margin; L7×80 can COMPLETE but HTTP polls often drop).
SAMPLE_LEVELS = (8, 7, 6, 5, 4)
# Probe COUNT budget (not the science-sample pixel list size).
MAX_PROBE_PIXELS = 600
# Max total selected pixels for target_n auto-draws. Large enough for a 1%
# level-8 list (7,864); per-request size stays DEFAULT_MAX_PIXELS_PER_QUERY.
MAX_SAMPLE_PIXELS = 8_000
# Cap pixels per request for multi-table joins (see skill ladder notes).
DEFAULT_MAX_PIXELS_PER_QUERY = 50
PROBE_LEVEL = 5
# Shared handbook sky fraction (matches sample.ONE_PERCENT_N_PIXELS / N_PIXELS).
ONE_PERCENT_SKY_FRACTION = 0.01


def n_pixels_at(level: int) -> int:
    return 12 * 4**level


def pixel_order_at(level: int, seed: int = PIXEL_SEED) -> np.ndarray:
    """Permutation at ``level``. Level 8 matches :func:`sample.pixel_order`."""
    if level == HEALPIX_LEVEL:
        return pixel_order(seed)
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


def _fetch_source_id_range(
    select: str,
    from_where: str,
    *,
    column: str,
    lo: int,
    hi: int,
    name: str,
    cache_dir: Path,
    verbose: bool,
    min_width: int,
) -> pd.DataFrame:
    """Fetch one ``source_id`` BETWEEN range; on UWS ABORT, split the range."""
    adql = f"SELECT\n  {select}\n{from_where}\n  AND {column} BETWEEN {lo} AND {hi}"
    try:
        return fetch_adql_cached(
            adql, cache_dir=cache_dir, name=name, verbose=verbose, retries=2
        )
    except Exception as exc:  # noqa: BLE001
        span = hi - lo + 1
        if not _is_uws_abort(exc) or span <= min_width:
            raise
        mid = lo + span // 2
        if verbose:
            print(
                f"  UWS ABORT on {column} [{lo}, {hi}] ({name}); "
                f"splitting at {mid}",
                flush=True,
            )
        left = _fetch_source_id_range(
            select,
            from_where,
            column=column,
            lo=lo,
            hi=mid - 1,
            name=f"{name}_a",
            cache_dir=cache_dir,
            verbose=verbose,
            min_width=min_width,
        )
        right = _fetch_source_id_range(
            select,
            from_where,
            column=column,
            lo=mid,
            hi=hi,
            name=f"{name}_b",
            cache_dir=cache_dir,
            verbose=verbose,
            min_width=min_width,
        )
        return pd.concat([left, right], ignore_index=True)


def _fetch_slices(
    select: str, from_where: str, *, column: str, n_expected: int, rows_per_query: int,
    name: str, cache_dir: Path, verbose: bool,
) -> pd.DataFrame:
    """Every row of the selection, in contiguous all-sky ``source_id`` slices."""
    # Prefer finer slices for dense selections (volume sphere); abort-halve if needed.
    n_slices = max(1, -(-n_expected // rows_per_query))
    width = 2**35 * 4**4  # level-8 pixel
    min_width = width  # do not split below one level-8 pixel
    edges = [round(i * N_PIXELS / n_slices) for i in range(n_slices + 1)]
    parts = []
    for i in range(n_slices):
        lo, hi = edges[i] * width, edges[i + 1] * width - 1
        parts.append(
            _fetch_source_id_range(
                select,
                from_where,
                column=column,
                lo=lo,
                hi=hi,
                name=f"{name}_s{i:03d}",
                cache_dir=cache_dir,
                verbose=verbose,
                min_width=min_width,
            )
        )
    return pd.concat(parts, ignore_index=True)


def _is_uws_abort(exc: BaseException) -> bool:
    return "ABORTED" in str(exc).upper()


def _fetch_healpix_batch(
    full_adql: str,
    *,
    level: int,
    pixels: np.ndarray,
    column: str,
    name: str,
    cache_dir: Path,
    verbose: bool,
) -> pd.DataFrame:
    """Fetch one pixel batch; on UWS ABORT, halve pixels and retry sub-batches."""
    pixels = np.asarray(pixels, dtype=np.int64)
    if len(pixels) == 0:
        return pd.DataFrame()
    clause = pixel_clause_at(level, pixels, column)
    adql = f"{full_adql}\n  AND {clause}"
    try:
        # Few same-size retries: ABORT should shrink, not hammer the same clause.
        return fetch_adql_cached(
            adql, cache_dir=cache_dir, name=name, verbose=verbose, retries=2
        )
    except Exception as exc:  # noqa: BLE001
        if not _is_uws_abort(exc) or len(pixels) <= 1:
            raise
        mid = max(1, len(pixels) // 2)
        if verbose:
            print(
                f"  UWS ABORT on {len(pixels)} pixels ({name}); "
                f"halving → {mid} + {len(pixels) - mid}",
                flush=True,
            )
        left = _fetch_healpix_batch(
            full_adql,
            level=level,
            pixels=pixels[:mid],
            column=column,
            name=f"{name}_h0",
            cache_dir=cache_dir,
            verbose=verbose,
        )
        right = _fetch_healpix_batch(
            full_adql,
            level=level,
            pixels=pixels[mid:],
            column=column,
            name=f"{name}_h1",
            cache_dir=cache_dir,
            verbose=verbose,
        )
        return pd.concat([left, right], ignore_index=True)


def _fetch_healpix_cluster(
    select: str,
    from_where: str,
    *,
    name: str,
    cache_dir: Path,
    level: int,
    k: int,
    source_id_column: str,
    max_pixels_per_query: int,
    n_total: int | None,
    n_total_is_estimate: bool,
    verbose: bool,
) -> SelectionFetch:
    full_adql = f"SELECT\n  {select}\n{from_where}"
    pixels = pixel_order_at(level)[:k]
    per_batch = max(1, min(max_pixels_per_query, k))
    parts: list[pd.DataFrame] = []
    for i in range(0, k, per_batch):
        batch = pixels[i : i + per_batch]
        batch_name = f"{name}_L{level}_b{i // per_batch:03d}"
        parts.append(
            _fetch_healpix_batch(
                full_adql,
                level=level,
                pixels=batch,
                column=source_id_column,
                name=batch_name,
                cache_dir=cache_dir,
                verbose=verbose,
            )
        )
    frame = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    result = SelectionFetch(
        frame, full_adql, "healpix_cluster", n_total, n_total_is_estimate, level, k
    )
    if n_total is None or n_total_is_estimate:
        frac = result.sample_fraction
        if frac > 0:
            result.n_total = int(round(len(frame) / frac))
            result.n_total_is_estimate = True
    return result


def fetch_selection(
    select: str,
    from_where: str,
    *,
    name: str,
    cache_dir: Path,
    target_n: int | None = None,
    sky_fraction: float | None = None,
    sample_level: int = HEALPIX_LEVEL,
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

    Pass ``sky_fraction`` (e.g. ``0.01``) for a fixed sky cluster sample at
    ``sample_level`` (default 8) using the same level-8 permutation as the field
    parent. Pass ``target_n`` for complete-or-auto-fraction draws. One of the two
    is required.

    ``max_pixels_per_query`` defaults to 50 (sweet spot for ``ap_rvs`` ⋈ ``ap_xp``
    joins on public TAP). Raise only after a ladder probe; on UWS ABORT the
    batch is halved automatically.
    """
    if sky_fraction is None and target_n is None:
        raise ValueError("fetch_selection requires target_n or sky_fraction")
    if sky_fraction is not None and not (0.0 < sky_fraction <= 1.0):
        raise ValueError(f"sky_fraction must be in (0, 1], got {sky_fraction}")

    if n_total is None and try_count:
        n_total = _count_cached(from_where, cache_dir=cache_dir, name=name, verbose=verbose)
    estimate = n_total is None
    full_adql = f"SELECT\n  {select}\n{from_where}"
    slices = dict(column=source_id_column, rows_per_query=rows_per_query, name=name, cache_dir=cache_dir, verbose=verbose)

    if sky_fraction is not None:
        if estimate and try_count:
            # Optional: leave n_total None and estimate from n/p after fetch.
            pass
        elif estimate:
            n_total = None
        level = int(sample_level)
        k = max(1, round(sky_fraction * n_pixels_at(level)))
        if k > MAX_SAMPLE_PIXELS:
            raise ValueError(
                f"sky_fraction={sky_fraction} at level {level} needs K={k} pixels; "
                f"MAX_SAMPLE_PIXELS={MAX_SAMPLE_PIXELS}. Raise the cap or lower the fraction."
            )
        if verbose:
            print(
                f"  {name}: sky_fraction={sky_fraction} → level-{level} K={k} "
                f"(≤{max_pixels_per_query} px/query)",
                flush=True,
            )
        return _fetch_healpix_cluster(
            select,
            from_where,
            name=name,
            cache_dir=cache_dir,
            level=level,
            k=k,
            source_id_column=source_id_column,
            max_pixels_per_query=max_pixels_per_query,
            n_total=n_total,
            n_total_is_estimate=estimate,
            verbose=verbose,
        )

    assert target_n is not None

    if estimate:
        order = pixel_order_at(PROBE_LEVEL)
        k = 24
        while True:
            probe = pixel_clause_at(PROBE_LEVEL, order[:k], source_id_column)
            count = _count_cached(
                f"{from_where}\n  AND {probe}",
                cache_dir=cache_dir,
                name=f"{name}_p{k}",
                verbose=verbose,
            )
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
            if count >= 50 or 4 * k > MAX_PROBE_PIXELS:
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
    level = SAMPLE_LEVELS[-1]
    k = 1
    for level in SAMPLE_LEVELS:
        k = max(1, round(fraction * n_pixels_at(level)))
        if k <= MAX_SAMPLE_PIXELS:
            break
    else:
        # Still over budget at coarsest level — clamp K, keep that level.
        k = MAX_SAMPLE_PIXELS
    if verbose:
        print(
            f"  {name}: target_n={target_n:,} / n_total≈{n_total:,} → "
            f"level-{level} K={k}",
            flush=True,
        )
    return _fetch_healpix_cluster(
        select,
        from_where,
        name=name,
        cache_dir=cache_dir,
        level=level,
        k=k,
        source_id_column=source_id_column,
        max_pixels_per_query=max_pixels_per_query,
        n_total=n_total,
        n_total_is_estimate=estimate,
        verbose=verbose,
    )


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
