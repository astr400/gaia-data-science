#!/usr/bin/env python3
"""Bayestar 3D dust probe vs SFD / Gaia A0 (cut if maps unavailable)."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.dust_sfd import configure_dustmaps, ebv_sfd
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

R_V = 3.1
MAX_ROWS = 8_000


def _try_bayestar(l, b, dist_pc: np.ndarray) -> tuple[np.ndarray | None, str]:
    """Return E(B-V) at distance or (None, reason)."""
    try:
        from astropy.coordinates import SkyCoord
        import astropy.units as u
        from dustmaps.bayestar import BayestarQuery
    except Exception as exc:  # noqa: BLE001
        return None, f"import_failed: {exc}"

    configure_dustmaps()
    try:
        query = BayestarQuery(max_samples=1, version="bayestar2019")
        version = "bayestar2019"
    except Exception:
        try:
            query = BayestarQuery(max_samples=1, version="bayestar2017")
            version = "bayestar2017"
        except Exception as exc:  # noqa: BLE001
            return None, f"query_init_failed: {exc}"

    try:
        coords = SkyCoord(
            l=np.asarray(l, dtype=float) * u.deg,
            b=np.asarray(b, dtype=float) * u.deg,
            distance=np.asarray(dist_pc, dtype=float) * u.pc,
            frame="galactic",
        )
        ebv = np.asarray(query(coords, mode="median"), dtype=float)
        if not np.isfinite(ebv).any():
            return None, f"{version}: all-nan query result"
        return ebv, version
    except Exception as exc:  # noqa: BLE001
        return None, f"query_failed: {exc}"


def main() -> None:
    paths = analysis_paths("21-07-bayestar3d-dust")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    t0 = time.perf_counter()

    frame = add_absolute_g_mag(
        load_sample(analysis_paths("14-01-tge-vs-stellar-extinction").sample_parquet_path)
    )
    frame = frame.dropna(subset=["l", "b", "parallax"]).copy()
    frame = frame.loc[(frame["parallax"] > 0) & (frame["b"].abs() > 15)].copy()
    if len(frame) > MAX_ROWS:
        frame = frame.sample(n=MAX_ROWS, random_state=0).reset_index(drop=True)
    dist_pc = 1000.0 / frame["parallax"].to_numpy(dtype=float)

    star = None
    for col in ("azero_gspphot", "a0_gspphot", "ag_gspphot", "a0_star", "A0"):
        if col in frame.columns:
            star = pd.to_numeric(frame[col], errors="coerce").to_numpy(dtype=float)
            break
    tge = None
    for col in ("a0_tge", "azero_tge", "a0_map", "ag_tge"):
        if col in frame.columns:
            tge = pd.to_numeric(frame[col], errors="coerce").to_numpy(dtype=float)
            break
    # 14-01 may use these names — fall back to any a0* pair
    if star is None:
        a0_cols = [c for c in frame.columns if "a0" in c.lower() or c.lower().startswith("ag")]
        if a0_cols:
            star = pd.to_numeric(frame[a0_cols[0]], errors="coerce").to_numpy(dtype=float)

    probe: dict[str, str] = {}
    try:
        ebv_2d = ebv_sfd(frame["l"], frame["b"])
        a_sfd = R_V * ebv_2d
        probe["sfd"] = "ok"
    except Exception as exc:  # noqa: BLE001
        a_sfd = np.full(len(frame), np.nan)
        probe["sfd"] = f"failed: {exc}"

    ebv_3d, bay_note = _try_bayestar(frame["l"], frame["b"], dist_pc)
    probe["bayestar"] = bay_note

    corr_sfd: float | None = None
    corr_bay: float | None = None

    if ebv_3d is None:
        verdict = "cut"
        fig, ax = plt.subplots(figsize=(7.0, 3.6))
        ax.axis("off")
        ax.text(
            0.02,
            0.95,
            "Bayestar 3D probe\n\n"
            + f"sfd: {probe['sfd']}\n"
            + f"bayestar: {probe['bayestar']}\n\n"
            + "Verdict: cut (maps unavailable or query failed).",
            va="top",
            family="monospace",
            fontsize=9,
        )
        fig.tight_layout()
        fig.savefig(paths.img_dir / "bayestar_probe_status.png", dpi=160)
        plt.close(fig)
        fig, ax = plt.subplots(figsize=(6.0, 4.0))
        ax.text(0.5, 0.5, "Bayestar unavailable — no 3D comparison", ha="center", va="center")
        ax.set_axis_off()
        fig.savefig(paths.img_dir / "bayestar_vs_sfd.png", dpi=160)
        plt.close(fig)
    else:
        a_bay = R_V * ebv_3d
        ref = star if star is not None else tge
        sane = np.isfinite(a_bay) & np.isfinite(a_sfd)
        if ref is not None:
            sane = sane & np.isfinite(ref)
            corr_sfd = float(np.corrcoef(a_sfd[sane], ref[sane])[0, 1]) if sane.sum() > 5 else float("nan")
            corr_bay = float(np.corrcoef(a_bay[sane], ref[sane])[0, 1]) if sane.sum() > 5 else float("nan")
            improve = np.isfinite(corr_bay) and np.isfinite(corr_sfd) and (corr_bay > corr_sfd + 0.02)
        else:
            corr_sfd = float("nan")
            corr_dist = float(np.corrcoef(a_bay[sane], dist_pc[sane])[0, 1]) if sane.sum() > 5 else 0.0
            corr_bay = float(np.corrcoef(a_bay[sane], a_sfd[sane])[0, 1]) if sane.sum() > 5 else float("nan")
            improve = abs(corr_dist) > 0.05 and np.isfinite(corr_bay)
        verdict = "support" if improve else "cut"

        fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.5))
        axes[0].scatter(
            a_sfd[sane],
            a_bay[sane],
            s=6,
            c=np.abs(frame.loc[sane, "b"]),
            cmap="viridis",
            alpha=0.4,
            rasterized=True,
        )
        axes[0].plot([0, 5], [0, 5], "k--", lw=1)
        axes[0].set_xlabel(r"$A_{V,\mathrm{SFD}}$")
        axes[0].set_ylabel(r"$A_{V,\mathrm{Bayestar}}$")
        axes[0].set_title(f"Bayestar vs SFD ({bay_note})")
        axes[1].scatter(
            dist_pc[sane],
            a_bay[sane],
            s=6,
            c=np.abs(frame.loc[sane, "b"]),
            cmap="viridis",
            alpha=0.4,
            rasterized=True,
        )
        axes[1].set_xlabel("distance (pc)")
        axes[1].set_ylabel(r"$A_{V,\mathrm{Bayestar}}$")
        axes[1].set_title("Distance dependence")
        fig.tight_layout()
        fig.savefig(paths.img_dir / "bayestar_vs_sfd.png", dpi=160)
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(6.5, 3.5))
        ax.axis("off")
        ax.text(
            0.02,
            0.9,
            f"probe sfd={probe['sfd']}\nprobe bayestar={probe['bayestar']}\n"
            f"corr_sfd_ref={corr_sfd}\ncorr_bay_ref={corr_bay}\nverdict={verdict}",
            family="monospace",
            fontsize=9,
            va="top",
        )
        fig.savefig(paths.img_dir / "bayestar_probe_status.png", dpi=160)
        plt.close(fig)

    summary = {
        "avenue": "Bayestar 3D dust",
        "device": "cpu",
        "elapsed_s": {"total": round(time.perf_counter() - t0, 3)},
        "n": int(len(frame)),
        "probe": probe,
        "corr_sfd_vs_ref": corr_sfd,
        "corr_bayestar_vs_ref": corr_bay,
        "verdict": verdict,
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"verdict": verdict, "probe": probe}, indent=2))


if __name__ == "__main__":
    main()
