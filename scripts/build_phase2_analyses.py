#!/usr/bin/env python3
"""Build Phase-2 stretch analyses: WD sequence, kinematics, young association."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.notebook_io import code_cell, md_cell, write_notebook
from gaia_common.paths import analysis_paths, cache_root
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.query_cache import fetch_selection, write_simple_manifest
from gaia_common.sample import SAMPLE_COLUMNS, load_sample

COLS = ",\n       ".join(SAMPLE_COLUMNS)


def _tangential_speed_kms(pmra: pd.Series, pmdec: pd.Series, parallax: pd.Series) -> pd.Series:
    """Approximate tangential speed (km/s) from PM (mas/yr) and parallax (mas)."""
    mu = np.hypot(pmra.to_numpy(dtype=float), pmdec.to_numpy(dtype=float))
    parallax_arr = parallax.to_numpy(dtype=float)
    out = np.full_like(mu, np.nan, dtype=float)
    ok = np.isfinite(mu) & np.isfinite(parallax_arr) & (parallax_arr > 0)
    # v_t ≈ 4.74 * μ * d_pc = 4.74 * μ * 1000 / ϖ
    out[ok] = 4.74 * mu[ok] * (1000.0 / parallax_arr[ok])
    return pd.Series(out, index=pmra.index, name="v_tan_kms")


def build_local_wd_sequence() -> None:
    print("=== 08-01-local-wd-sequence ===", flush=True)
    paths = analysis_paths("08-01-local-wd-sequence", ensure_cache=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    vol = analysis_paths("03-volume-limited-cmd")
    sample = add_absolute_g_mag(load_sample(vol.sample_parquet_path))

    # Photometric WD box (Gaia-typical local locus); stated in Notes.
    wd_mask = (
        (sample["bp_rp"] > -0.5)
        & (sample["bp_rp"] < 1.0)
        & (sample["absolute_g_mag"] > 10.0)
        & (sample["absolute_g_mag"] < 15.0)
        & (sample["absolute_g_mag"] > 9.0 + 4.5 * sample["bp_rp"])  # below MS
    )
    wd = sample.loc[wd_mask].copy()
    field = sample.loc[~wd_mask].copy()

    wd.to_parquet(paths.sample_parquet_path, index=False)
    sample.to_parquet(paths.cache_dir / "volume_parent.parquet", index=False)
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.sample_parquet_path,
        frame=wd,
        queries=[{"source": "03-volume-limited-cmd", "n_parent": len(sample), "n_wd": len(wd)}],
        notes=(
            "WD photometric box on volume-limited sample (ϖ>10 mas): "
            "-0.5<bp_rp<1, 10<M_G<15, and M_G > 9+4.5*(bp_rp) (below MS)."
        ),
    )

    fig, ax = plot_cmd(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        gridsize=70,
        mincnt=2,
        xlim=(-0.6, 3.5),
        ylim=(-1, 16),
        title=rf"Local volume CMD with WD box ($N={len(sample):,}$)",
    )
    ax.scatter(wd["bp_rp"], wd["absolute_g_mag"], s=12, c="C1", alpha=0.7, label=f"WD box (N={len(wd):,})")
    ax.legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_local_wd_highlight.png", dpi=160)
    plt.close(fig)

    fig, ax = plot_cmd(
        wd["bp_rp"],
        wd["absolute_g_mag"],
        gridsize=40,
        mincnt=1,
        xlim=(-0.5, 1.2),
        ylim=(9.5, 15.5),
        title=rf"Local WD sequence zoom ($N={len(wd):,}$)",
    )
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_wd_zoom.png", dpi=160)
    plt.close(fig)

    write_notebook(
        paths.notebook_path,
        [
            md_cell(
                """# Local white-dwarf sequence

Remnants-edge sketch from the volume-limited sample ($\\varpi > 10\\,\\mathrm{mas}$). A photometric CMD box selects WD candidates below the main sequence — **not** a spectroscopic census.

| Symbol | Code name | Content |
| --- | --- | --- |
| $\\varpi$ | `parallax` | parallax (mas) |
| $BP-RP$ | `bp_rp` | colour |
| $M_G$ | `absolute_g_mag` | absolute G |
"""
            ),
            code_cell(
                """import json

