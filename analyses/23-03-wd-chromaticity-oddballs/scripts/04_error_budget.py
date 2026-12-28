#!/usr/bin/env python3
"""Error budget and metal-line test for each star in the review queue.

Question: is the missing flux at the metal lines larger than noise, calibration choices and
the normal spread of ordinary white dwarfs?

1. **Calibration variants.** Every spectrum is rebuilt from its coefficients five ways with
   GaiaXPy: ``value`` (DPAC's value-added bases, recommended for work on the spectrum itself;
   used here as the reference), ``smooth`` (for faint featureless stars), ``basic`` (the
   default, which rings; used by ``01_features.py``), ``nocorr`` (basic without the DR4
   non-linearity correction) and ``trunc`` (relevant coefficients only). ``trunc`` is recorded
   but left out of the calibration spread: at S/N ~10 it keeps only a few coefficients.
2. **Noise.** Band fluxes and CIE XYZ are linear in the spectrum, so their covariance comes
   from the full sample covariance, multiplied by ``ERR_SCALE``^2. Montegriffo et al. (2026,
   arXiv:2612.03817, sect. 7.6) find residuals 1.133 times the formal errors for faint white
   dwarfs.
3. **Ordinary stars.** Spectroscopic DA, DB and DC stars (O'Brien+2024; Hollands+2026) give
   the expected band flux at the same red colour, and its star-to-star scatter. Metals block
   blue light, so the colour is measured redwards of the Na line (600-640 vs 780-900 nm).

Deficit = 1 - observed / expected, with both fluxes relative to 600-640 nm. ``z`` divides by
noise, calibration spread and star-to-star scatter added in quadrature.

**Rule** (chosen on labelled stars before any queue result was printed): *metal-like* needs
z >= 3 in both the violet and Ca I bands, and Ca I deeper than both C2 bands. Infrared-faint and
magnetic stars also lack blue light, but smoothly; they are reported as *broad blue deficit*.

**Sensitivity.** For each queue star, labelled stars (S/N >= 30) of similar colour get that star's
noise added and go through the same rule: ``p_ordinary`` is the fraction of ordinary stars that
pass, ``power`` the fraction recovered of DZs that pass before noise is added. ``p_as_extreme`` is the fraction of
ordinary stars at least as extreme in both bands (0 means fewer than 1 in ``n_sim``). Queue z values
are divided by the scatter these ordinary stars show (``infl_*``, at least 1); this was added after
the first queue run, where the z values of noisy stars were up to 3 times too large. Weakly polluted
stars look ordinary in XP at any S/N, so a non-detection never rules metals out.

Outputs: ``error_budget_all.parquet`` (cache; labelled stars and queue),
``data/error_budget.csv`` (queue) and ``img/error_sheet_*.png``. Run on the compute host:
``uv run --group xp python scripts/04_error_budget.py`` (``--labels`` stops after the check
on labelled stars and prints nothing about the queue).
"""

from __future__ import annotations

import importlib.util
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from gaia_common.paths import analysis_paths

ANALYSIS_ID = "23-03-wd-chromaticity-oddballs"
ERR_SCALE = 1.133
VARIANTS = {"value": {"basis_type": "value_added"}, "smooth": {"basis_type": "smooth"}, "basic": {},
            "nocorr": {"input_correction": False}, "trunc": {"truncation": True}}
SPREAD = ["value", "smooth", "basic", "nocorr"]
REF, RED = (600.0, 640.0), (780.0, 900.0)
BANDS = {"violet": (385.0, 440.0), "CaHK": (385.0, 402.0), "CaI": (415.0, 431.0), "C2_470": (458.0, 474.0),
         "Mg": (508.0, 526.0), "C2_560": (545.0, 564.0), "Na": (580.0, 598.0)}
N_NEAR = 40  # ordinary stars nearest in red colour
N_DRAW = 2000
Z_MIN = 3.0
SENS_COLOUR = 0.08  # half-width in red colour for the sensitivity test
SEED = 20261228

_spec = importlib.util.spec_from_file_location("features01", Path(__file__).with_name("01_features.py"))
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)
WAVE = F.WAVE


def functionals() -> np.ndarray:
    """Rows: REF, RED, each band (mean flux), then X, Y, Z."""
    rows = [((WAVE >= a) & (WAVE <= b)) / ((WAVE >= a) & (WAVE <= b)).sum() for a, b in [REF, RED, *BANDS.values()]]
    return np.vstack([np.array(rows, float), F.cmf(WAVE) * F.STEP])


