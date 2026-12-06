#!/usr/bin/env python3
"""Export ridge / HDBSCAN / residual / k-means-foil figures for the writeup."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.cmd_filters import apply_cmd_exploration_cuts
from gaia_common.clustering import (
    assign_heuristic_box,
    assign_known_sequences,
    build_feature_matrix,
    choose_kmeans,
    cmd_ridge_track,
    confusion_cluster_vs_box,
    find_residual_peaks,
    flag_binary_sequence_candidate,
    name_clusters_from_centroids,
    cluster_centroids_cmd,
    residual_cmd_density,
    ridge_recovery_rates,
    run_hdbscan_cmd,
    run_pca,
    segment_cmd_density,
    stratified_subsample,
    threshold_silhouette_grid,
)
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample


def _save(fig: plt.Figure, *dests: Path) -> None:
    for dest in dests:
        dest.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(dest, dpi=160, bbox_inches="tight")
    plt.close(fig)


def _df_to_booktabs(df: pd.DataFrame, float_cols: set[str] | None = None) -> str:
    float_cols = float_cols or set()
    lines = [
        r"\begin{tabular}{" + ("l" * len(df.columns)) + "}",
        r"\toprule",
        " & ".join(str(c).replace("_", r"\_") for c in df.columns) + r" \\",
        r"\midrule",
    ]
    for _, row in df.iterrows():
        cells = []
        for col, val in row.items():
            if val is None or (isinstance(val, float) and not np.isfinite(val)):
                cells.append("---")
            elif col in float_cols or (isinstance(val, float) and col != "n"):
                cells.append(f"{float(val):.3f}")
            else:
                cells.append(str(val).replace("_", r"\_"))
        lines.append(" & ".join(cells) + r" \\")
    lines.extend([r"\bottomrule", r"\end{tabular}"])
    return "\n".join(lines) + "\n"


def _scatter_labels(
    ax: plt.Axes,
    bp_rp: pd.Series,
    mg: pd.Series,
    labels: np.ndarray,
    *,
    title: str,
    order: list[str] | None = None,
) -> None:
    cmap = plt.get_cmap("tab10")
    uniq = order or sorted(pd.unique(labels), key=str)
    for i, name in enumerate(uniq):
        m = labels == name
        if not np.any(m):
            continue
        ax.scatter(
            bp_rp[m],
            mg[m],
            s=3,
            alpha=0.35,
            color=cmap(i % 10),
            label=f"{name} (N={int(m.sum()):,})",
            rasterized=True,
        )
    ax.set_xlabel(r"$\mathrm{BP}-\mathrm{RP}$ (mag)")
    ax.set_ylabel(r"$M_G$ (mag)")
    ax.set_xlim(-0.5, 3.5)
    ax.set_ylim(14.0, -2.0)
    ax.legend(markerscale=4, fontsize=7, loc="upper right", frameon=True)
    ax.set_title(title)


def main() -> None:
    paths = analysis_paths("04-cmd-population-clusters")
    poc = analysis_paths("01-poc-hr-diagram")
    fig_dir = paths.img_dir
    tab_dir = paths.img_dir
    fig_dir.mkdir(parents=True, exist_ok=True)
    tab_dir.mkdir(parents=True, exist_ok=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    raw = add_absolute_g_mag(load_sample(poc.sample_parquet_path))
    filtered = apply_cmd_exploration_cuts(
        raw,
        parallax_over_error_min=10.0,
        ruwe_max=1.4,
        parallax_min_mas=0.0,
        g_mag_max=20.0,
        colour_error_max=0.05,
    )

    # Compact threshold grid (k-means foil diagnostics only).
    grid = threshold_silhouette_grid(
        raw,
        poe_values=(10.0, 20.0),
        ruwe_values=(1.4, None),
        parallax_min_values=(0.0, 2.0),
        n_subsample=12_000,
    )
    grid_tex = grid.copy()
    grid_tex["ruwe_max"] = grid_tex["ruwe_max"].map(
        lambda v: "open" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:g}"
    )
    (tab_dir / "threshold_grid.tex").write_text(
        _df_to_booktabs(
            grid_tex.rename(
                columns={
                    "poe_min": "poe min",
                    "ruwe_max": "RUWE max",
                    "parallax_min": "parallax min",
                    "best_k": "best k",
                }
            ),
            float_cols={"silhouette"},
        )
    )

    ms_ridge = cmd_ridge_track(
        filtered["bp_rp"], filtered["absolute_g_mag"], prefer="faint"
    )
    known = assign_known_sequences(
        filtered["bp_rp"],
        filtered["absolute_g_mag"],
        ruwe=filtered["ruwe"] if "ruwe" in filtered.columns else None,
        ms_ridge=ms_ridge,
    )
    boxes = assign_heuristic_box(filtered["bp_rp"], filtered["absolute_g_mag"])
    recovery = ridge_recovery_rates(known, boxes)
    (tab_dir / "recovery.tex").write_text(
        _df_to_booktabs(recovery, float_cols={"recovery"})
    )

    confusion_known = confusion_cluster_vs_box(known, boxes)
    # String labels as "cluster" index — crosstab uses known names directly.
    (tab_dir / "confusion.tex").write_text(
        _df_to_booktabs(confusion_known.reset_index())
    )

    # --- Figure: known sequences + MS ridge ---
    fig, ax = plt.subplots(figsize=(8.0, 7.0))
    _scatter_labels(
        ax,
        filtered["bp_rp"],
        filtered["absolute_g_mag"],
        known,
        title=rf"Known sequences (ridge + boxes, $N={len(filtered):,}$)",
        order=[
            "main sequence",
            "binary/blend proxy",
            "RGB / giants",
            "red clump",
            "WD",
            "other",
        ],
    )
    if len(ms_ridge.colour):
        ax.plot(
            ms_ridge.colour,
            ms_ridge.absolute_g_mag,
            color="k",
            lw=1.5,
            label="MS ridge",
        )
        ax.legend(markerscale=4, fontsize=7, loc="upper right")
    fig.tight_layout()
    _save(fig, fig_dir / "cmd_known_sequences.png", paths.img_dir / "cmd_known_sequences.png")

    # --- Residual density + binary candidate ---
    resid, full, extent = residual_cmd_density(
        filtered["bp_rp"], filtered["absolute_g_mag"], known
    )
    peaks = find_residual_peaks(resid, extent, min_count=20, max_peaks=5)
    binary_mask = flag_binary_sequence_candidate(
        filtered["bp_rp"], filtered["absolute_g_mag"], ms_ridge
    )
    (tab_dir / "residual_peaks.tex").write_text(
        _df_to_booktabs(peaks, float_cols={"bp_rp", "absolute_g_mag"})
        if len(peaks)
        else r"\emph{No residual peaks above threshold.}" + "\n"
    )

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.2))
    x0, x1, y0, y1 = extent
    im0 = axes[0].imshow(
        np.log1p(full), origin="lower", extent=extent, cmap="viridis", aspect="auto"
    )
    axes[0].plot(ms_ridge.colour, ms_ridge.absolute_g_mag, "w-", lw=1.2)
    axes[0].set_ylim(y1, y0)
    axes[0].set_title("Full CMD density + MS ridge")
    axes[0].set_xlabel(r"$\mathrm{BP}-\mathrm{RP}$ (mag)")
    axes[0].set_ylabel(r"$M_G$ (mag)")
    fig.colorbar(im0, ax=axes[0], fraction=0.046, label=r"$\log_{10} N$")

    im1 = axes[1].imshow(
        np.log1p(resid), origin="lower", extent=extent, cmap="magma", aspect="auto"
    )
    axes[1].set_ylim(y1, y0)
    axes[1].set_title(
        rf"Residual (known masked); binary cand. $N={int(binary_mask.sum()):,}$"
    )
    axes[1].set_xlabel(r"$\mathrm{BP}-\mathrm{RP}$ (mag)")
    axes[1].set_ylabel(r"$M_G$ (mag)")
    if len(peaks):
        axes[1].scatter(
            peaks["bp_rp"],
            peaks["absolute_g_mag"],
            s=40,
            facecolors="none",
            edgecolors="cyan",
            lw=1.2,
            label="residual peaks",
        )
        axes[1].legend(fontsize=8)
    fig.colorbar(im1, ax=axes[1], fraction=0.046, label=r"residual $\log_{10} N$")
    fig.tight_layout()
    _save(fig, fig_dir / "cmd_residual.png", paths.img_dir / "cmd_residual.png")

    # --- HDBSCAN ---
    fit = stratified_subsample(filtered, 40_000, random_state=0).reset_index(drop=True)
    hdb, hdb_idx = run_hdbscan_cmd(
        fit["bp_rp"],
        fit["absolute_g_mag"],
        ruwe=fit["ruwe"] if "ruwe" in fit.columns else None,
        sample_size=None,
        min_cluster_size=120,
        min_samples=20,
    )
    hdb_labels_full = np.full(len(fit), -1, dtype=int)
    hdb_labels_full[hdb_idx] = hdb.labels
    bp = fit["bp_rp"].to_numpy()
    mg = fit["absolute_g_mag"].to_numpy()

    fig, ax = plt.subplots(figsize=(8.0, 7.0))
    cmap = plt.get_cmap("tab10")
    noise = hdb_labels_full == -1
    ax.scatter(
        bp[noise],
        mg[noise],
        s=2,
        c="0.75",
        alpha=0.2,
        label=f"noise (N={int(noise.sum()):,})",
        rasterized=True,
    )
    for cid in sorted(c for c in np.unique(hdb_labels_full) if c >= 0):
        m = hdb_labels_full == cid
        ax.scatter(
            bp[m],
            mg[m],
            s=3,
            alpha=0.4,
            color=cmap(int(cid) % 10),
            label=f"HDBSCAN {cid} (N={int(m.sum()):,})",
            rasterized=True,
        )
    ax.set_xlabel(r"$\mathrm{BP}-\mathrm{RP}$ (mag)")
    ax.set_ylabel(r"$M_G$ (mag)")
    ax.set_xlim(-0.5, 3.5)
    ax.set_ylim(14, -2)
    ax.legend(markerscale=4, fontsize=7, loc="upper right")
    ax.set_title(
        rf"HDBSCAN on CMD (+ RUWE); $n_{{\mathrm{{cl}}}}={hdb.n_clusters}$, "
        rf"noise={hdb.n_noise:,}"
    )
    fig.tight_layout()
    _save(fig, fig_dir / "cmd_hdbscan.png", paths.img_dir / "cmd_hdbscan.png")

    # --- k-means foil ---
    features = build_feature_matrix(fit)
    pca = run_pca(features.X)
    n_use = min(4, pca.X_pca.shape[1])
    km = choose_kmeans(pca.X_pca[:, :n_use], k_min=3, k_max=7, random_state=0)
    centroids = cluster_centroids_cmd(features.frame, km.labels)
    box_fit = assign_heuristic_box(
        features.frame["bp_rp"], features.frame["absolute_g_mag"]
    )
    names = name_clusters_from_centroids(
        centroids, box_labels=box_fit, cluster_labels=km.labels
    )

    fig, axes = plt.subplots(1, 2, figsize=(12.0, 5.5))
    _scatter_labels(
        axes[0],
        filtered["bp_rp"],
        filtered["absolute_g_mag"],
        known,
        title="Physics: known sequences",
        order=[
            "main sequence",
            "binary/blend proxy",
            "RGB / giants",
            "red clump",
            "WD",
            "other",
        ],
    )
    cmap = plt.get_cmap("tab10")
    for cid in sorted(np.unique(km.labels)):
        m = km.labels == cid
        axes[1].scatter(
            features.frame.loc[m, "bp_rp"],
            features.frame.loc[m, "absolute_g_mag"],
            s=3,
            alpha=0.35,
            color=cmap(int(cid) % 10),
            label=f"{cid}: {names[int(cid)]}",
            rasterized=True,
        )
    axes[1].set_xlabel(r"$\mathrm{BP}-\mathrm{RP}$ (mag)")
    axes[1].set_ylabel(r"$M_G$ (mag)")
    axes[1].set_xlim(-0.5, 3.5)
    axes[1].set_ylim(14, -2)
    axes[1].legend(markerscale=4, fontsize=7, loc="upper right")
    axes[1].set_title(
        rf"$k$-means foil ($k={km.n_clusters}$, sil={km.silhouette:.3f})"
    )
    fig.tight_layout()
    _save(
        fig,
        fig_dir / "cmd_kmeans_foil.png",
        paths.img_dir / "cmd_kmeans_foil.png",
        fig_dir / "cmd_kmeans.png",
        paths.img_dir / "cmd_kmeans.png",
    )

    # OpenCV contours (morphology companion)
    seg = segment_cmd_density(
        filtered["bp_rp"], filtered["absolute_g_mag"], bins=256, thresh_percentile=70.0
    )
    fig, ax = plt.subplots(figsize=(8.0, 7.0))
    x0, x1, y0, y1 = seg.extent
    ax.imshow(seg.image, origin="lower", extent=seg.extent, cmap="viridis", aspect="auto")
    h, w = seg.image.shape
    for cnt in seg.contours:
        pts = cnt.reshape(-1, 2).astype(float)
        xs = x0 + (pts[:, 0] + 0.5) * (x1 - x0) / w
        ys = y0 + (pts[:, 1] + 0.5) * (y1 - y0) / h
        ax.plot(xs, ys, color="cyan", lw=1.2)
    ax.plot(ms_ridge.colour, ms_ridge.absolute_g_mag, "w-", lw=1.2)
    ax.set_xlabel(r"$\mathrm{BP}-\mathrm{RP}$ (mag)")
    ax.set_ylabel(r"$M_G$ (mag)")
    ax.set_xlim(x0, x1)
    ax.set_ylim(y1, y0)
    ax.set_title(rf"OpenCV density contours + MS ridge ($N={len(filtered):,}$)")
    fig.tight_layout()
    _save(fig, fig_dir / "cmd_opencv.png", paths.img_dir / "cmd_opencv.png")

    # Scree kept for foil appendix-ish panel
    fig, ax = plt.subplots(figsize=(6.0, 4.0))
    comps = np.arange(1, len(pca.explained_variance_ratio) + 1)
    ax.bar(comps, pca.explained_variance_ratio, color="C0", alpha=0.85)
    ax.plot(comps, np.cumsum(pca.explained_variance_ratio), "o-", color="C1")
    ax.set_xlabel("Principal component")
    ax.set_ylabel("Explained variance fraction")
    ax.set_title("PCA scree (k-means foil features)")
    fig.tight_layout()
    _save(fig, fig_dir / "pca_scree.png", paths.img_dir / "pca_scree.png")

    meta = {
        "n_parent": int(len(raw)),
        "n_filtered": int(len(filtered)),
        "method": "ridge+HDBSCAN+residual; k-means foil",
        "known_counts": {
            str(k): int(v) for k, v in pd.Series(known).value_counts().items()
        },
        "hdbscan": {
            "n_clusters": hdb.n_clusters,
            "n_noise": hdb.n_noise,
            "n_fit": int(len(hdb.labels)),
        },
        "binary_sequence_candidates": int(binary_mask.sum()),
        "residual_peaks": peaks.to_dict(orient="records"),
        "kmeans_foil": {
            "best_k": int(km.n_clusters),
            "silhouette": float(km.silhouette),
            "cluster_names": {str(k): v for k, v in names.items()},
        },
        "figures": [
            "cmd_known_sequences.png",
            "cmd_hdbscan.png",
            "cmd_residual.png",
            "cmd_kmeans_foil.png",
            "cmd_opencv.png",
            "pca_scree.png",
        ],
    }
    (fig_dir / "export_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(
        f"sequences={dict(pd.Series(known).value_counts())} "
        f"HDBSCAN n_cl={hdb.n_clusters} binary_cand={int(binary_mask.sum())} → {fig_dir}"
    )


if __name__ == "__main__":
    main()
