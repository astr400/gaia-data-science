"""PCA / k-means / OpenCV helpers for Gaia CMD population clustering."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import cv2
import numpy as np
import pandas as pd
from numpy.typing import ArrayLike
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

DEFAULT_FEATURE_COLUMNS: tuple[str, ...] = (
    "bp_rp",
    "absolute_g_mag",
    "log10_parallax",
    "parallax_over_error",
    "ruwe",
    "pm_tot",
)

# Heuristic CMD boxes for course-vocabulary confusion tables (not spectra).
CMD_POPULATION_BOXES: dict[str, dict[str, float]] = {
    "WD": {"bp_rp_min": -0.5, "bp_rp_max": 1.0, "mg_min": 10.0, "mg_max": 15.0},
    "main sequence": {"bp_rp_min": 0.3, "bp_rp_max": 2.5, "mg_min": 3.5, "mg_max": 10.5},
    "red clump": {"bp_rp_min": 0.9, "bp_rp_max": 1.6, "mg_min": -0.2, "mg_max": 1.5},
    "RGB / giants": {"bp_rp_min": 1.2, "bp_rp_max": 3.5, "mg_min": -2.0, "mg_max": 2.5},
}


@dataclass(frozen=True)
class FeatureMatrix:
    """Standardized feature matrix with provenance for PCA / clustering."""

    frame: pd.DataFrame
    X: np.ndarray
    feature_names: tuple[str, ...]
    scaler: StandardScaler


@dataclass(frozen=True)
class PCAResult:
    """PCA fit in standardized feature space."""

    pca: PCA
    X_pca: np.ndarray
    explained_variance_ratio: np.ndarray
    loadings: pd.DataFrame


@dataclass(frozen=True)
class KMeansResult:
    """k-means labels in PCA space with silhouette diagnostics."""

    labels: np.ndarray
    n_clusters: int
    silhouette: float
    silhouette_by_k: pd.DataFrame
    model: KMeans
    X_pca: np.ndarray


@dataclass(frozen=True)
class DensitySegmentation:
    """OpenCV contour segmentation of a CMD density image."""

    image: np.ndarray
    binary: np.ndarray
    labels_cc: np.ndarray
    contours: list
    extent: tuple[float, float, float, float]  # bp_rp_min, bp_rp_max, mg_min, mg_max
    n_components: int


def add_clustering_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Add derived columns used by the clustering feature matrix."""
    out = frame.copy()
    parallax = pd.to_numeric(out["parallax"], errors="coerce")
    out["log10_parallax"] = np.log10(parallax.where(parallax > 0))
    if {"pmra", "pmdec"}.issubset(out.columns):
        pmra = pd.to_numeric(out["pmra"], errors="coerce")
        pmdec = pd.to_numeric(out["pmdec"], errors="coerce")
        out["pm_tot"] = np.hypot(pmra, pmdec)
    return out


def build_feature_matrix(
    frame: pd.DataFrame,
    *,
    feature_names: Sequence[str] = DEFAULT_FEATURE_COLUMNS,
    ruwe_fill: float | None = 1.0,
) -> FeatureMatrix:
    """Build a finite, standardized feature matrix for PCA / k-means.

    Rows with non-finite features are dropped. Missing RUWE is filled with
    ``ruwe_fill`` when that column is requested (default 1.0 ≈ good single-star).
    """
    work = add_clustering_columns(frame)
    cols = list(feature_names)
    missing = [c for c in cols if c not in work.columns]
    if missing:
        raise KeyError(f"Missing feature columns: {missing}")

    if "ruwe" in cols and ruwe_fill is not None:
        work["ruwe"] = pd.to_numeric(work["ruwe"], errors="coerce").fillna(ruwe_fill)

    numeric = work[cols].apply(pd.to_numeric, errors="coerce")
    ok = numeric.notna().all(axis=1) & np.isfinite(numeric.to_numpy()).all(axis=1)
    clean = work.loc[ok].copy()
    X_raw = numeric.loc[ok].to_numpy(dtype=float)
    scaler = StandardScaler()
    X = scaler.fit_transform(X_raw)
    return FeatureMatrix(
        frame=clean,
        X=X,
        feature_names=tuple(cols),
        scaler=scaler,
    )


