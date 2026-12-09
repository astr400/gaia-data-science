"""Representative Gaia DR4 sampling with per-request disk cache."""

from __future__ import annotations

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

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

# Public ESA TAP aborts anonymous jobs at 60 s. A truncating TOP returns
# archive (HEALPix) order, and random_index access costs a random heap read per
# row (~25 s fixed + ~3.5 ms/row), so random_index windows cannot deliver 1e5
# rows. gaia_source is stored in source_id order, and source_id encodes the
# HEALPix level-12 pixel (source_id // 2**35), so a level-8 pixel is one
# contiguous source_id range that scans sequentially. The parent is a cluster
# sample: the first n_pixels of a fixed random permutation of all level-8
# pixels, keeping every star in them. Each star's inclusion probability is
# n_pixels / N_PIXELS regardless of where it sits on the sky.
HEALPIX_LEVEL = 8
N_PIXELS = 12 * 4**HEALPIX_LEVEL  # 786,432 pixels of ≈0.052 deg²
SOURCE_IDS_PER_PIXEL = 2**35 * 4 ** (12 - HEALPIX_LEVEL)
PIXEL_SEED = 20261205
# Shared 1% sky footprint (canonical handbook parent).
ONE_PERCENT_N_PIXELS = round(0.01 * N_PIXELS)  # 7,864
# Pre-migration published parent was 1,400 (~0.178%); keep as a named prefix size.
PUBLISHED_PREFIX_N_PIXELS = 1_400
DEFAULT_N_PIXELS = ONE_PERCENT_N_PIXELS
DEFAULT_PIXELS_PER_QUERY = 100
DEFAULT_WORKERS = 4
DEFAULT_PARALLAX_OVER_ERROR_MIN = 10.0
DEFAULT_COLOUR_ERROR_MAX = 0.05
DEFAULT_FLUX_OVER_ERROR_MIN = 10.0
TABLE_NAME = "gaiadr4.gaia_source"


def pixel_order(seed: int = PIXEL_SEED) -> np.ndarray:
    """Fixed random permutation of all level-8 pixels; samples take a prefix."""
    return np.random.default_rng(seed).permutation(N_PIXELS)


def pixel_fraction(n_pixels: int) -> float:
    return n_pixels / N_PIXELS


def pixel_clause(pixels: np.ndarray | list[int], column: str = "source_id") -> str:
    """``(column BETWEEN … OR …)`` covering every source in ``pixels``."""
    ranges = [
        f"{column} BETWEEN {int(p) * SOURCE_IDS_PER_PIXEL} AND {(int(p) + 1) * SOURCE_IDS_PER_PIXEL - 1}"
        for p in sorted(int(p) for p in pixels)
    ]
    return "(" + "\n    OR ".join(ranges) + ")"


def pixel_batches(n_pixels: int, per_query: int, seed: int = PIXEL_SEED) -> list[np.ndarray]:
    order = pixel_order(seed)[:n_pixels]
    return [order[i : i + per_query] for i in range(0, n_pixels, per_query)]


@dataclass(frozen=True)
class SampleConfig:
    """Parameters for the HEALPix cluster ``gaia_source`` sample."""

    n_pixels: int = DEFAULT_N_PIXELS
    pixels_per_query: int = DEFAULT_PIXELS_PER_QUERY
    pixel_seed: int = PIXEL_SEED
    parallax_over_error_min: float = DEFAULT_PARALLAX_OVER_ERROR_MIN
    colour_error_max: float = DEFAULT_COLOUR_ERROR_MAX
    flux_over_error_min: float = DEFAULT_FLUX_OVER_ERROR_MIN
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


def _num(value: float) -> int | float:
    return int(value) if float(value).is_integer() else value


def _server_where(cfg: SampleConfig) -> str:
    poe = _num(cfg.parallax_over_error_min)
    foe = _num(cfg.flux_over_error_min)
    return f"""
parallax_over_error >= {poe}
  AND parallax > 0
  AND phot_g_mean_mag IS NOT NULL
  AND bp_rp IS NOT NULL
  AND phot_bp_mean_flux_over_error > {foe}
  AND phot_rp_mean_flux_over_error > {foe}
""".strip()


def chunk_stem(index: int) -> str:
    return f"chunk_{index:04d}"


def chunk_path(chunks_dir: Path, index: int) -> Path:
    return chunks_dir / f"{chunk_stem(index)}.parquet"


def build_sample_adql(config: SampleConfig | None = None, *, pixels: np.ndarray | None = None) -> str:
    """ADQL for one batch of level-8 pixels (every passing star; no ``TOP``).

    Without ``pixels`` the first batch is shown as a template.
    """
    cfg = config or SampleConfig()
    if pixels is None:
        pixels = pixel_batches(cfg.n_pixels, cfg.pixels_per_query, cfg.pixel_seed)[0]
    cols = ",\n       ".join(cfg.columns)
    return f"""
SELECT {cols}
FROM {cfg.table}
WHERE {_server_where(cfg)}
  AND {pixel_clause(pixels)}
""".strip()


