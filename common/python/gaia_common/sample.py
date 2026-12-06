"""Representative Gaia DR4 sampling with per-request disk cache."""

from __future__ import annotations

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

import numpy as np
import pandas as pd

from gaia_common.tap import run_adql

SAMPLE_COLUMNS: tuple[str, ...] = (
    "source_id",
    "ra",
    "dec",
    "l",
    "b",
    "parallax",
    "parallax_error",
    "parallax_over_error",
    "pmra",
    "pmdec",
    "phot_g_mean_mag",
    "phot_bp_mean_mag",
    "phot_rp_mean_mag",
    "bp_rp",
    "phot_bp_mean_flux_over_error",
    "phot_rp_mean_flux_over_error",
    "radial_velocity",
    "radial_velocity_error",
    "ruwe",
    "blended",  # DR4 HQ blend flag (phot_bp_rp_excess_factor not on gaiadr4.gaia_source)
    "astrometry_origin",
    "g_photometry_origin",
    "colour_origin",
    "ag",
    "ebpminrp",
    "random_index",
)

# Public ESA TAP aborts anonymous jobs at 60 s. A TOP that truncates returns
# archive (HEALPix) order, ORDER BY random_index on large bands aborts, and a
# TOP cap or quality WHERE clauses can move the planner off the random_index
# index. Design that works: tile a contiguous random_index range with bare
# bands of width chunk_size (every index exists, so each band returns exactly
# chunk_size rows) and apply the quality cuts locally (≈6.5% pass).
DEFAULT_PAGE_SIZE = 10_000  # with server_cuts, expected rows per band must stay below this
DEFAULT_CHUNK_SIZE = 50_000
DEFAULT_WORKERS = 4
# 60 bands × 50k indices ≈ 1.9e5 rows after the cuts
DEFAULT_RANDOM_INDEX_MAX = 2_999_999
DEFAULT_PARALLAX_OVER_ERROR_MIN = 10.0
DEFAULT_COLOUR_ERROR_MAX = 0.05
DEFAULT_FLUX_OVER_ERROR_MIN = 10.0
TABLE_NAME = "gaiadr4.gaia_source"


@dataclass(frozen=True)
class SampleConfig:
    """Parameters for a stratified representative ``gaia_source`` sample."""

    random_index_max: int = DEFAULT_RANDOM_INDEX_MAX
    parallax_over_error_min: float = DEFAULT_PARALLAX_OVER_ERROR_MIN
    colour_error_max: float = DEFAULT_COLOUR_ERROR_MAX
    flux_over_error_min: float = DEFAULT_FLUX_OVER_ERROR_MIN
    chunk_size: int = DEFAULT_CHUNK_SIZE
    page_size: int = DEFAULT_PAGE_SIZE
    table: str = TABLE_NAME
    columns: tuple[str, ...] = SAMPLE_COLUMNS
    server_cuts: bool = False


def colour_uncertainty_mag(
    phot_bp_mean_flux_over_error: np.ndarray,
    phot_rp_mean_flux_over_error: np.ndarray,
) -> np.ndarray:
    bp = np.asarray(phot_bp_mean_flux_over_error, dtype=float)
    rp = np.asarray(phot_rp_mean_flux_over_error, dtype=float)
    return np.sqrt((2.5 / np.log(10) / bp) ** 2 + (2.5 / np.log(10) / rp) ** 2)


def apply_local_quality_cuts(frame: pd.DataFrame, config: SampleConfig) -> pd.DataFrame:
    out = frame.copy()
    bp = pd.to_numeric(out["phot_bp_mean_flux_over_error"], errors="coerce")
    rp = pd.to_numeric(out["phot_rp_mean_flux_over_error"], errors="coerce")
    colour_err = colour_uncertainty_mag(bp.to_numpy(), rp.to_numpy())
    mask = (
        bp.gt(0)
        & rp.gt(0)
        & np.isfinite(colour_err)
        & (colour_err <= config.colour_error_max)
    )
    return out.loc[mask.to_numpy()].reset_index(drop=True)