import pandas as pd
from IPython.display import Markdown, display
from matplotlib import pyplot as plt

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths, cache_root
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

%matplotlib inline

paths = analysis_paths("08-01-local-wd-sequence", namespace=globals())
vol = analysis_paths("03-volume-limited-cmd")
configure_plots()

sample = add_absolute_g_mag(load_sample(vol.sample_parquet_path))
wd = add_absolute_g_mag(load_sample(paths.sample_parquet_path))
display(Markdown(
    f"Parent volume-limited **{len(sample):,}**; WD box **{len(wd):,}** "
    f"(`{cache_root()}/08-01-local-wd-sequence/`)."
))
"""
            ),
            md_cell(
                """# 1. WD box on the local CMD

Box: $-0.5 < BP-RP < 1$, $10 < M_G < 15$, and $M_G > 9 + 4.5(BP-RP)$ (below the MS).
"""
            ),
            code_cell(
                """fig, ax = plot_cmd(
    sample["bp_rp"], sample["absolute_g_mag"],
    gridsize=70, mincnt=2, xlim=(-0.6, 3.5), ylim=(-1, 16),
    title=rf"Local volume with WD box ($N={len(sample):,}$)",
)
ax.scatter(wd["bp_rp"], wd["absolute_g_mag"], s=12, c="C1", alpha=0.7, label=f"WD box (N={len(wd):,})")
ax.legend(loc="lower left", fontsize=8)
fig.tight_layout()
fig.savefig(paths.img_dir / "cmd_local_wd_highlight.png", dpi=160)
plt.show()