def build_count_adql(config: SampleConfig | None = None) -> str:
    """All-sky ``COUNT(*)`` of the server-side selection (slow; for calibration)."""
    cfg = config or SampleConfig()
    return f"""
SELECT COUNT(*) AS n
FROM {cfg.table}
WHERE {_server_where(cfg)}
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
    index: int,
    pixels: np.ndarray,
    query: str,
    frame: pd.DataFrame,
) -> Path:
    """Persist one TAP request immediately (parquet + ADQL + JSON)."""
    stem = chunk_stem(index)
    parquet_path = chunks_dir / f"{stem}.parquet"
    tmp = chunks_dir / f"{stem}.parquet.tmp"
    frame.to_parquet(tmp, index=False)
    tmp.replace(parquet_path)
    (chunks_dir / f"{stem}.adql").write_text(query.strip() + "\n", encoding="utf-8")
    meta = {
        "cached_utc": datetime.now(timezone.utc).isoformat(),
        "batch": index,
        "healpix_level": HEALPIX_LEVEL,
        "pixels": [int(p) for p in pixels],
        "n_rows": int(len(frame)),
        "mode": "healpix_cluster",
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
    n_batches = len(pixel_batches(cfg.n_pixels, cfg.pixels_per_query, cfg.pixel_seed))
    paths = [p for i in range(n_batches) if (p := chunk_path(chunks_dir, i)).is_file()]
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
    p = pixel_fraction(config.n_pixels)
    manifest: dict[str, Any] = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "table": config.table,
        "config": asdict(config),
        "adql": build_sample_adql(config),
        "representative": True,
        "sampling_mode": "healpix_cluster",
        "healpix_level": HEALPIX_LEVEL,
        "n_pixels_sky": N_PIXELS,
        "sample_fraction": p,
        "n_rows_server": n_rows_raw,
        "n_total_server_estimate": int(round(n_rows_raw / p)),
        "sampling_note": (
            f"Every star passing the quality cuts inside {config.n_pixels} HEALPix "
            f"level-{HEALPIX_LEVEL} pixels, the first pixels of a fixed random permutation "
            f"(seed {config.pixel_seed}) of all {N_PIXELS:,}. Each pixel is one contiguous "
            "source_id range. Every star has inclusion probability "
            f"p = {config.n_pixels}/{N_PIXELS} = {p:.5f}, so totals are estimated as n/p. "
            "Each request is cached under {cache_root}/<analysis>/chunks/ as "
            ".parquet + .adql + .json."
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


def fetch_sample(
    output_parquet: Path,
    *,
    config: SampleConfig | None = None,
    manifest_path: Path | None = None,
    verbose: bool = True,
    max_new_chunks: int | None = None,
    assemble_only: bool = False,
) -> pd.DataFrame:
    """Fetch pixel batches; **cache each request as it lands**; assemble."""
    cfg = config or SampleConfig()
    output_parquet.parent.mkdir(parents=True, exist_ok=True)
    chunks_dir = output_parquet.parent / "chunks"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    batches = pixel_batches(cfg.n_pixels, cfg.pixels_per_query, cfg.pixel_seed)

    chunk_meta: list[dict[str, Any]] = []
    todo: list[int] = []
    for i in range(len(batches)):
        path = chunk_path(chunks_dir, i)
        if path.is_file():
            n_rows = int(len(pd.read_parquet(path, columns=["source_id"])))
            chunk_meta.append({"batch": i, "n_rows": n_rows, "chunk_file": path.name, "source": "cache"})
        else:
            todo.append(i)
    if verbose and chunk_meta:
        print(f"[cache hit] {len(chunk_meta)} of {len(batches)} batches", flush=True)

    if not assemble_only:
        if max_new_chunks is not None:
            todo = todo[:max_new_chunks]

        def quest(i: int) -> dict[str, Any]:
            query = build_sample_adql(cfg, pixels=batches[i])
            chunk = run_adql(query, verbose=False, prefer_sync=False)
            path = write_request_cache(chunks_dir, index=i, pixels=batches[i], query=query, frame=chunk)
            return {"batch": i, "n_rows": int(len(chunk)), "chunk_file": path.name, "source": "tap"}

        if todo and verbose:
            print(f"{len(todo)} pixel batches to fetch with {DEFAULT_WORKERS} workers …", flush=True)
        with ThreadPoolExecutor(max_workers=DEFAULT_WORKERS) as pool:
            futures = [pool.submit(quest, i) for i in todo]
            for done, future in enumerate(as_completed(futures), start=1):
                meta = future.result()
                chunk_meta.append(meta)
                if verbose:
                    print(f"  cached request {done}/{len(todo)} → {meta['chunk_file']} ({meta['n_rows']} rows)", flush=True)
    chunk_meta.sort(key=lambda m: m["batch"])

    frame, n_rows_raw = assemble_chunks(chunks_dir, config=cfg)
    frame.to_parquet(output_parquet, index=False)
    write_progress(
        chunks_dir,
        n_chunks=len(chunk_meta),
        n_rows_raw=n_rows_raw,
        n_rows_filtered=len(frame),
    )
    if verbose:
        print(f"Wrote {len(frame)} filtered rows (from {n_rows_raw} raw) → {output_parquet}", flush=True)
    if manifest_path is not None:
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