def _server_where(cfg: SampleConfig) -> str:
    poe = int(cfg.parallax_over_error_min) if float(cfg.parallax_over_error_min).is_integer() else cfg.parallax_over_error_min
    foe = int(cfg.flux_over_error_min) if float(cfg.flux_over_error_min).is_integer() else cfg.flux_over_error_min
    return f"""
parallax_over_error >= {poe}
  AND parallax > 0
  AND phot_g_mean_mag IS NOT NULL
  AND bp_rp IS NOT NULL
  AND phot_bp_mean_flux_over_error > {foe}
  AND phot_rp_mean_flux_over_error > {foe}
""".strip()


def apply_selection_cuts(frame: pd.DataFrame, cfg: SampleConfig) -> pd.DataFrame:
    """Pandas twin of :func:`_server_where`."""
    num = lambda c: pd.to_numeric(frame[c], errors="coerce")  # noqa: E731
    mask = (
        num("parallax_over_error").ge(cfg.parallax_over_error_min)
        & num("parallax").gt(0)
        & num("phot_g_mean_mag").notna()
        & num("bp_rp").notna()
        & num("phot_bp_mean_flux_over_error").gt(cfg.flux_over_error_min)
        & num("phot_rp_mean_flux_over_error").gt(cfg.flux_over_error_min)
    )
    return frame.loc[mask.to_numpy()].reset_index(drop=True)


def random_index_chunks(random_index_max: int, chunk_size: int) -> Iterator[tuple[int, int]]:
    lo = 0
    while lo <= random_index_max:
        hi = min(lo + chunk_size - 1, random_index_max)
        yield lo, hi
        lo = hi + 1


def chunk_stem(lo: int, hi: int) -> str:
    return f"chunk_{lo:010d}_{hi:010d}"


def chunk_path(chunks_dir: Path, lo: int, hi: int) -> Path:
    return chunks_dir / f"{chunk_stem(lo, hi)}.parquet"


def build_sample_adql(
    config: SampleConfig | None = None,
    *,
    random_index_lo: int | None = None,
    random_index_hi: int | None = None,
) -> str:
    """ADQL for one contiguous ``random_index`` slice (spatially honest).

    No ``TOP``. With ``server_cuts`` the quality cuts run in the archive;
    otherwise the band is bare and :func:`apply_selection_cuts` runs locally.
    """
    cfg = config or SampleConfig()
    lo = 0 if random_index_lo is None else random_index_lo
    hi = cfg.random_index_max if random_index_hi is None else random_index_hi
    cols = ",\n       ".join(cfg.columns)
    where = f"{_server_where(cfg)}\n  AND " if cfg.server_cuts else ""
    return f"""
SELECT {cols}
FROM {cfg.table}
WHERE {where}random_index BETWEEN {lo} AND {hi}
""".strip()


def build_count_adql(config: SampleConfig | None = None) -> str:
    cfg = config or SampleConfig()
    return f"""
SELECT COUNT(*) AS n
FROM {cfg.table}
WHERE {_server_where(cfg)}
  AND random_index BETWEEN 0 AND {cfg.random_index_max}
""".strip()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def list_cached_chunks(chunks_dir: Path) -> list[Path]:
    if not chunks_dir.is_dir():
        return []
    return sorted(chunks_dir.glob("chunk_*.parquet"))