fig, ax = plot_cmd(
    wd["bp_rp"], wd["absolute_g_mag"],
    gridsize=40, mincnt=1, xlim=(-0.5, 1.2), ylim=(9.5, 15.5),
    title=rf"Local WD sequence zoom ($N={len(wd):,}$)",
)
fig.tight_layout()
fig.savefig(paths.img_dir / "cmd_wd_zoom.png", dpi=160)
plt.show()
display(Markdown(
    "**Notes**\\n\\n"
    "- Volume limit helps; magnitude-limited field CMDs bury the WD sequence.\\n"
    "- Photometric box mixes true WDs with contaminants (subdwarfs, bad parallaxes).\\n"
    "- Course vocabulary: Week 16 remnants — observational locus only."
))
"""
            ),
            md_cell("# Credits\n\nESA Gaia + DPAC."),
        ],
    )
    print(f"  parent={len(sample)} wd={len(wd)}", flush=True)


def build_moving_groups() -> None:
    print("=== 08-02-moving-groups-kinematics ===", flush=True)
    paths = analysis_paths("08-02-moving-groups-kinematics", ensure_cache=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    vol = analysis_paths("03-volume-limited-cmd")
    sample = add_absolute_g_mag(load_sample(vol.sample_parquet_path))
    sample = sample.dropna(subset=["pmra", "pmdec", "parallax"]).copy()
    sample["v_tan_kms"] = _tangential_speed_kms(sample["pmra"], sample["pmdec"], sample["parallax"])
    sample["pm_tot"] = np.hypot(sample["pmra"], sample["pmdec"])

    # Hyades-like local clump heuristic in PM space (nearby, coherent).
    # Literature-ish Hyades: pmra~100, pmdec~-30, parallax~21 — may be sparse in our strip sample.
    # Instead: find densest PM hex and take a window around a prominent local peak.
    # Concrete default: Coma Berenices / local stream-ish window OR Hyades window.
    # Use a Hyades window first; if too few, fall back to densest 2D PM bin center.
    hyades = sample.loc[
        (sample["parallax"] > 15)
        & (sample["parallax"] < 30)
        & (sample["pmra"] > 80)
        & (sample["pmra"] < 140)
        & (sample["pmdec"] > -60)
        & (sample["pmdec"] < 0)
    ].copy()
    clump_name = "Hyades-like window"
    clump = hyades
    if len(clump) < 30:
        # Fallback: densest PM cell among stars with ϖ>15 (nearest)
        near = sample.loc[sample["parallax"] > 15]
        H, xedges, yedges = np.histogram2d(
            near["pmra"], near["pmdec"], bins=40, range=[[-200, 200], [-200, 200]]
        )
        iy, ix = np.unravel_index(np.argmax(H), H.shape)
        pmra0 = 0.5 * (xedges[ix] + xedges[ix + 1])
        pmdec0 = 0.5 * (yedges[iy] + yedges[iy + 1])
        clump = near.loc[
            (near["pmra"] > pmra0 - 25)
            & (near["pmra"] < pmra0 + 25)
            & (near["pmdec"] > pmdec0 - 25)
            & (near["pmdec"] < pmdec0 + 25)
        ].copy()
        clump_name = f"densest-PM window near ({pmra0:.0f},{pmdec0:.0f})"

    sample.to_parquet(paths.cache_dir / "volume_parent.parquet", index=False)
    clump.to_parquet(paths.sample_parquet_path, index=False)
    meta = {
        "clump_name": clump_name,
        "n_parent": len(sample),
        "n_clump": len(clump),
        "pmra_median": float(clump["pmra"].median()) if len(clump) else None,
        "pmdec_median": float(clump["pmdec"].median()) if len(clump) else None,
        "parallax_median": float(clump["parallax"].median()) if len(clump) else None,
    }
    (paths.cache_dir / "clump_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.sample_parquet_path,
        frame=clump,
        queries=[{"source": "03-volume-limited-cmd", **meta}],
        notes=f"Kinematic clump heuristic on volume-limited sample: {clump_name}.",
    )

    fig, ax = plt.subplots(figsize=(7, 6))
    hb = ax.hexbin(sample["pmra"], sample["pmdec"], gridsize=80, cmap="viridis", mincnt=2, bins="log")
    fig.colorbar(hb, ax=ax, label=r"$\log_{10}\,N$")
    ax.scatter(clump["pmra"], clump["pmdec"], s=18, c="C1", alpha=0.8, label=f"clump (N={len(clump)})")
    ax.set_xlabel(r"$\mu_{\alpha*}$ (mas yr$^{-1}$)")
    ax.set_ylabel(r"$\mu_\delta$ (mas yr$^{-1}$)")
    ax.set_title("Local volume: proper-motion plane")
    ax.set_xlim(-200, 200)
    ax.set_ylim(-200, 200)
    ax.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "pm_plane.png", dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    axes[0].scatter(sample["ra"], sample["dec"], s=2, c="0.7", alpha=0.3, label="volume")
    axes[0].scatter(clump["ra"], clump["dec"], s=14, c="C1", alpha=0.8, label="clump")
    axes[0].set_xlabel("RA (deg)")
    axes[0].set_ylabel("Dec (deg)")
    axes[0].set_title("Sky")
    axes[0].legend(fontsize=8)
    plot_cmd(
        sample["bp_rp"],
        sample["absolute_g_mag"],
        ax=axes[1],
        gridsize=50,
        mincnt=2,
        title="CMD",
        xlim=(-0.5, 3.5),
        ylim=(-1, 16),
    )
    axes[1].scatter(clump["bp_rp"], clump["absolute_g_mag"], s=14, c="C1", alpha=0.85, label="clump")
    axes[1].legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "clump_sky_cmd.png", dpi=160)
    plt.close(fig)

    write_notebook(
        paths.notebook_path,
        [
            md_cell(
                """# Moving groups — kinematic clumps

Local-volume proper motions as a **common-origin proxy**. A heuristic $(\\mu_\\alpha*,\\mu_\\delta,\\varpi)$ window highlights one clump — not a dynamical membership catalogue.

| Symbol | Code name | Content |
| --- | --- | --- |
| $\\mu_{\\alpha*}$ | `pmra` | proper motion in RA |
| $\\mu_\\delta$ | `pmdec` | proper motion in Dec |
| $\\varpi$ | `parallax` | parallax (mas) |
| $v_t$ | `v_tan_kms` | tangential speed (km/s) |
"""
            ),
            code_cell(
                """import json

import numpy as np
import pandas as pd
from IPython.display import Markdown, display
from matplotlib import pyplot as plt

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots, plot_cmd
from gaia_common.sample import load_sample

%matplotlib inline