def stratified_subsample(
    frame: pd.DataFrame,
    n_max: int,
    *,
    strata_col: str = "absolute_g_mag",
    n_bins: int = 10,
    random_state: int = 0,
) -> pd.DataFrame:
    """Cap rows for interactive speed while preserving magnitude strata."""
    if len(frame) <= n_max:
        return frame.copy()
    work = frame.copy()
    values = pd.to_numeric(work[strata_col], errors="coerce")
    work = work.loc[values.notna()]
    work["_strata"] = pd.qcut(values.loc[work.index], q=n_bins, duplicates="drop")
    per = max(1, n_max // work["_strata"].nunique())
    rng = np.random.default_rng(random_state)
    parts: list[pd.DataFrame] = []
    for _, group in work.groupby("_strata", observed=True):
        take = min(len(group), per)
        idx = rng.choice(group.index.to_numpy(), size=take, replace=False)
        parts.append(group.loc[idx])
    out = pd.concat(parts).drop(columns=["_strata"])
    if len(out) > n_max:
        idx = rng.choice(out.index.to_numpy(), size=n_max, replace=False)
        out = out.loc[idx]
    return out.sort_index()


def run_pca(X: ArrayLike, *, n_components: int | None = None) -> PCAResult:
    """Fit PCA on a standardized feature matrix."""
    X_arr = np.asarray(X, dtype=float)
    n_feat = X_arr.shape[1]
    n_comp = n_components if n_components is not None else n_feat
    pca = PCA(n_components=n_comp, random_state=0)
    X_pca = pca.fit_transform(X_arr)
    names = [f"PC{i + 1}" for i in range(pca.n_components_)]
    loadings = pd.DataFrame(
        pca.components_.T,
        columns=names,
    )
    return PCAResult(
        pca=pca,
        X_pca=X_pca,
        explained_variance_ratio=pca.explained_variance_ratio_,
        loadings=loadings,
    )


def pca_loadings_frame(result: PCAResult, feature_names: Sequence[str]) -> pd.DataFrame:
    """Attach feature names to PCA loadings (features × PCs)."""
    out = result.loadings.copy()
    out.index = list(feature_names)
    out.index.name = "feature"
    return out


def choose_kmeans(
    X_pca: ArrayLike,
    *,
    k_min: int = 3,
    k_max: int = 7,
    n_init: int = 10,
    random_state: int = 0,
    sample_size_silhouette: int = 12_000,
) -> KMeansResult:
    """Pick $k$ by silhouette on PCA coordinates; return the best fit."""
    X = np.asarray(X_pca, dtype=float)
    rows: list[dict[str, float | int]] = []
    best: tuple[float, KMeans, np.ndarray] | None = None

    # Silhouette on a subsample keeps interactive / exporter runs cheap.
    if len(X) > sample_size_silhouette:
        rng = np.random.default_rng(random_state)
        sil_idx = rng.choice(len(X), size=sample_size_silhouette, replace=False)
    else:
        sil_idx = np.arange(len(X))

    for k in range(k_min, k_max + 1):
        model = KMeans(n_clusters=k, n_init=n_init, random_state=random_state)
        labels = model.fit_predict(X)
        sil = float(silhouette_score(X[sil_idx], labels[sil_idx]))
        rows.append({"k": k, "silhouette": sil, "inertia": float(model.inertia_)})
        if best is None or sil > best[0]:
            best = (sil, model, labels)

    assert best is not None
    sil_best, model_best, labels_best = best
    return KMeansResult(
        labels=labels_best,
        n_clusters=int(model_best.n_clusters),
        silhouette=sil_best,
        silhouette_by_k=pd.DataFrame(rows),
        model=model_best,
        X_pca=X,
    )


def cmd_density_image(
    bp_rp: ArrayLike,
    absolute_g_mag: ArrayLike,
    *,
    xlim: tuple[float, float] = (-0.5, 3.5),
    ylim: tuple[float, float] = (-2.0, 14.0),
    bins: int = 256,
) -> tuple[np.ndarray, tuple[float, float, float, float]]:
    """Render a uint8 CMD density image (bright = high density).

    Image row 0 is the bright end of $M_G$ so overlays match inverted CMD axes.
    """
    x = np.asarray(bp_rp, dtype=float)
    y = np.asarray(absolute_g_mag, dtype=float)
    mask = np.isfinite(x) & np.isfinite(y)
    mask &= (x >= xlim[0]) & (x <= xlim[1]) & (y >= ylim[0]) & (y <= ylim[1])
    hist, _, _ = np.histogram2d(
        x[mask],
        y[mask],
        bins=bins,
        range=[xlim, ylim],
    )
    # Rows follow M_G bins: row 0 = ylim[0] (bright when ylim[0] < ylim[1]).
    # Display with imshow(..., origin="lower", extent=extent) then invert the y-axis.
    hist = hist.T
    if hist.max() > 0:
        logh = np.log1p(hist)
        scaled = (255.0 * logh / logh.max()).astype(np.uint8)
    else:
        scaled = np.zeros_like(hist, dtype=np.uint8)
    extent = (xlim[0], xlim[1], ylim[0], ylim[1])
    return scaled, extent


def segment_cmd_density(
    bp_rp: ArrayLike,
    absolute_g_mag: ArrayLike,
    *,
    xlim: tuple[float, float] = (-0.5, 3.5),
    ylim: tuple[float, float] = (-2.0, 14.0),
    bins: int = 256,
    blur_ksize: int = 5,
    thresh_percentile: float = 70.0,
    min_area: int = 80,
) -> DensitySegmentation:
    """Blur + threshold + contours / connected components on CMD density."""
    image, extent = cmd_density_image(
        bp_rp,
        absolute_g_mag,
        xlim=xlim,
        ylim=ylim,
        bins=bins,
    )
    k = blur_ksize if blur_ksize % 2 == 1 else blur_ksize + 1
    blurred = cv2.GaussianBlur(image, (k, k), 0)
    positive = blurred[blurred > 0]
    if positive.size == 0:
        thr = 1
    else:
        thr = int(np.percentile(positive, thresh_percentile))
    _, binary = cv2.threshold(blurred, thr, 255, cv2.THRESH_BINARY)
    n_labels, labels_cc = cv2.connectedComponents(binary)
    contours_raw, _ = cv2.findContours(
        binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    contours = [c for c in contours_raw if cv2.contourArea(c) >= min_area]
    return DensitySegmentation(
        image=image,
        binary=binary,
        labels_cc=labels_cc,
        contours=contours,
        extent=extent,
        n_components=max(0, n_labels - 1),
    )


def assign_heuristic_box(
    bp_rp: ArrayLike,
    absolute_g_mag: ArrayLike,
    *,
    boxes: dict[str, dict[str, float]] | None = None,
) -> np.ndarray:
    """Label each star with a heuristic CMD box name (or ``other``).

    Priority when overlapping: WD → red clump → RGB/giants → main sequence.
    WD also requires $M_G > 9 + 4.5(\\mathrm{BP}-\\mathrm{RP})$ (below MS).
    """
    boxes = boxes or CMD_POPULATION_BOXES
    x = np.asarray(bp_rp, dtype=float)
    y = np.asarray(absolute_g_mag, dtype=float)
    labels = np.full(len(x), "other", dtype=object)

    def in_box(name: str) -> np.ndarray:
        b = boxes[name]
        return (
            (x >= b["bp_rp_min"])
            & (x <= b["bp_rp_max"])
            & (y >= b["mg_min"])
            & (y <= b["mg_max"])
        )

    ms = in_box("main sequence")
    labels[ms] = "main sequence"
    giants = in_box("RGB / giants")
    labels[giants] = "RGB / giants"
    rc = in_box("red clump")
    labels[rc] = "red clump"
    wd = in_box("WD") & (y > 9.0 + 4.5 * x)
    labels[wd] = "WD"
    return labels


def cluster_centroids_cmd(
    frame: pd.DataFrame,
    labels: ArrayLike,
) -> pd.DataFrame:
    """Per-cluster median CMD / quality stats for naming."""
    work = frame.copy()
    work["_cluster"] = np.asarray(labels)
    rows = []
    for cid, group in work.groupby("_cluster"):
        row: dict[str, float | int | str] = {
            "cluster": int(cid),
            "n": int(len(group)),
            "bp_rp_med": float(group["bp_rp"].median()),
            "absolute_g_mag_med": float(group["absolute_g_mag"].median()),
        }
        if "ruwe" in group.columns:
            row["ruwe_med"] = float(pd.to_numeric(group["ruwe"], errors="coerce").median())
        if "parallax_over_error" in group.columns:
            row["poe_med"] = float(
                pd.to_numeric(group["parallax_over_error"], errors="coerce").median()
            )
        rows.append(row)
    return pd.DataFrame(rows).sort_values("cluster").reset_index(drop=True)


def name_clusters_from_centroids(
    centroids: pd.DataFrame,
    *,
    ruwe_high: float = 1.4,
    box_labels: ArrayLike | None = None,
    cluster_labels: ArrayLike | None = None,
) -> dict[int, str]:
    """Map unsupervised cluster ids → course vocabulary via centroid rules.

    When optional ``box_labels`` / ``cluster_labels`` are supplied, leftover
    clusters inherit the majority heuristic CMD box (with a numeric suffix if
    that name is already taken).
    """
    remaining = centroids.copy()
    mapping: dict[int, str] = {}
    used_names: set[str] = set()

    def take(mask: pd.Series, name: str) -> None:
        nonlocal remaining
        hits = remaining.loc[mask]
        if hits.empty:
            return
        # Prefer the most populous matching cluster.
        hits = hits.sort_values("n", ascending=False)
        cid = int(hits.iloc[0]["cluster"])
        mapping[cid] = name
        used_names.add(name)
        remaining = remaining.loc[remaining["cluster"] != cid]

    # High-RUWE proxy first when available.
    if "ruwe_med" in remaining.columns:
        take(remaining["ruwe_med"] >= ruwe_high, "binary/blend proxy")

    take(remaining["absolute_g_mag_med"] >= 10.0, "WD")
    take(
        (remaining["absolute_g_mag_med"] >= -0.5)
        & (remaining["absolute_g_mag_med"] <= 2.0)
        & (remaining["bp_rp_med"] >= 0.8)
        & (remaining["bp_rp_med"] <= 1.8),
        "red clump",
    )
    take(
        (remaining["absolute_g_mag_med"] < 3.5)
        & (remaining["bp_rp_med"] >= 1.0),
        "RGB / giants",
    )
    take(
        (remaining["absolute_g_mag_med"] >= 3.0)
        & (remaining["absolute_g_mag_med"] < 11.0),
        "main sequence",
    )

    # Fallback: locus / quality tags from centroids (box vote only for WD/RC/giants).
    leftover = remaining.sort_values("n", ascending=False).copy()
    ruwe_meds = (
        leftover["ruwe_med"].astype(float)
        if "ruwe_med" in leftover.columns
        else None
    )
    poe_meds = (
        leftover["poe_med"].astype(float)
        if "poe_med" in leftover.columns
        else None
    )
    for _, row in leftover.iterrows():
        cid = int(row["cluster"])
        mg = float(row["absolute_g_mag_med"])
        colour = float(row["bp_rp_med"])
        ruwe_m = float(row["ruwe_med"]) if "ruwe_med" in row.index else np.nan
        poe_m = float(row["poe_med"]) if "poe_med" in row.index else np.nan

        box_vote = None
        if box_labels is not None and cluster_labels is not None:
            members = np.asarray(box_labels)[np.asarray(cluster_labels) == cid]
            if len(members):
                named = members[members != "other"]
                if len(named):
                    vals, counts = np.unique(named, return_counts=True)
                    top = str(vals[np.argmax(counts)])
                    if top in {"WD", "red clump", "RGB / giants"} and counts.max() >= 0.15 * len(
                        members
                    ):
                        box_vote = top

        if box_vote is not None:
            base = box_vote
        elif mg >= 10.0 and colour < 1.2:
            base = "WD"
        elif mg <= 2.0 and 0.8 <= colour <= 1.8:
            base = "red clump"
        elif mg < 3.5 and colour >= 1.0:
            base = "RGB / giants"
        elif (
            ruwe_meds is not None
            and np.isfinite(ruwe_m)
            and ruwe_m >= float(ruwe_meds.quantile(0.75))
            and ruwe_m >= 1.1
        ):
            base = "binary/blend proxy"
        elif (
            poe_meds is not None
            and np.isfinite(poe_m)
            and poe_m >= float(poe_meds.quantile(0.75))
            and poe_m >= 50.0
        ):
            base = "nearby / high-poe"
        elif colour >= 1.7:
            base = "lower MS"
        elif mg < 5.5:
            base = "upper MS / turnoff"
        else:
            base = "main sequence"

        name = base if base not in used_names else f"{base} ({cid})"
        mapping[cid] = name
        used_names.add(name)
    return mapping


def confusion_cluster_vs_box(
    cluster_labels: ArrayLike,
    box_labels: ArrayLike,
    *,
    cluster_names: dict[int, str] | None = None,
) -> pd.DataFrame:
    """Counts of unsupervised cluster id vs heuristic CMD box."""
    clusters = np.asarray(cluster_labels)
    boxes = np.asarray(box_labels)
    table = (
        pd.crosstab(
            pd.Series(clusters, name="cluster"),
            pd.Series(boxes, name="heuristic_box"),
        )
        .sort_index()
    )
    if cluster_names:
        table = table.rename(index=lambda c: f"{c}: {cluster_names.get(int(c), '?')}")
    return table


def threshold_silhouette_grid(
    frame: pd.DataFrame,
    *,
    poe_values: Sequence[float] = (5.0, 10.0, 20.0),
    ruwe_values: Sequence[float | None] = (1.4, None),
    parallax_min_values: Sequence[float] = (0.0, 2.0),
    n_subsample: int = 20_000,
    k_min: int = 3,
    k_max: int = 7,
    random_state: int = 0,
) -> pd.DataFrame:
    """Small grid over exploration cuts → best-$k$ silhouette summary."""
    from gaia_common.cmd_filters import apply_cmd_exploration_cuts

    rows: list[dict[str, float | int | None]] = []
    for poe in poe_values:
        for ruwe_max in ruwe_values:
            for parallax_min in parallax_min_values:
                cut = apply_cmd_exploration_cuts(
                    frame,
                    parallax_over_error_min=float(poe),
                    ruwe_max=ruwe_max,
                    parallax_min_mas=float(parallax_min),
                )
                if len(cut) < 500:
                    rows.append(
                        {
                            "poe_min": float(poe),
                            "ruwe_max": ruwe_max,
                            "parallax_min": float(parallax_min),
                            "n": int(len(cut)),
                            "best_k": None,
                            "silhouette": None,
                        }
                    )
                    continue
                sub = stratified_subsample(
                    cut, n_subsample, random_state=random_state
                )
                features = build_feature_matrix(sub)
                pca = run_pca(features.X)
                # Use first components that explain most structure (cap at 4).
                n_use = min(4, pca.X_pca.shape[1])
                km = choose_kmeans(
                    pca.X_pca[:, :n_use],
                    k_min=k_min,
                    k_max=k_max,
                    random_state=random_state,
                )
                rows.append(
                    {
                        "poe_min": float(poe),
                        "ruwe_max": ruwe_max,
                        "parallax_min": float(parallax_min),
                        "n": int(len(cut)),
                        "best_k": int(km.n_clusters),
                        "silhouette": float(km.silhouette),
                    }
                )
    return pd.DataFrame(rows)


@dataclass(frozen=True)
class RidgeTrack:
    """Per-colour-bin modal $M_G$ track (CMD density ridge)."""

    colour: np.ndarray
    absolute_g_mag: np.ndarray
    counts: np.ndarray
    kind: str  # "ms" or "giant"


@dataclass(frozen=True)
class HDBSCANResult:
    """HDBSCAN labels in CMD (optional RUWE) space."""

    labels: np.ndarray
    n_clusters: int
    n_noise: int
    probabilities: np.ndarray
    feature_names: tuple[str, ...]


def cmd_ridge_track(
    bp_rp: ArrayLike,
    absolute_g_mag: ArrayLike,
    *,
    colour_min: float = 0.2,
    colour_max: float = 3.2,
    n_bins: int = 40,
    mg_min: float = -2.0,
    mg_max: float = 14.0,
    mg_bins: int = 80,
    min_count: int = 15,
    prefer: str = "faint",
) -> RidgeTrack:
    """Extract a CMD density ridge: modal $M_G$ in each colour bin.

    ``prefer="faint"`` picks the fainter mode when multimodal (MS under giants);
    ``prefer="bright"`` picks the brighter mode (giant/RC side of the field).
    """
    x = np.asarray(bp_rp, dtype=float)
    y = np.asarray(absolute_g_mag, dtype=float)
    ok = np.isfinite(x) & np.isfinite(y)
    ok &= (x >= colour_min) & (x <= colour_max) & (y >= mg_min) & (y <= mg_max)
    x, y = x[ok], y[ok]

    edges = np.linspace(colour_min, colour_max, n_bins + 1)
    centres = 0.5 * (edges[:-1] + edges[1:])
    mg_edges = np.linspace(mg_min, mg_max, mg_bins + 1)
    track_c: list[float] = []
    track_m: list[float] = []
    track_n: list[int] = []

    for i in range(n_bins):
        in_bin = (x >= edges[i]) & (x < edges[i + 1])
        n = int(in_bin.sum())
        if n < min_count:
            continue
        hist, _ = np.histogram(y[in_bin], bins=mg_edges)
        if hist.max() <= 0:
            continue
        # Modes: local peaks above half the bin max (simple).
        peak_idx = np.where(
            (hist >= 0.45 * hist.max())
            & (hist >= np.roll(hist, 1))
            & (hist >= np.roll(hist, -1))
        )[0]
        if len(peak_idx) == 0:
            peak_idx = np.array([int(np.argmax(hist))])
        peak_mags = 0.5 * (mg_edges[peak_idx] + mg_edges[peak_idx + 1])
        if prefer == "bright":
            chosen = float(peak_mags.min())
        else:
            # Prefer the mode nearest the MS diagonal heuristic.
            ms_guess = 3.5 + 3.2 * centres[i]
            chosen = float(peak_mags[np.argmin(np.abs(peak_mags - ms_guess))])
        track_c.append(float(centres[i]))
        track_m.append(chosen)
        track_n.append(n)

    kind = "giant" if prefer == "bright" else "ms"
    return RidgeTrack(
        colour=np.asarray(track_c, dtype=float),
        absolute_g_mag=np.asarray(track_m, dtype=float),
        counts=np.asarray(track_n, dtype=int),
        kind=kind,
    )


def interpolate_ridge_mg(ridge: RidgeTrack, bp_rp: ArrayLike) -> np.ndarray:
    """Interpolate ridge $M_G$ at given colours (NaN outside ridge span)."""
    x = np.asarray(bp_rp, dtype=float)
    if len(ridge.colour) < 2:
        return np.full(x.shape, np.nan)
    out = np.interp(x, ridge.colour, ridge.absolute_g_mag, left=np.nan, right=np.nan)
    return out


def assign_known_sequences(
    bp_rp: ArrayLike,
    absolute_g_mag: ArrayLike,
    *,
    ruwe: ArrayLike | None = None,
    ms_ridge: RidgeTrack | None = None,
    ms_halfwidth: float = 0.55,
    binary_offset: float = 0.75,
    binary_halfwidth: float = 0.25,
    ruwe_binary: float = 1.35,
) -> np.ndarray:
    """Assign course-vocabulary sequence labels from boxes + MS ridge proximity.

    Priority (high → low): WD, red clump, RGB/giants, binary proxy (equal-mass
    locus above MS, optionally reinforced by elevated RUWE), main sequence, other.
    """
    x = np.asarray(bp_rp, dtype=float)
    y = np.asarray(absolute_g_mag, dtype=float)
    labels = np.full(len(x), "other", dtype=object)

    if ms_ridge is None:
        ms_ridge = cmd_ridge_track(x, y, prefer="faint")
    ridge_mg = interpolate_ridge_mg(ms_ridge, x)
    delta = ridge_mg - y  # >0 ⇒ brighter than ridge
    near_ms = np.isfinite(ridge_mg) & (np.abs(delta) <= ms_halfwidth)
    above_ms = np.isfinite(ridge_mg) & (
        np.abs(delta - binary_offset) <= binary_halfwidth
    )

    # Broad MS from ridge (overwritten by higher-priority loci below).
    labels[near_ms] = "main sequence"

    boxes = CMD_POPULATION_BOXES
    giants = (
        (x >= boxes["RGB / giants"]["bp_rp_min"])
        & (x <= boxes["RGB / giants"]["bp_rp_max"])
        & (y >= boxes["RGB / giants"]["mg_min"])
        & (y <= boxes["RGB / giants"]["mg_max"])
        & (y < 3.0)
    )
    labels[giants] = "RGB / giants"

    rc = (
        (x >= boxes["red clump"]["bp_rp_min"])
        & (x <= boxes["red clump"]["bp_rp_max"])
        & (y >= boxes["red clump"]["mg_min"])
        & (y <= boxes["red clump"]["mg_max"])
    )
    labels[rc] = "red clump"

    wd = (
        (x >= boxes["WD"]["bp_rp_min"])
        & (x <= boxes["WD"]["bp_rp_max"])
        & (y >= boxes["WD"]["mg_min"])
        & (y <= boxes["WD"]["mg_max"])
        & (y > 9.0 + 4.5 * x)
    )
    labels[wd] = "WD"

    # Equal-mass binary locus above MS; RUWE boost only inside that band.
    binary = above_ms.copy()
    if ruwe is not None:
        r = pd.to_numeric(pd.Series(np.asarray(ruwe)), errors="coerce").to_numpy()
        binary |= (
            np.isfinite(r)
            & (r >= ruwe_binary)
            & np.isfinite(ridge_mg)
            & (delta > 0.25)
            & (delta < 1.2)
        )
    protect = np.isin(labels, ["WD", "red clump", "RGB / giants"])
    labels[binary & ~protect] = "binary/blend proxy"

    return labels


def residual_cmd_density(
    bp_rp: ArrayLike,
    absolute_g_mag: ArrayLike,
    known_labels: ArrayLike,
    *,
    known_set: Sequence[str] = ("main sequence", "red clump", "RGB / giants", "WD"),
    xlim: tuple[float, float] = (-0.5, 3.5),
    ylim: tuple[float, float] = (-2.0, 14.0),
    bins: int = 120,
) -> tuple[np.ndarray, np.ndarray, tuple[float, float, float, float]]:
    """2-D counts of stars *not* in known sequences (residual field).

    Returns ``(residual_hist, full_hist, extent)`` with hist shape (ny, nx),
    row 0 = bright ($M_G$ = ylim[0]).
    """
    x = np.asarray(bp_rp, dtype=float)
    y = np.asarray(absolute_g_mag, dtype=float)
    known = np.asarray(known_labels)
    ok = np.isfinite(x) & np.isfinite(y)
    residual = ok & ~np.isin(known, list(known_set))
    full_hist, _, _ = np.histogram2d(x[ok], y[ok], bins=bins, range=[xlim, ylim])
    resid_hist, _, _ = np.histogram2d(
        x[residual], y[residual], bins=bins, range=[xlim, ylim]
    )
    extent = (xlim[0], xlim[1], ylim[0], ylim[1])
    return resid_hist.T, full_hist.T, extent


def find_residual_peaks(
    residual_hist: np.ndarray,
    extent: tuple[float, float, float, float],
    *,
    min_count: int = 25,
    max_peaks: int = 5,
) -> pd.DataFrame:
    """Local maxima in residual CMD density (candidate unknown overdensities)."""
    h = residual_hist
    if h.size == 0 or h.max() <= 0:
        return pd.DataFrame(columns=["bp_rp", "absolute_g_mag", "count"])
    # Simple 8-neighbour peaks.
    from scipy.ndimage import maximum_filter

    local_max = maximum_filter(h, size=5) == h
    peaks = np.argwhere(local_max & (h >= min_count))
    x0, x1, y0, y1 = extent
    ny, nx = h.shape
    rows = []
    for iy, ix in peaks:
        rows.append(
            {
                "bp_rp": x0 + (ix + 0.5) * (x1 - x0) / nx,
                "absolute_g_mag": y0 + (iy + 0.5) * (y1 - y0) / ny,
                "count": int(h[iy, ix]),
            }
        )
    out = pd.DataFrame(rows).sort_values("count", ascending=False).head(max_peaks)
    return out.reset_index(drop=True)


def flag_binary_sequence_candidate(
    bp_rp: ArrayLike,
    absolute_g_mag: ArrayLike,
    ms_ridge: RidgeTrack,
    *,
    offset: float = 0.75,
    halfwidth: float = 0.30,
) -> np.ndarray:
    """Boolean mask for stars ~0.75 mag above the MS ridge (equal-mass binary locus)."""
    ridge_mg = interpolate_ridge_mg(ms_ridge, bp_rp)
    y = np.asarray(absolute_g_mag, dtype=float)
    delta = ridge_mg - y  # positive ⇒ brighter than ridge
    return np.isfinite(ridge_mg) & (np.abs(delta - offset) <= halfwidth)


def run_hdbscan_cmd(
    bp_rp: ArrayLike,
    absolute_g_mag: ArrayLike,
    *,
    ruwe: ArrayLike | None = None,
    ruwe_weight: float = 0.35,
    min_cluster_size: int = 80,
    min_samples: int = 15,
    sample_size: int | None = 40_000,
    random_state: int = 0,
) -> tuple[HDBSCANResult, np.ndarray]:
    """HDBSCAN on standardized $(\\mathrm{BP}-\\mathrm{RP},\\,M_G)$ (+ optional RUWE).

    Returns ``(result, index_into_original)`` for the fitted rows (finite only,
    optionally subsampled). Labels use $-1$ for noise.
    """
    import hdbscan
    from sklearn.preprocessing import StandardScaler

    x = np.asarray(bp_rp, dtype=float)
    y = np.asarray(absolute_g_mag, dtype=float)
    ok = np.isfinite(x) & np.isfinite(y)
    idx = np.flatnonzero(ok)
    cols = [x[ok], y[ok]]
    names: list[str] = ["bp_rp", "absolute_g_mag"]
    if ruwe is not None:
        r = pd.to_numeric(pd.Series(np.asarray(ruwe)), errors="coerce").to_numpy()
        r = np.where(np.isfinite(r), r, 1.0)
        cols.append(r[ok] * ruwe_weight)
        names.append("ruwe_weighted")
        finite_r = np.isfinite(
            pd.to_numeric(pd.Series(np.asarray(ruwe)), errors="coerce").to_numpy()
        )
        # keep idx aligned with ok already; ruwe fill handles NA
        _ = finite_r

    X_raw = np.column_stack(cols)
    if sample_size is not None and len(X_raw) > sample_size:
        rng = np.random.default_rng(random_state)
        take = rng.choice(len(X_raw), size=sample_size, replace=False)
        X_raw = X_raw[take]
        idx = idx[take]

    scaler = StandardScaler()
    X = scaler.fit_transform(X_raw)
    clusterer = hdbscan.HDBSCAN(
        min_cluster_size=min_cluster_size,
        min_samples=min_samples,
        metric="euclidean",
    )
    labels = clusterer.fit_predict(X)
    probs = getattr(clusterer, "probabilities_", np.ones(len(labels)))
    n_clusters = int(len(set(labels)) - (1 if -1 in labels else 0))
    n_noise = int(np.sum(labels == -1))
    result = HDBSCANResult(
        labels=labels,
        n_clusters=n_clusters,
        n_noise=n_noise,
        probabilities=np.asarray(probs, dtype=float),
        feature_names=tuple(names),
    )
    return result, idx


def ridge_recovery_rates(
    known_labels: ArrayLike,
    box_labels: ArrayLike,
) -> pd.DataFrame:
    """Fraction of heuristic-box stars recovered by known-sequence labels."""
    known = np.asarray(known_labels)
    boxes = np.asarray(box_labels)
    rows = []
    for name in ("WD", "red clump", "RGB / giants", "main sequence"):
        in_box = boxes == name
        n_box = int(in_box.sum())
        if n_box == 0:
            rows.append({"sequence": name, "n_box": 0, "n_recovered": 0, "recovery": np.nan})
            continue
        n_rec = int(((known == name) & in_box).sum())
        rows.append(
            {
                "sequence": name,
                "n_box": n_box,
                "n_recovered": n_rec,
                "recovery": n_rec / n_box,
            }
        )
    return pd.DataFrame(rows)