def write_request_cache(
    chunks_dir: Path,
    *,
    lo: int,
    hi: int,
    query: str,
    frame: pd.DataFrame,
    n_band: int | None = None,
    local_cuts: bool = False,
) -> Path:
    """Persist one TAP request immediately (parquet + ADQL + JSON)."""
    stem = chunk_stem(lo, hi)
    parquet_path = chunks_dir / f"{stem}.parquet"
    # Atomic-ish: write temp then replace
    tmp = chunks_dir / f"{stem}.parquet.tmp"
    frame.to_parquet(tmp, index=False)
    tmp.replace(parquet_path)
    (chunks_dir / f"{stem}.adql").write_text(query.strip() + "\n", encoding="utf-8")
    meta = {
        "cached_utc": datetime.now(timezone.utc).isoformat(),
        "random_index_lo": lo,
        "random_index_hi": hi,
        "n_rows": int(len(frame)),
        "n_band": int(len(frame)) if n_band is None else int(n_band),
        "local_cuts": local_cuts,
        "mode": "contiguous_random_index_slice",
        "parquet": parquet_path.name,
        "columns": list(frame.columns),
    }
    (chunks_dir / f"{stem}.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return parquet_path


def write_progress(
    chunks_dir: Path,
    *,
    n_chunks: int,
    n_rows_raw: int,
    n_rows_filtered: int,
) -> None:
    payload = {
        "updated_utc": datetime.now(timezone.utc).isoformat(),
        "n_chunks": n_chunks,
        "n_rows_raw": n_rows_raw,
        "n_rows_filtered": n_rows_filtered,
    }
    (chunks_dir / "progress.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def assemble_chunks(
    chunks_dir: Path,
    *,
    config: SampleConfig | None = None,
) -> tuple[pd.DataFrame, int]:
    """Load cached chunks → (filtered frame, raw row count)."""
    cfg = config or SampleConfig()
    paths = list_cached_chunks(chunks_dir)
    if not paths:
        return pd.DataFrame(), 0
    raw = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
    if "source_id" in raw.columns:
        raw = raw.drop_duplicates(subset=["source_id"]).reset_index(drop=True)
    n_raw = int(len(raw))
    return apply_local_quality_cuts(raw, cfg), n_raw


def write_manifest(
    *,
    manifest_path: Path,
    output_parquet: Path,
    frame: pd.DataFrame,
    config: SampleConfig,
    chunk_meta: list[dict[str, Any]],
    n_rows_raw: int,
) -> None:
    manifest: dict[str, Any] = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "table": config.table,
        "config": asdict(config),
        "adql": build_sample_adql(config),
        "selection_where": _server_where(config),
        "representative": True,
        "sampling_mode": "contiguous_random_index_slices",
        "sampling_note": (
            "Every row passing the quality cuts in random_index "
            f"0…{config.random_index_max}, fetched in uncapped bands of width "
            f"{config.chunk_size} "
            + ("with the cuts applied in the archive. " if config.server_cuts
               else "as bare windows with the cuts applied locally (same predicates). ")
            + "The window is a uniform random subset of gaia_source, so "
            "the sample is all-sky modulo the quality cuts. Each request is "
            "cached under {cache_root}/<analysis>/chunks/ as .parquet + .adql + "
            ".json before the next quest."
        ),
        "chunks": chunk_meta,
        "n_rows_raw": n_rows_raw,
        "n_rows": int(len(frame)),
        "parquet": str(output_parquet.name),
        "sha256": sha256_file(output_parquet) if output_parquet.is_file() else None,
        "columns": list(frame.columns),
        "credits": (
            "This work has made use of data from the European Space Agency (ESA) "
            "mission Gaia (https://www.cosmos.esa.int/gaia), processed by the Gaia "
            "Data Processing and Analysis Consortium (DPAC, "
            "https://www.cosmos.esa.int/web/gaia/dpac/consortium)."
        ),
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def _meta_from_disk(chunks_dir: Path) -> list[dict[str, Any]]:
    meta: list[dict[str, Any]] = []
    for path in list_cached_chunks(chunks_dir):
        stem = path.stem.removeprefix("chunk_")
        lo_s, hi_s = stem.split("_", 1)
        sidecar = path.with_suffix(".json")
        if sidecar.is_file():
            meta.append(json.loads(sidecar.read_text(encoding="utf-8")) | {"chunk_file": path.name, "source": "cache"})
        else:
            n_raw = int(len(pd.read_parquet(path, columns=["source_id"])))
            meta.append(
                {
                    "random_index_lo": int(lo_s),
                    "random_index_hi": int(hi_s),
                    "n_rows": n_raw,
                    "chunk_file": path.name,
                    "source": "cache",
                }
            )
    return meta


def fetch_sample(
    output_parquet: Path,
    *,
    config: SampleConfig | None = None,
    manifest_path: Path | None = None,
    verbose: bool = True,
    max_new_chunks: int | None = None,
    assemble_only: bool = False,
) -> pd.DataFrame:
    """Fetch stratified bands; **cache each request before the next**; assemble."""
    cfg = config or SampleConfig()
    output_parquet.parent.mkdir(parents=True, exist_ok=True)
    chunks_dir = output_parquet.parent / "chunks"
    chunks_dir.mkdir(parents=True, exist_ok=True)

    chunk_meta: list[dict[str, Any]] = []
    new_downloads = 0

    if not assemble_only:
        todo: list[tuple[int, int]] = []
        for lo, hi in random_index_chunks(cfg.random_index_max, cfg.chunk_size):
            path = chunk_path(chunks_dir, lo, hi)
            if path.is_file():
                n_raw = int(len(pd.read_parquet(path, columns=["source_id"])))
                if verbose:
                    print(f"[cache hit] {path.name} ({n_raw} rows)", flush=True)
                chunk_meta.append(
                    {
                        "random_index_lo": lo,
                        "random_index_hi": hi,
                        "n_rows": n_raw,
                        "chunk_file": path.name,
                        "source": "cache",
                    }
                )
            else:
                todo.append((lo, hi))
        if max_new_chunks is not None:
            todo = todo[:max_new_chunks]

        def quest(band: tuple[int, int]) -> dict[str, Any]:
            lo, hi = band
            query = build_sample_adql(cfg, random_index_lo=lo, random_index_hi=hi)
            chunk = run_adql(query, verbose=False, prefer_sync=False)
            n_band = int(len(chunk))
            if cfg.server_cuts:
                if n_band >= cfg.page_size:
                    raise RuntimeError(
                        f"Band {lo}–{hi} returned {n_band} rows (≥ page_size {cfg.page_size}); "
                        "narrow chunk_size so bands stay within the 60 s TAP limit."
                    )
            else:
                chunk = apply_selection_cuts(chunk, cfg)
            # Cache THIS request as soon as it lands.
            path = write_request_cache(
                chunks_dir, lo=lo, hi=hi, query=query, frame=chunk, n_band=n_band,
                local_cuts=not cfg.server_cuts,
            )
            return {
                "random_index_lo": lo,
                "random_index_hi": hi,
                "n_band": n_band,
                "n_rows": int(len(chunk)),
                "chunk_file": path.name,
                "source": "tap",
            }

        if todo and verbose:
            print(f"{len(todo)} bands to fetch with {DEFAULT_WORKERS} workers …", flush=True)
        with ThreadPoolExecutor(max_workers=DEFAULT_WORKERS) as pool:
            futures = {pool.submit(quest, band): band for band in todo}
            for future in as_completed(futures):
                meta = future.result()
                chunk_meta.append(meta)
                new_downloads += 1
                if verbose:
                    print(
                        f"  cached request {new_downloads}/{len(todo)} → {meta['chunk_file']} "
                        f"({meta['n_rows']} of {meta['n_band']} rows pass)",
                        flush=True,
                    )
        chunk_meta.sort(key=lambda m: m["random_index_lo"])

    frame, n_rows_raw = assemble_chunks(chunks_dir, config=cfg)
    frame.to_parquet(output_parquet, index=False)
    write_progress(
        chunks_dir,
        n_chunks=len(list_cached_chunks(chunks_dir)),
        n_rows_raw=n_rows_raw,
        n_rows_filtered=len(frame),
    )
    if verbose:
        print(
            f"Wrote {len(frame)} filtered rows "
            f"(from {n_rows_raw} raw) → {output_parquet}",
            flush=True,
        )

    if manifest_path is not None:
        if not chunk_meta:
            chunk_meta = _meta_from_disk(chunks_dir)
        write_manifest(
            manifest_path=manifest_path,
            output_parquet=output_parquet,
            frame=frame,
            config=cfg,
            chunk_meta=chunk_meta,
            n_rows_raw=n_rows_raw,
        )
    return frame


def load_sample(parquet_path: Path) -> pd.DataFrame:
    return pd.read_parquet(parquet_path)


def profile_frame(frame: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    n = len(frame)
    for name in frame.columns:
        series = frame[name]
        missing = int(series.isna().sum())
        row: dict[str, Any] = {
            "column": name,
            "dtype": str(series.dtype),
            "n_missing": missing,
            "frac_missing": missing / n if n else float("nan"),
        }
        if pd.api.types.is_numeric_dtype(series):
            numeric = pd.to_numeric(series, errors="coerce")
            row["min"] = float(numeric.min()) if numeric.notna().any() else None
            row["max"] = float(numeric.max()) if numeric.notna().any() else None
            row["median"] = float(numeric.median()) if numeric.notna().any() else None
        else:
            row["min"] = None
            row["max"] = None
            row["median"] = None
        rows.append(row)
    return pd.DataFrame(rows)