paths = analysis_paths("08-02-moving-groups-kinematics", namespace=globals())
configure_plots()
meta = json.loads((paths.cache_dir / "clump_meta.json").read_text())
sample = add_absolute_g_mag(pd.read_parquet(paths.cache_dir / "volume_parent.parquet"))
clump = add_absolute_g_mag(load_sample(paths.sample_parquet_path))
display(Markdown(
    f"Parent **{meta['n_parent']:,}**; clump **{meta['n_clump']:,}** — `{meta['clump_name']}`\\n\\n"
    f"Median $(\\mu_\\alpha*,\\mu_\\delta,\\varpi)$ ≈ "
    f"({meta['pmra_median']:.1f}, {meta['pmdec_median']:.1f}, {meta['parallax_median']:.1f})."
))
"""
            ),
            md_cell("# 1. Proper-motion plane and clump"),
            code_cell(
                """fig, ax = plt.subplots(figsize=(7, 6))
hb = ax.hexbin(sample["pmra"], sample["pmdec"], gridsize=80, cmap="viridis", mincnt=2, bins="log")
fig.colorbar(hb, ax=ax, label=r"$\\log_{10}\\,N$")
ax.scatter(clump["pmra"], clump["pmdec"], s=18, c="C1", alpha=0.8, label=f"clump (N={len(clump)})")
ax.set_xlabel(r"$\\mu_{\\alpha*}$ (mas yr$^{-1}$)")
ax.set_ylabel(r"$\\mu_\\delta$ (mas yr$^{-1}$)")
ax.set_xlim(-200, 200); ax.set_ylim(-200, 200)
ax.legend(loc="upper right", fontsize=8)
fig.tight_layout()
fig.savefig(paths.img_dir / "pm_plane.png", dpi=160)
plt.show()

fig, axes = plt.subplots(1, 2, figsize=(12, 5))
axes[0].scatter(sample["ra"], sample["dec"], s=2, c="0.7", alpha=0.3)
axes[0].scatter(clump["ra"], clump["dec"], s=14, c="C1", alpha=0.8)
axes[0].set_xlabel("RA (deg)"); axes[0].set_ylabel("Dec (deg)"); axes[0].set_title("Sky")
plot_cmd(sample["bp_rp"], sample["absolute_g_mag"], ax=axes[1], gridsize=50, mincnt=2,
         title="CMD", xlim=(-0.5, 3.5), ylim=(-1, 16))
axes[1].scatter(clump["bp_rp"], clump["absolute_g_mag"], s=14, c="C1", alpha=0.85)
fig.tight_layout()
fig.savefig(paths.img_dir / "clump_sky_cmd.png", dpi=160)
plt.show()
display(Markdown(
    "**Notes**\\n\\n"
    "- Coherent $(\\mu,\\varpi)$ clumps are an observational common-origin hint (Week 3 vocabulary).\\n"
    "- Window is heuristic — not a published moving-group membership list.\\n"
    "- No orbit integration in Phase 2."
))
"""
            ),
            md_cell("# Credits\n\nESA Gaia + DPAC."),
        ],
    )
    print(f"  clump={len(clump)} ({clump_name})", flush=True)


def build_young_association() -> None:
    print("=== 08-03-young-association-cmd ===", flush=True)
    paths = analysis_paths("08-03-young-association-cmd", ensure_cache=True)
    paths.img_dir.mkdir(parents=True, exist_ok=True)
    configure_plots()

    # Upper Scorpius: RA≈243°, Dec≈−23°, d≈145 pc, ϖ≈6.9 mas
    # Typical PM ~ (−10, −25) mas/yr (order of magnitude; window stated in Notes).
    ra0, dec0, radius_deg = 243.0, -23.0, 5.0
    fetched = fetch_selection(
        COLS,
        f"""
FROM gaiadr4.gaia_source
WHERE 1 = CONTAINS(
        POINT('ICRS', ra, dec),
        CIRCLE('ICRS', {ra0}, {dec0}, {radius_deg})
      )
  AND parallax BETWEEN 5 AND 10
  AND parallax_over_error >= 5
  AND phot_g_mean_mag IS NOT NULL
  AND bp_rp IS NOT NULL
