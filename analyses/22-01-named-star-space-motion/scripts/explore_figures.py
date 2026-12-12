#!/usr/bin/env python3
"""Named-star space motion (Tau Ceti pedagogy) vs volume-field UVW."""

from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from astropy import units as u
from astropy.coordinates import Galactic, SkyCoord

from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

# DR4 source_ids verified in the 100 pc volume sample.
TEACHING = (
    # name, source_id, optional literature/midterm RV (km/s) if Gaia RV missing
    ("Tau Ceti", 2452378776434477184, -16.45),  # PS02 midterm Hα Doppler
    ("Barnard's Star", 4472832822427129472, None),
    ("61 Cyg A", 1872046574983497216, None),
    ("Proxima Cen", 5853498713190525696, None),
    ("Kapteyn's Star", 4810594479418041856, None),
)


def _uvw_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Heliocentric Galactic UVW (km/s); U toward GC, V along rotation, W to NGP."""
    c = SkyCoord(
        ra=np.asarray(df["ra"], dtype=float) * u.deg,
        dec=np.asarray(df["dec"], dtype=float) * u.deg,
        distance=(1000.0 / np.asarray(df["parallax"], dtype=float)) * u.pc,
        pm_ra_cosdec=np.asarray(df["pmra"], dtype=float) * u.mas / u.yr,
        pm_dec=np.asarray(df["pmdec"], dtype=float) * u.mas / u.yr,
        radial_velocity=np.asarray(df["radial_velocity"], dtype=float) * u.km / u.s,
    )
    g = c.transform_to(Galactic())
    cart = g.velocity.d_xyz.to(u.km / u.s).value
    return pd.DataFrame({"U": cart[0], "V": cart[1], "W": cart[2]})


def _uvw_row(row: pd.Series) -> tuple[float, float, float]:
    out = _uvw_frame(pd.DataFrame([row]))
    return float(out["U"].iloc[0]), float(out["V"].iloc[0]), float(out["W"].iloc[0])


def _field_uvw(frame: pd.DataFrame, n_max: int = 25_000, seed: int = 0) -> pd.DataFrame:
    need = ["ra", "dec", "parallax", "pmra", "pmdec", "radial_velocity"]
    sub = frame.dropna(subset=need).copy()
    sub = sub.loc[sub["parallax"] > 0]
    if len(sub) > n_max:
        sub = sub.sample(n=n_max, random_state=seed)
    return _uvw_frame(sub).replace([np.inf, -np.inf], np.nan).dropna()


def main() -> None:
    paths = analysis_paths("22-01-named-star-space-motion")
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()
    t0 = time.perf_counter()

    vol = load_sample(analysis_paths("03-volume-limited-cmd").sample_parquet_path)
    id_map = {sid: (name, lit_rv) for name, sid, lit_rv in TEACHING}
    hits = vol.loc[vol["source_id"].isin(id_map)].copy()

    rows = []
    for name, sid, lit_rv in TEACHING:
        sub = hits.loc[hits["source_id"] == sid]
        if sub.empty:
            rows.append({"name": name, "source_id": sid, "recovered": False})
            continue
        pick = sub.iloc[0]
        plx = float(pick["parallax"])
        dist_pc = 1000.0 / plx
        mu = float(np.hypot(pick["pmra"], pick["pmdec"]))
        v_tan = 4.74 * mu / plx
        rv = float(pick["radial_velocity"]) if pd.notna(pick["radial_velocity"]) else float("nan")
        rv_source = "gaia"
        if not np.isfinite(rv) and lit_rv is not None:
            rv = float(lit_rv)
            rv_source = "midterm_halpha"
        v_tot = float(np.hypot(v_tan, rv)) if np.isfinite(rv) else float("nan")
        dm = 5.0 * np.log10(dist_pc) - 5.0
        u_v_w = (float("nan"), float("nan"), float("nan"))
        if np.isfinite(rv):
            row = pick.copy()
            row["radial_velocity"] = rv
            try:
                u_v_w = _uvw_row(row)
            except Exception:
                pass
        rows.append(
            {
                "name": name,
                "recovered": True,
                "source_id": int(sid),
                "parallax_mas": plx,
                "distance_pc": dist_pc,
                "distance_modulus": float(dm),
                "mu_mas_yr": mu,
                "v_tan_kms": float(v_tan),
                "v_r_kms": rv,
                "v_r_source": rv_source,
                "v_tot_kms": v_tot,
                "U": u_v_w[0],
                "V": u_v_w[1],
                "W": u_v_w[2],
                "phot_g_mean_mag": float(pick["phot_g_mean_mag"]),
                "bp_rp": float(pick["bp_rp"]) if pd.notna(pick["bp_rp"]) else float("nan"),
                "ra": float(pick["ra"]),
                "dec": float(pick["dec"]),
                "pmra": float(pick["pmra"]),
                "pmdec": float(pick["pmdec"]),
            }
        )

    stars = pd.DataFrame(rows)
    stars.to_csv(paths.img_dir / "teaching_stars.csv", index=False)

    field = _field_uvw(vol)
    field_speed = np.hypot(np.hypot(field["U"], field["V"]), field["W"])

    tau = stars.loc[stars["name"] == "Tau Ceti"]
    tau_ok = bool(len(tau) and tau.iloc[0]["recovered"] and np.isfinite(tau.iloc[0]["v_tot_kms"]))
    n_uvw = int(np.isfinite(stars["U"]).sum()) if "U" in stars.columns else 0
    if tau_ok and len(field_speed):
        lo, hi = float(np.nanpercentile(field_speed, 5)), float(np.nanpercentile(field_speed, 95))
        v_tau = float(tau.iloc[0]["v_tot_kms"])
        in_range = lo <= v_tau <= hi
    else:
        lo = hi = v_tau = float("nan")
        in_range = False
    verdict = "support" if tau_ok and n_uvw >= 3 and in_range else "cut"

    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    if tau_ok:
        labels = ["d (pc)", "DM (mag)", r"$v_t$", r"$v_r$", r"$v_{\rm tot}$"]
        vals = [
            float(tau.iloc[0]["distance_pc"]),
            float(tau.iloc[0]["distance_modulus"]),
            float(tau.iloc[0]["v_tan_kms"]),
            float(tau.iloc[0]["v_r_kms"]),
            float(tau.iloc[0]["v_tot_kms"]),
        ]
        ax.bar(range(len(vals)), vals, color="C0", alpha=0.85)
        ax.set_xticks(range(len(vals)))
        ax.set_xticklabels(labels)
        for i, v in enumerate(vals):
            ax.text(i, v, f"{v:.2f}", ha="center", va="bottom", fontsize=8)
        rv_note = tau.iloc[0]["v_r_source"]
        ax.set_title(f"Tau Ceti midterm quantities (Gaia DR4; $v_r$={rv_note})")
        ax.set_ylabel("Value")
    else:
        ax.text(0.5, 0.5, "Tau Ceti not recovered", ha="center", transform=ax.transAxes)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "tau_ceti_midterm_quantities.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.8, 6.0))
    if len(field):
        ax.scatter(field["V"], field["U"], s=2, c="0.75", alpha=0.25, label=f"100 pc field (N={len(field):,})")
    for _, row in stars.iterrows():
        if not row.get("recovered") or not np.isfinite(row.get("U", np.nan)):
            continue
        ax.scatter(row["V"], row["U"], s=60, zorder=3)
        ax.annotate(
            row["name"],
            (row["V"], row["U"]),
            fontsize=7,
            xytext=(4, 4),
            textcoords="offset points",
        )
    ax.axhline(0, color="k", lw=0.4)
    ax.axvline(0, color="k", lw=0.4)
    ax.set_xlabel(r"$V$ (km s$^{-1}$)")
    ax.set_ylabel(r"$U$ (km s$^{-1}$)")
    ax.set_title("Teaching stars on volume $(U,V)$")
    ax.legend(loc="best", fontsize=7)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "uvw_toomre_teaching.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.0, 4.4))
    if len(field_speed):
        ax.hist(field_speed.clip(0, 200), bins=40, density=True, color="0.75", label="100 pc field")
    for _, row in stars.iterrows():
        if row.get("recovered") and np.isfinite(row.get("v_tot_kms", np.nan)):
            ax.axvline(row["v_tot_kms"], lw=1.5, label=f"{row['name']} ({row['v_tot_kms']:.0f})")
    ax.set_xlabel(r"$v_{\rm tot}$ (km s$^{-1}$)")
    ax.set_ylabel("Density")
    ax.set_title("Space speed vs 100 pc field")
    ax.legend(fontsize=6, loc="upper right")
    fig.tight_layout()
    fig.savefig(paths.img_dir / "vtots_vs_field.png", dpi=160)
    plt.close(fig)

    summary = {
        "analysis_id": "22-01-named-star-space-motion",
        "verdict": verdict,
        "n_teaching": len(TEACHING),
        "n_recovered": int(stars["recovered"].sum()) if "recovered" in stars else 0,
        "n_with_uvw": n_uvw,
        "tau_ceti_v_tot_kms": v_tau,
        "tau_ceti_v_r_source": str(tau.iloc[0]["v_r_source"]) if tau_ok else None,
        "field_vtot_p05": lo,
        "field_vtot_p95": hi,
        "tau_in_field_5_95": in_range,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "figures": [
            "tau_ceti_midterm_quantities.png",
            "uvw_toomre_teaching.png",
            "vtots_vs_field.png",
        ],
    }
    (paths.img_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