def labelled(cache: Path) -> pd.DataFrame:
    """Spectroscopic types for DR4 sources: O'Brien+2024 by position (2016), then Hollands+2026."""
    path = cache / "obrien24_tablea1.parquet"
    if not path.is_file():
        from astroquery.vizier import Vizier

        tab = Vizier(vizier_server="vizier.cfa.harvard.edu", columns=["**"], row_limit=-1,
                     timeout=80).get_catalogs("J/MNRAS/527/8687/tablea1")[0].to_pandas()
        tab.to_parquet(path, index=False)
    ob = pd.read_parquet(path)
    import astropy.units as u
    from astropy.coordinates import SkyCoord

    vol = pd.read_parquet(cache / "volume.parquet",
                          columns=["source_id", "ra", "dec", "pmra", "pmdec", "ref_epoch", "absolute_g_mag", "xp_cut"])
    vol = vol[vol["xp_cut"]].drop_duplicates("source_id").reset_index(drop=True)
    dt = 2016.0 - vol["ref_epoch"]
    dec = vol["dec"] + vol["pmdec"].fillna(0) * dt / 3.6e6
    ra = vol["ra"] + vol["pmra"].fillna(0) * dt / 3.6e6 / np.cos(np.radians(vol["dec"]))
    i, sep, _ = SkyCoord(ob["RA_ICRS"].to_numpy() * u.deg, ob["DE_ICRS"].to_numpy() * u.deg).match_to_catalog_sky(
        SkyCoord(ra.to_numpy() * u.deg, dec.to_numpy() * u.deg))
    # GMAG in this table is the absolute magnitude.
    ok = (sep.arcsec < 1.0) & (np.abs(vol["absolute_g_mag"].to_numpy()[i] - ob["GMAG"].to_numpy()) < 0.3)
    a = pd.DataFrame({"source_id": vol["source_id"].to_numpy()[i[ok]], "sptype": ob["SpType"].to_numpy()[ok].astype(str),
                      "label_from": "OBrien24"})
    refs = pd.read_parquet(cache / "refs_matched.parquet")
    refs = refs[refs["source_id"].notna()]
    b = pd.DataFrame({"source_id": refs["source_id"].astype("int64"), "sptype": refs["sptype"].astype(str), "label_from": "Hollands26"})
    lab = pd.concat([a, b]).drop_duplicates("source_id").reset_index(drop=True)
    s = lab["sptype"].str.replace(r"[^A-Zep:+].*$", "", regex=True).str.strip()
    lab["label"] = np.select(
        [s.str.contains("Z"), s.str.contains("Q"), s.isin(["DA", "DB", "DC", "DAB", "DBA"])], ["metal", "carbon", "ordinary"], "other")
    return lab


def measure_all(xp: pd.DataFrame, workers: int = 6):
    """``measure`` over chunks of stars in separate processes, back in input order."""
    parts = [xp.iloc[lo : lo + 100] for lo in range(0, len(xp), 100)]
    with ProcessPoolExecutor(workers) as pool:
        done = list(pool.map(measure, parts))
    val = {k: np.vstack([d[1][k] for d in done]) for k in done[0][1]}
    return pd.concat([d[0] for d in done], ignore_index=True), val, np.concatenate([d[2] for d in done])


def measure(xp: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, np.ndarray], np.ndarray]:
    """Linear functionals of every spectrum in every variant; covariance for the ``value`` bases."""
    from gaiaxpy import calibrate

    xp = xp.reset_index(drop=True).copy()
    for col in xp.columns:
        if col.endswith(("_coefficients", "_coefficient_errors", "_coefficient_correlations")):
            xp[col] = xp[col].apply(lambda v: np.asarray(v, dtype=float))
    lin, out, flux = functionals(), {}, {}
    cov = np.full((len(xp), len(lin), len(lin)), np.nan)
    low = np.tril_indices(len(WAVE), -1)
    for name, kw in VARIANTS.items():
        for lo in range(0, len(xp), 200):
            spec, _ = calibrate(xp.iloc[lo : lo + 200].copy(), sampling=WAVE, save_file=False, disable_info=True,
                                with_correlation=name == "value", **kw)
            spec = spec.set_index("source_id").loc[xp["source_id"].iloc[lo : lo + 200]]
            flux.setdefault(name, []).append(np.vstack(spec["flux"]))
            if name == "value":
                flux.setdefault("err", []).append(np.vstack(spec["flux_error"]))
                for k, (e, r) in enumerate(zip(spec["flux_error"], spec["correlation"])):
                    c = np.zeros((len(WAVE), len(WAVE)))
                    c[low] = r
                    c = (c + c.T + np.eye(len(WAVE))) * np.outer(e, e)
                    cov[lo + k] = lin @ c @ lin.T * ERR_SCALE**2
    flux = {k: np.vstack(v) for k, v in flux.items()}
    out = {k: flux[k] @ lin.T for k in VARIANTS}
    return xp[["source_id"]], {**out, **{f"flux_{k}": v for k, v in flux.items()}}, cov