""".strip(),
        name="upper_sco_cone",
        cache_dir=paths.cache_dir,
        target_n=50_000,
        source_id_column="source_id",
    )
    if fetched.sampling_mode != "complete":
        raise RuntimeError("Upper Sco cone should be fetched complete")
    cone = add_absolute_g_mag(fetched.frame)

    members = cone.loc[
        (cone["parallax"] > 5.5)
        & (cone["parallax"] < 9.0)
        & (cone["pmra"] > -30)
        & (cone["pmra"] < 5)
        & (cone["pmdec"] > -40)
        & (cone["pmdec"] < -10)
    ].copy()

    # PMS sketch: ≥1 mag brighter than volume-limited field MS median at same
    # colour. Truncate the empirical ridge at the local turnoff (BpRp>=0.65):
    # blueward the d<100 pc sample lacks upper-MS stars and the bin median
    # falls onto the WD sequence, falsely flagging hot members as "above MS".
    vol = add_absolute_g_mag(load_sample(analysis_paths("03-volume-limited-cmd").sample_parquet_path))
    ridge_lo = 0.65
    field = vol.loc[
        (vol["absolute_g_mag"] > 2) & (vol["bp_rp"] >= ridge_lo) & (vol["bp_rp"] < 3.5)
    ].copy()
    bins = np.arange(ridge_lo, 3.51, 0.15)
    field = field.assign(cbin=pd.cut(field["bp_rp"], bins))
    ridge = field.groupby("cbin", observed=True)["absolute_g_mag"].median()
    centers = np.array([(iv.left + iv.right) / 2 for iv in ridge.index])
    ridge_mg = ridge.to_numpy()
    ridge_at = np.interp(members["bp_rp"].to_numpy(), centers, ridge_mg, left=np.nan, right=np.nan)
    delta = ridge_at - members["absolute_g_mag"].to_numpy()
    above_ms = members.loc[np.isfinite(delta) & (delta >= 1.0)].copy()

    cone.to_parquet(paths.cache_dir / "upper_sco_cone.parquet", index=False)
    members.to_parquet(paths.sample_parquet_path, index=False)
    above_ms.to_parquet(paths.cache_dir / "pms_candidates.parquet", index=False)
    pd.DataFrame({"bp_rp": centers, "field_ms_mg": ridge_mg}).to_csv(
        paths.cache_dir / "field_ms_ridge.csv", index=False
    )
    write_simple_manifest(
        manifest_path=paths.manifest_path,
        output_parquet=paths.sample_parquet_path,
        frame=members,
        queries=[
            fetched.meta("upper_sco_cone")
            | {
                "sampling_mode": "cone_complete",
                "n_cone": len(cone),
                "n_members": len(members),
                "n_above_ms": len(above_ms),
            }
        ],
        notes=(
            "Upper Sco cone 5° around (243, -23), TAP parallax 5–10 mas. "
            "Membership: 5.5<parallax<9, -30<pmra<5, -40<pmdec<-10. "
            "PMS sketch: ≥1 mag brighter than volume-limited field MS median vs colour. Heuristic only."
        ),
    )

    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    ax.scatter(cone["bp_rp"], cone["absolute_g_mag"], s=3, c="0.75", alpha=0.25, label=f"cone (N={len(cone):,})")
    ax.scatter(members["bp_rp"], members["absolute_g_mag"], s=10, c="C0", alpha=0.55, label=f"members (N={len(members):,})")
    ax.scatter(
        above_ms["bp_rp"],
        above_ms["absolute_g_mag"],
        s=18,
        c="C3",
        alpha=0.85,
        label=f"≥1 mag above field MS (N={len(above_ms):,})",
    )
    ax.plot(centers, ridge_mg, "k--", lw=1.4, label="field MS median (volume-limited)")
    ax.set_xlabel(r"$BP-RP$ (mag)")
    ax.set_ylabel(r"$M_G$ (mag)")
    ax.set_xlim(-0.3, 3.5)
    ax.set_ylim(-2, 12)
    ax.invert_yaxis()
    ax.set_title("Upper Scorpius: members vs field MS")
    ax.legend(loc="lower left", fontsize=8)
    fig.tight_layout()
    fig.savefig(paths.img_dir / "cmd_upper_sco.png", dpi=160)
    plt.close(fig)

    write_notebook(
        paths.notebook_path,
        [
            md_cell(
                """# Young association CMD — Upper Scorpius

