"""HEALPix-aware train/test splits for exploration ML."""

from __future__ import annotations

import numpy as np
import pandas as pd
from numpy.typing import ArrayLike

from gaia_common.sample import HEALPIX_LEVEL, SOURCE_IDS_PER_PIXEL


def source_id_to_healpix(
    source_id: ArrayLike,
    *,
    level: int = HEALPIX_LEVEL,
) -> np.ndarray:
    """Gaia ``source_id`` → nested HEALPix pixel index at ``level`` (default 8)."""
    ids = np.asarray(source_id, dtype=np.int64)
    if level == HEALPIX_LEVEL:
        return ids // SOURCE_IDS_PER_PIXEL
    # Level-12 nest index is source_id // 2**35; coarser levels divide by 4**(12-level).
    level12 = ids // (2**35)
    if level > 12 or level < 0:
        raise ValueError(f"level must be in 0..12, got {level}")
    return level12 // (4 ** (12 - level))


def healpix_block_folds(
    source_id: ArrayLike,
    *,
    n_folds: int = 5,
    seed: int = 0,
    level: int = HEALPIX_LEVEL,
) -> np.ndarray:
    """Assign each row a fold id by hashing its HEALPix pixel.

    All stars in the same pixel share a fold, so spatial / scanning-law
    structure does not leak across the train–test cut the way a random
    row split does.
    """
    if n_folds < 2:
        raise ValueError("n_folds must be >= 2")
    pixels = source_id_to_healpix(source_id, level=level)
    unique = np.unique(pixels)
    rng = np.random.default_rng(seed)
    assign = rng.integers(0, n_folds, size=len(unique))
    pixel_to_fold = dict(zip(unique.tolist(), assign.tolist(), strict=True))
    return np.fromiter((pixel_to_fold[int(p)] for p in pixels), dtype=np.int64, count=len(pixels))


def random_folds(
    n: int,
    *,
    n_folds: int = 5,
    seed: int = 0,
    stratify: ArrayLike | None = None,
) -> np.ndarray:
    """Row-wise fold ids (optional label stratification via round-robin per class)."""
    if n_folds < 2:
        raise ValueError("n_folds must be >= 2")
    rng = np.random.default_rng(seed)
    folds = np.empty(n, dtype=np.int64)
    if stratify is None:
        folds[:] = rng.integers(0, n_folds, size=n)
        return folds
    labels = np.asarray(stratify)
    folds[:] = -1
    for label in np.unique(labels):
        idx = np.flatnonzero(labels == label)
        rng.shuffle(idx)
        for i, row in enumerate(idx):
            folds[row] = i % n_folds
    if np.any(folds < 0):
        raise RuntimeError("stratify left unassigned rows")
    return folds


def fold_masks(folds: ArrayLike, fold_id: int) -> tuple[np.ndarray, np.ndarray]:
    """Return ``(train_mask, test_mask)`` for one held-out fold."""
    f = np.asarray(folds)
    test = f == fold_id
    return ~test, test


def add_healpix_column(
    frame: pd.DataFrame,
    *,
    source_id_column: str = "source_id",
    out_column: str = "healpix8",
    level: int = HEALPIX_LEVEL,
) -> pd.DataFrame:
    """Copy ``frame`` with a HEALPix pixel column derived from ``source_id``."""
    out = frame.copy()
    out[out_column] = source_id_to_healpix(out[source_id_column], level=level)
    return out