def expected(colour: np.ndarray, ref_colour: np.ndarray, ref_ratio: np.ndarray, own: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Median and robust scatter of ordinary stars' band ratios, nearest in colour (never itself).

    A local straight-line fit in colour removes the trend across the ``N_NEAR`` stars.
    """
    mu, sd, slope = (np.full((len(colour), ref_ratio.shape[1]), np.nan) for _ in range(3))
    for i, c in enumerate(colour):
        d = np.abs(ref_colour - c)
        d[own[i]] = np.inf
        near = np.argsort(d)[:N_NEAR]
        x = ref_colour[near] - c
        for b in range(ref_ratio.shape[1]):
            y = ref_ratio[near, b]
            good = np.isfinite(y)
            for _ in range(3):
                p = np.polyfit(x[good], y[good], 1)
                r = y - np.polyval(p, x)
                s = 1.4826 * np.median(np.abs(r[good] - np.median(r[good])))
                good = np.abs(r) < 4 * max(s, 1e-6)
            mu[i, b], sd[i, b] = np.polyval(p, np.clip(0, x.min(), x.max())), s
            slope[i, b] = p[0]
    return mu, sd, slope


def budget(ids: pd.DataFrame, val: dict, cov: np.ndarray, ordinary: np.ndarray, in_queue: np.ndarray) -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    nb = len(BANDS)
    ratio = {k: val[k][:, 2 : 2 + nb] / val[k][:, [0]] for k in VARIANTS}
    colour = {k: np.log10(val[k][:, 0] / val[k][:, 1]) for k in VARIANTS}
    df = ids.copy()
    df["red_colour"] = colour["value"]
    where = np.flatnonzero(ordinary)
    own = [np.flatnonzero(where == i) for i in range(len(df))]
    deficit = {}
    for k in VARIANTS:  # each variant is compared with ordinary stars built the same way
        mu, sd, sl = expected(colour[k], colour[k][ordinary], ratio[k][ordinary], own)
        deficit[k] = 1 - ratio[k] / mu
        if k == "value":
            mu0, sd0, sl0 = mu, sd / mu, sl
    lo, hi = colour["value"][ordinary].min(), colour["value"][ordinary].max()
    df["colour_in_range"] = (colour["value"] >= lo) & (colour["value"] <= hi)
    noise, duv_sd, cct_sd = np.full((len(df), nb), np.nan), np.full(len(df), np.nan), np.full(len(df), np.nan)
    duv = {}
    for k in VARIANTS:
        xyz = val[k][:, 2 + nb :]
        s = xyz.sum(1)
        _, duv[k], _ = F.cct_duv(xyz[:, 0] / s, xyz[:, 1] / s)
    for i in range(len(df)):
        w, v = np.linalg.eigh(cov[i])
        d = val["value"][i] + rng.standard_normal((N_DRAW, len(w))) @ (v * np.sqrt(np.clip(w, 0, None))).T
        # Colour noise moves the expected ratio, so it is propagated through the local slope.
        dc = np.log10(np.clip(d[:, 0], 1e-30, None) / np.clip(d[:, 1], 1e-30, None)) - colour["value"][i]
        frac = 1 - d[:, 2 : 2 + nb] / d[:, [0]] / np.clip(mu0[i] + sl0[i] * dc[:, None], 0.05, None)
        lo_, hi_ = np.percentile(frac, [16, 84], axis=0)
        noise[i] = (hi_ - lo_) / 2
        if in_queue[i]:
            xyz = d[:, 2 + nb :]
            t = xyz.sum(1)
            c, u, _ = F.cct_duv(xyz[:, 0] / t, xyz[:, 1] / t)
            duv_sd[i], cct_sd[i] = np.nanstd(u), np.nanstd(c)
    stack = np.stack([deficit[k] for k in SPREAD])
    spread = (stack.max(0) - stack.min(0)) / 2
    for j, b in enumerate(BANDS):
        df[f"def_{b}"] = deficit["value"][:, j]
        df[f"noise_{b}"], df[f"cal_{b}"], df[f"star_{b}"] = noise[:, j], spread[:, j], sd0[:, j]
        df[f"z_{b}"] = df[f"def_{b}"] / np.sqrt(noise[:, j] ** 2 + spread[:, j] ** 2 + sd0[:, j] ** 2)
    df["duv"], df["duv_noise"], df["cct_noise"] = duv["value"], duv_sd, cct_sd
    u = np.stack([duv[k] for k in SPREAD])
    df["duv_cal"] = (u.max(0) - u.min(0)) / 2
    return df


def classify(z: pd.DataFrame) -> np.ndarray:
    blue = (z["z_violet"] >= Z_MIN) & (z["z_CaI"] >= Z_MIN)
    c2 = z[["z_C2_470", "z_C2_560"]].max(axis=1)
    return np.select([blue & (z["z_CaI"] > c2), blue, (c2 >= Z_MIN)], ["metal-like", "broad blue deficit", "C2-region deficit"], "none")


def sensitivity(df: pd.DataFrame, val: dict, cov: np.ndarray, ordinary: np.ndarray) -> pd.DataFrame:
    """Give labelled stars each queue star's noise and re-apply the rule."""
    rng = np.random.default_rng(SEED + 1)
    nb = len(BANDS)
    v = val["value"][:, : 2 + nb]
    colour = np.log10(v[:, 0] / v[:, 1])
    grid = np.linspace(colour[ordinary].min(), colour[ordinary].max(), 80)
    ratio = v[:, 2:] / v[:, [0]]
    mu, sd, _ = expected(grid, colour[ordinary], ratio[ordinary], [np.array([], int)] * len(grid))
    good = (df["snr"] >= 30).to_numpy() & ~df["in_queue"].to_numpy()
    is_metal = good & df["label"].eq("metal").to_numpy() & (df["test"] == "metal-like").to_numpy()
    rows = []
    for i in np.flatnonzero(df["in_queue"]):
        c = cov[i][: 2 + nb, : 2 + nb] / v[i, 0] ** 2
        w, q = np.linalg.eigh(c)
        root = q * np.sqrt(np.clip(w, 0, None))
        cal = df.loc[df.index[i], [f"cal_{b}" for b in BANDS]].to_numpy(float)
        noise = df.loc[df.index[i], [f"noise_{b}" for b in BANDS]].to_numpy(float)
        near = np.abs(colour - np.clip(colour[i], grid[0], grid[-1])) < SENS_COLOUR
        row = {"source_id": df["source_id"].iloc[i]}
        infl = 1.0
        for name, pool in (("p_ordinary", good & ordinary & near), ("power", is_metal & near)):
            j = np.flatnonzero(pool)
            row[f"n_{name}"] = len(j)
            if len(j) < 3:
                continue
            j = np.repeat(j, max(1, 600 // len(j)))
            d = v[j] / v[j, [0]][:, None] + rng.standard_normal((len(j), len(w))) @ root.T
            col = np.log10(np.clip(d[:, 0], 1e-3, None) / np.clip(d[:, 1], 1e-3, None))
            m = np.column_stack([np.interp(col, grid, mu[:, b]) for b in range(nb)])
            t = np.column_stack([np.interp(col, grid, (sd / mu)[:, b]) for b in range(nb)])
            z = pd.DataFrame((1 - d[:, 2:] / d[:, [0]] / m) / np.sqrt(noise**2 + cal**2 + t**2), columns=[f"z_{b}" for b in BANDS])
            if name == "p_ordinary":
                infl = np.maximum(1.0, 1.4826 * (z - z.median()).abs().median())
                row |= {f"infl_{b}": float(infl[f"z_{b}"]) for b in BANDS}
                seen = df.loc[df.index[i], z.columns].astype(float) / infl
                z = z / infl
                row["p_as_extreme"] = float(((z["z_violet"] >= seen["z_violet"]) & (z["z_CaI"] >= seen["z_CaI"])).mean())
                row["n_sim"] = len(z)
            else:
                z = z / infl
            row[name] = float((classify(z) == "metal-like").mean())
        rows.append(row)
    return pd.DataFrame(rows)


def xp_summary(ids: list[int], cache: Path) -> pd.DataFrame:
    """Transit and contamination counts from ``gaiadr4.xp_summary``; refetched when ids are missing."""
    path = cache / "review_xp_summary.parquet"
    if path.is_file():
        old = pd.read_parquet(path)
        if set(ids) <= set(old["source_id"]):
            return old
    from gaia_common.tap import run_adql

    new = run_adql(f"SELECT * FROM gaiadr4.xp_summary WHERE source_id IN ({','.join(map(str, ids))})")
    new.to_parquet(path, index=False)
    return new


def write_queue(df, queue, val, src, ordinary, paths, cache) -> None:
    q = queue[["snr_tier", "review_order", "source_id", "vincent24", "garciazamora23", "obrien24", "ref_sptype"]].merge(
        df.drop(columns=["snr_tier", "sptype", "label", "label_from", "in_queue", "hygiene_pass"]), on="source_id", how="left")
    try:
        info = xp_summary(queue["source_id"].tolist(), cache)
        q = q.merge(info[["source_id", "bp_n_transits", "bp_n_contaminated_transits", "bp_n_blended_transits",
                          "bp_n_relevant_bases", "rp_n_relevant_bases"]], on="source_id", how="left")
    except Exception as exc:  # noqa: BLE001 - reported, columns left empty
        print("xp_summary not fetched:", str(exc)[:120])
        q["bp_n_transits"] = q["bp_n_contaminated_transits"] = q["bp_n_blended_transits"] = np.nan
    terms = q[["noise_CaI", "cal_CaI", "star_CaI"]].to_numpy()
    q["largest_error"] = np.array(["photon noise", "calibration choice", "star-to-star"])[terms.argmax(1)]
    test = q["test"].copy()
    test[(test == "none") & ~(q["power"] >= 0.5)] = "too noisy to tell"
    test[(test == "none")] = "no strong metal deficit"
    test[~q["colour_in_range"].astype(bool)] = "no comparison stars"
    q["test"] = test
    first = ["snr_tier", "review_order", "source_id", "test", "z_violet", "z_CaI", "p_as_extreme", "power", "largest_error"]
    q = q[first + [c for c in q.columns if c not in first]]
    q.round(4).to_csv(paths.data_dir / "error_budget.csv", index=False)
    print(q["test"].value_counts().to_dict(), q["largest_error"].value_counts().to_dict())
    draw(q, val, src, ordinary, paths)


def draw(q, val, src, ordinary, paths) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from gaia_common.plotting import configure_plots

    configure_plots()
    blue, orange, ink, muted = "#2a78d6", "#eb6834", "#0b0b0b", "#898781"
    lin = functionals()
    f, e = val["flux_value"], val["flux_err"]
    ref = f @ lin[0]
    colour = np.log10(ref / (f @ lin[1]))
    row = {int(s): i for i, s in enumerate(src["source_id"])}
    where = np.flatnonzero(ordinary)
    for stale in paths.img_dir.glob("error_sheet_*.png"):
        stale.unlink()
    for tier, rows in q.groupby("snr_tier"):
        for page, lo in enumerate(range(0, len(rows), 12), 1):
            fig, axes = plt.subplots(4, 3, figsize=(20, 17), facecolor="white")
            fig.subplots_adjust(hspace=0.45, wspace=0.12, left=0.03, right=0.99, top=0.9, bottom=0.04)
            for ax in axes.flat[len(rows.iloc[lo : lo + 12]) :]:
                ax.axis("off")
            for ax, r in zip(axes.flat, rows.iloc[lo : lo + 12].itertuples()):
                i = row[r.source_id]
                near = where[np.argsort(np.abs(colour[where] - colour[i]))[:N_NEAR]]
                p16, p50, p84 = np.percentile(f[near] / ref[near][:, None], [16, 50, 84], axis=0)
                y, s = f[i] / ref[i], e[i] / ref[i] * ERR_SCALE
                for b in ("CaI", "Na"):
                    ax.axvspan(*BANDS[b], color=orange, alpha=0.15, lw=0)
                ax.axvspan(*BANDS["CaHK"], color=orange, alpha=0.15, lw=0)
                ax.fill_between(WAVE, p16, p84, color=muted, alpha=0.35, lw=0)
                ax.plot(WAVE, p50, color=muted, lw=1.4, ls="--", label="ordinary white dwarfs of this red colour (16-84%)")
                ax.fill_between(WAVE, y - s, y + s, color=blue, alpha=0.22, lw=0)
                ax.plot(WAVE, y, color=blue, lw=1.7, label="this star, value-added bases (1.13 sigma band)")
                ax.plot(WAVE, val["flux_smooth"][i] / (val["flux_smooth"][i] @ lin[0]), color=ink, lw=1, label="this star, smooth bases")
                m = (WAVE > 400) & (WAVE < 950)
                ax.set(xlim=(370, 950), ylim=(min(-0.1, np.percentile(y[m], 1) - 0.1), max(np.percentile(y[m], 99), p50[m].max()) * 1.2))
                ax.tick_params(labelsize=8)
                types = "  ".join(f"{k}: {v}" for k, v in (("spec", r.obrien24 or r.ref_sptype), ("V24", r.vincent24), ("GZ23", r.garciazamora23)) if v)
                power = "n/a" if np.isnan(r.power) else f"{r.power:.0%}"
                ax.set_title(f"{r.snr_tier}{r.review_order}. Gaia DR4 {r.source_id}   S/N {r.snr:.0f}   {types or 'no published type'}\n"
                             f"{r.test.upper()}   violet {r.z_violet:+.1f}σ   Ca I {r.z_CaI:+.1f}σ   Na {r.z_Na:+.1f}σ\n"
                             f"power {power}   main error: {r.largest_error}   Duv {r.duv:+.3f} ± {np.hypot(r.duv_noise, r.duv_cal):.3f}",
                             fontsize=9, loc="left", color=ink)
            h, lab = axes.flat[0].get_legend_handles_labels()
            fig.legend(h, lab, loc="upper center", bbox_to_anchor=(0.5, 0.962), ncol=3, fontsize=10, frameon=False)
            fig.suptitle(f"Tier {tier}: flux relative to 600–640 nm against wavelength (nm). Shaded columns: Ca H&K, Ca I, Na D", fontsize=13, y=0.985)
            fig.savefig(paths.img_dir / f"error_sheet_{tier}_{page:02d}.png", dpi=75)
            plt.close(fig)


def main() -> None:
    warnings.filterwarnings("ignore")
    paths = analysis_paths(ANALYSIS_ID)
    cache = paths.cache_dir
    queue = pd.read_csv(paths.data_dir / "review_queue.csv", keep_default_na=False)
    feat = pd.read_parquet(cache / "features.parquet", columns=["source_id", "snr", "snr_tier", "phot_g_mean_mag", "bp_rp", "hygiene_pass"])
    lab = labelled(cache).merge(feat, on="source_id")
    lab = lab[lab["hygiene_pass"] & (lab["snr"] >= 10)]
    ids = pd.Index(lab["source_id"]).union(queue["source_id"])
    xp = pd.read_parquet(cache / "xp_coefficients.parquet", filters=[("source_id", "in", ids.tolist())]).drop_duplicates("source_id")
    src, val, cov = measure_all(xp)
    src = src.merge(lab[["source_id", "sptype", "label", "label_from"]], on="source_id", how="left").merge(feat, on="source_id", how="left")
    src["in_queue"] = src["source_id"].isin(queue["source_id"])
    ordinary = (src["label"].eq("ordinary") & ~src["in_queue"]).to_numpy()
    df = budget(src, val, cov, ordinary, src["in_queue"].to_numpy())
    df["test"] = classify(df)
    df = df.merge(sensitivity(df, val, cov, ordinary), on="source_id", how="left")
    # Queue stars: divide z by the scatter ordinary stars show with this star's noise (never below 1).
    for b in BANDS:
        df[f"z_{b}"] = df[f"z_{b}"] / df[f"infl_{b}"].fillna(1.0)
    df.loc[df["in_queue"], "test"] = classify(df)[df["in_queue"]]
    df.to_parquet(cache / "error_budget_all.parquet", index=False)
    np.savez_compressed(cache / "error_budget_spectra.npz", source_id=src["source_id"], wave=WAVE,
                        **{k: v for k, v in val.items() if k.startswith("flux_")})
    known = df[df["label"].notna() & ~df["in_queue"]]
    print(known["label"].value_counts().to_dict())
    print(pd.crosstab(known["label"], known["test"]).to_string())
    o = known[known["label"] == "ordinary"]
    for name, g in (("S/N 10-20", o[o["snr"] < 20]), ("S/N 20-50", o[o["snr"].between(20, 50)]), ("S/N > 50", o[o["snr"] > 50])):
        print(name, len(g), "robust sd of z:", {b: round(float(1.4826 * (g[f"z_{b}"] - g[f"z_{b}"].median()).abs().median()), 2) for b in BANDS})
    if "--labels" in sys.argv:
        return
    write_queue(df, queue, val, src, ordinary, paths, cache)


if __name__ == "__main__":
    main()