Cone around Upper Scorpius with a parallax + proper-motion membership window. Members ≥1 mag brighter than the local field MS median (same colour) sketch a **PMS locus** — Hayashi / Henyey vocabulary without isochrone fits.

| Symbol | Code name | Content |
| --- | --- | --- |
| $\\varpi$ | `parallax` | parallax (mas) |
| $\\mu_{\\alpha*}$ | `pmra` | proper motion in RA |
| $\\mu_\\delta$ | `pmdec` | proper motion in Dec |
| $M_G$ | `absolute_g_mag` | absolute G |

**Notes**

- Membership is heuristic (literature-scale $\\varpi \\sim 7\\,\\mathrm{mas}$).
- Field MS ridge from the volume-limited sample; above-MS is empirical.
"""
            ),
            code_cell(
                """import json

import numpy as np
import pandas as pd
from IPython.display import Markdown, display
from matplotlib import pyplot as plt

from gaia_common.cmd import add_absolute_g_mag
from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.sample import load_sample

%matplotlib inline

paths = analysis_paths("08-03-young-association-cmd", namespace=globals())
configure_plots()
cone = add_absolute_g_mag(pd.read_parquet(paths.cache_dir / "upper_sco_cone.parquet"))
members = add_absolute_g_mag(load_sample(paths.sample_parquet_path))
above_ms = add_absolute_g_mag(pd.read_parquet(paths.cache_dir / "pms_candidates.parquet"))
ridge = pd.read_csv(paths.cache_dir / "field_ms_ridge.csv")
display(Markdown(
    f"Cone **{len(cone):,}**; membership window **{len(members):,}**; "
    f"≥1 mag above field MS **{len(above_ms):,}**."
))
"""
            ),
            md_cell("# 1. Association sequence"),
            code_cell(
                """fig, ax = plt.subplots(figsize=(7.5, 6.5))
ax.scatter(cone["bp_rp"], cone["absolute_g_mag"], s=3, c="0.75", alpha=0.25, label=f"cone (N={len(cone):,})")
ax.scatter(members["bp_rp"], members["absolute_g_mag"], s=10, c="C0", alpha=0.55, label=f"members (N={len(members):,})")
ax.scatter(above_ms["bp_rp"], above_ms["absolute_g_mag"], s=18, c="C3", alpha=0.85,
           label=f"≥1 mag above field MS (N={len(above_ms):,})")
ax.plot(ridge["bp_rp"], ridge["field_ms_mg"], "k--", lw=1.4, label="field MS median (volume-limited)")
ax.set_xlabel(r"$BP-RP$ (mag)"); ax.set_ylabel(r"$M_G$ (mag)")
ax.set_xlim(-0.3, 3.5); ax.set_ylim(-2, 12); ax.invert_yaxis()
ax.legend(loc="lower left", fontsize=8)
fig.tight_layout()
fig.savefig(paths.img_dir / "cmd_upper_sco.png", dpi=160)
plt.show()
display(Markdown(
    "**Notes**\\n\\n"
    "- Young associations show stars above the field ZAMS / MS — a PMS observational counterpart.\\n"
    "- No isochrone fit; no accretion or IR excess diagnostics in Phase 2.\\n"
    "- Contaminants remain; published membership lists would tighten this later."
))
"""
            ),
            md_cell(
                """# Credits

This work has made use of data from the European Space Agency (ESA) mission *Gaia*
([https://www.cosmos.esa.int/gaia](https://www.cosmos.esa.int/gaia)), processed by the *Gaia*
Data Processing and Analysis Consortium (DPAC,
[https://www.cosmos.esa.int/web/gaia/dpac/consortium](https://www.cosmos.esa.int/web/gaia/dpac/consortium)).
"""
            ),
        ],
    )
    print(f"  cone={len(cone)} members={len(members)} above_ms={len(above_ms)}", flush=True)


def main() -> None:
    print(f"cache_root={cache_root()}", flush=True)
    build_local_wd_sequence()
    build_moving_groups()
    build_young_association()
    print("DONE phase2", flush=True)


if __name__ == "__main__":
    main()
