"""Representative Gaia DR4 sampling with per-request disk cache."""

from __future__ import annotations

import hashlib
import json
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
    "random_index",
)

# Public ESA TAP aborts anonymous jobs at 60 s. A TOP that truncates returns
# archive (HEALPix) order, and ORDER BY random_index on large bands aborts.
# Design that works: tile a contiguous random_index range with bands of width
# chunk_size and fetch *every* passing row in each band; page_size is only a
# safety cap well above the expected count (≈6.5% of indices pass the cuts).
DEFAULT_PAGE_SIZE = 40_000
DEFAULT_CHUNK_SIZE = 250_000
# 17 bands × 250k indices ≈ 2.8e5 rows after server-side cuts
DEFAULT_RANDOM_INDEX_MAX = 4_249_999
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

    ``TOP page_size`` is a safety cap above the band's passing-row count, so the
    band is fetched completely; :func:`fetch_sample` refuses a capped band.
    """
    cfg = config or SampleConfig()
    lo = 0 if random_index_lo is None else random_index_lo
    hi = cfg.random_index_max if random_index_hi is None else random_index_hi
    cols = ",\n       ".join(cfg.columns)
    return f"""
SELECT TOP {cfg.page_size} {cols}
FROM {cfg.table}
WHERE {_server_where(cfg)}
  AND random_index BETWEEN {lo} AND {hi}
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
        "page_size": int(len(frame)),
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
        "representative": True,
        "sampling_mode": "contiguous_random_index_slices",
        "sampling_note": (
            "Every row passing the server-side cuts in random_index "
            f"0…{config.random_index_max}, fetched in complete bands of width "
            f"{config.chunk_size} (TOP {config.page_size} is a safety cap, never "
            "reached). The window is a uniform random subset of gaia_source, so "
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
                continue

            if max_new_chunks is not None and new_downloads >= max_new_chunks:
                if verbose:
                    print(
                        f"Reached --max-new-chunks={max_new_chunks}; stopping.",
                        flush=True,
                    )
                break

            query = build_sample_adql(cfg, random_index_lo=lo, random_index_hi=hi)
            if verbose:
                print(
                    f"[quest {new_downloads + 1}] band random_index {lo}–{hi} "
                    f"TOP {cfg.page_size} …",
                    flush=True,
                )
            chunk = run_adql(query, verbose=verbose, prefer_sync=False)
            n_raw = int(len(chunk))
            if n_raw >= cfg.page_size:
                raise RuntimeError(
                    f"Band {lo}–{hi} hit the TOP {cfg.page_size} cap; narrow chunk_size "
                    "so every band is fetched completely."
                )

            # Cache THIS request before starting another.
            write_request_cache(chunks_dir, lo=lo, hi=hi, query=query, frame=chunk)
            new_downloads += 1
            if verbose:
                print(f"  cached request → {path.name} ({n_raw} rows)", flush=True)

            chunk_meta.append(
                {
                    "random_index_lo": lo,
                    "random_index_hi": hi,
                    "n_rows": n_raw,
                    "chunk_file": path.name,
                    "source": "tap",
                }
            )

            frame, raw_n = assemble_chunks(chunks_dir, config=cfg)
            frame.to_parquet(output_parquet, index=False)
            write_progress(
                chunks_dir,
                n_chunks=len(list_cached_chunks(chunks_dir)),
                n_rows_raw=raw_n,
                n_rows_filtered=len(frame),
            )
            if manifest_path is not None:
                write_manifest(
                    manifest_path=manifest_path,
                    output_parquet=output_parquet,
                    frame=frame,
                    config=cfg,
                    chunk_meta=list(chunk_meta),
                    n_rows_raw=raw_n,
                )
            if verbose:
                print(
                    f"  progress: {len(list_cached_chunks(chunks_dir))} chunks, "
                    f"{len(frame)} filtered rows on disk",
                    flush=True,
                )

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
