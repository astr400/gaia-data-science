#!/usr/bin/env python3
"""XP features for the 23-03 white-dwarf volume: chromaticity, blackbody residual, anomaly.

Reads ``volume.parquet``, ``refs_matched.parquet`` and ``xp_coefficients.parquet``
(``00_fetch_wd100.py``). Converts coefficients to sampled, flux-calibrated spectra with
GaiaXPy (``uv sync --group xp``; 336-1020 nm, 2 nm steps), then for every spectrum:

1. **Chromaticity.** CIE 1931 2-degree XYZ from the spectrum (colour-matching functions:
   Wyman, Sloan & Shirley 2013, multi-lobe fit, 380-780 nm), then CIE 1960 (u, v), the
   correlated colour temperature (nearest point on the Krystek 1985 Planckian locus,
   1000-15000 K) and ``duv``, the signed distance from the locus (positive = above, i.e.
   towards green; negative = towards pink/purple).
2. **Blackbody residual.** A scaled blackbody fitted over 400-950 nm with weights from the
   XP flux errors plus a 2% flux floor (``SYS_FLOOR``; stated, not tuned, so smooth model
   mismatch does not become infinite chi-square). Records chi2_nu, the integrated
   fractional deficit, and the strongest dip. A dip is a run where the smoothed fractional
   residual is below ``-DIP_MIN``: a fixed depth, not a multiple of the noise, so brighter
   stars do not get wider dips by construction. Among dips detected at ``DIP_SIG`` sigma,
   the one with the largest equivalent width (``deficit_score``, nm) is kept, with its
   maximum depth, effective width (equivalent width / depth), centroid and line tag.
   Detection still depends on S/N; the width definition does not.
3. **Coefficient-space anomaly.** BP+RP coefficients, normalised to unit length, projected
   on a PCA fitted to hygiene-passing volume stars; reconstruction error is the score. An
   isolation forest on the PCA scores is a cross-check (skipped if scikit-learn is absent).

Each signal is also expressed as a percentile among hygiene-passing volume stars of similar
CCT in the same S/N tier (``pct_*``); ``anomaly_max`` is their maximum. Tiers: ``A``
S/N >= 10 (the ranked list), ``B`` 5-10 (listed separately), ``C`` < 5 (not ranked). The
PCA is fitted on tier A. The S/N limits were chosen after the first run, in which the
top 50 had a median S/N of 0.7; they are not a pre-registered cut. Hygiene is reported as flags, never
applied as a cut here. Not computed here: the "no brighter neighbour within 3 arcsec" test
(needs a TAP query; belongs to ``03_review_queue.py``).

Assumption to verify: ``rp/bp_relative_shrinking`` is flagged when *low* (below the
population 1st percentile), taking heavy shrinking as the bad direction. Check against the
DR4 documentation before relying on it.

Outputs, in the analysis cache: ``features.parquet``, ``xp_sampled.npz``,
``features_summary.json``. Run on the compute host:
``uv run --group xp python scripts/01_features.py`` (``--selftest`` runs the numerical
checks only and needs no data).
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from gaia_common.paths import analysis_paths

ANALYSIS_ID = "23-03-wd-chromaticity-oddballs"

WAVE = np.arange(336.0, 1021.0, 2.0)  # nm
STEP = 2.0
FIT_BAND = (400.0, 950.0)
SYS_FLOOR = 0.02
DIP_MIN = 0.05  # fractional depth that bounds a dip
DIP_SIG = 5.0  # detection significance of the equivalent width
SMOOTH_NM = 6.0  # Gaussian sigma, about the XP line-spread function
OVERSAMPLE = 3.0  # ~276 samples in the fit band from ~90 coefficients: errors are correlated
MIN_RUN_NM = 20.0
C2 = 1.438777e7  # hc/k in nm K

LOCUS_T = np.arange(1000.0, 15000.0 + 1, 5.0)
BB_T = np.logspace(np.log10(2500.0), np.log10(40000.0), 160)
CCT_EDGES = [0, 4000, 5000, 6000, 7500, 10000, 15000, np.inf]

# (label, centre nm). Tags are the nearest label to the centroid, not identifications.
# Dips wider than BALMER_MAX_NM never get a Balmer label: two C2 Swan bands blended by XP
# have a centroid near 500 nm and would otherwise be called H-beta.
BALMER_MAX_NM = 40.0
LINE_TAGS = [
    ("CaHK", 395.0), ("CaI", 423.0), ("Hgamma", 434.0), ("C2_470", 473.0), ("Hbeta", 486.0),
    ("C2/Mg_517", 517.0), ("C2_563", 563.0), ("NaD", 589.0), ("Halpha", 656.0),
]

# Hygiene (plan.md "Hygiene cuts"), flags only.
MIN_MEAS = 15
RUWE_MAX = 1.4
IPD_MAX = 2
SNR_TIERS = {"A": (10.0, np.inf), "B": (5.0, 10.0)}  # below 5 (or no S/N): tier C, unranked


# --- colour science -----------------------------------------------------------------------


def _g(w, mu, s1, s2):
    s = np.where(w < mu, s1, s2)
    return np.exp(-0.5 * ((w - mu) / s) ** 2)


def cmf(w: np.ndarray) -> np.ndarray:
    """CIE 1931 2-degree xbar, ybar, zbar (Wyman, Sloan & Shirley 2013), zero outside 380-780."""
    x = 1.056 * _g(w, 599.8, 37.9, 31.0) + 0.362 * _g(w, 442.0, 16.0, 26.7) - 0.065 * _g(w, 501.1, 20.4, 26.2)
    y = 0.821 * _g(w, 568.8, 46.9, 40.5) + 0.286 * _g(w, 530.9, 16.3, 31.1)
    z = 1.217 * _g(w, 437.0, 11.8, 36.0) + 0.681 * _g(w, 459.0, 26.0, 13.8)
    out = np.vstack([x, y, z])
    out[:, (w < 380.0) | (w > 780.0)] = 0.0
    return out


def planck(w: np.ndarray, temp: np.ndarray) -> np.ndarray:
    """Planck F_lambda shape (unnormalised), rows = temperatures, columns = wavelengths (nm)."""
    t = np.atleast_1d(temp)[:, None]
    with np.errstate(over="ignore"):
        return w[None, :] ** -5 / np.expm1(C2 / (w[None, :] * t))


def xy_from_flux(flux: np.ndarray, wave: np.ndarray = WAVE) -> tuple[np.ndarray, np.ndarray]:
    xyz = np.nan_to_num(flux, nan=0.0) @ cmf(wave).T * STEP
    tot = xyz.sum(axis=1)
    ok = tot > 0
    x = np.where(ok, xyz[:, 0] / np.where(ok, tot, 1), np.nan)
    y = np.where(ok, xyz[:, 1] / np.where(ok, tot, 1), np.nan)
    return x, y


def uv1960(x, y):
    d = -2.0 * x + 12.0 * y + 3.0
    return 4.0 * x / d, 6.0 * y / d


def _krystek(temp: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    t = temp
    u = (0.860117757 + 1.54118254e-4 * t + 1.28641212e-7 * t**2) / (1 + 8.42420235e-4 * t + 7.08145163e-7 * t**2)
    v = (0.317398726 + 4.22806245e-5 * t + 4.20481691e-8 * t**2) / (1 - 2.89741816e-5 * t + 1.61456053e-7 * t**2)
    return u, v


_LOCUS_U, _LOCUS_V = _krystek(LOCUS_T)


def cct_duv(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """CCT (K), signed Duv and a clipped flag, from CIE 1931 x, y."""
    u, v = uv1960(np.asarray(x, float), np.asarray(y, float))
    cct = np.full(u.shape, np.nan)
    duv = np.full(u.shape, np.nan)
    good = np.isfinite(u) & np.isfinite(v)
    idx = np.where(good)[0]
    for lo in range(0, len(idx), 2000):
        sel = idx[lo : lo + 2000]
        d2 = (u[sel, None] - _LOCUS_U[None]) ** 2 + (v[sel, None] - _LOCUS_V[None]) ** 2
        k = d2.argmin(axis=1)
        cct[sel] = LOCUS_T[k]
        duv[sel] = np.sign(v[sel] - _LOCUS_V[k]) * np.sqrt(d2[np.arange(len(sel)), k])
    clipped = good & ((cct <= LOCUS_T[0]) | (cct >= LOCUS_T[-1]))
    return cct, duv, clipped


def selftest() -> dict:
    """Numerical checks of the colour pipeline; raises AssertionError on failure."""
    flat = np.ones((1, len(WAVE)))
    x, y = xy_from_flux(flat)
    assert abs(x[0] - 1 / 3) < 0.01 and abs(y[0] - 1 / 3) < 0.01, ("equal-energy white", x, y)
    temps = np.array([3000.0, 4000.0, 5000.0, 6500.0, 9000.0, 14000.0])
    bb = planck(WAVE, temps)
    x, y = xy_from_flux(bb)
    cct, duv, _ = cct_duv(x, y)
    assert np.all(np.abs(duv) < 0.004), ("blackbody off the locus", duv)
    assert np.all(np.abs(cct / temps - 1) < 0.05), ("blackbody CCT", cct)
    x65, y65 = xy_from_flux(planck(WAVE, np.array([6500.0])))
    assert abs(x65[0] - 0.3135) < 0.005 and abs(y65[0] - 0.3237) < 0.005, ("Planck 6500 K", x65, y65)
    return {"bb_max_abs_duv": float(np.abs(duv).max()), "bb_max_cct_ratio_err": float(np.abs(cct / temps - 1).max()),
            "planck6500_xy": [float(x65[0]), float(y65[0])]}


# --- XP calibration -------------------------------------------------------------------------


def calibrate(xp: pd.DataFrame, chunk: int = 2000) -> tuple[np.ndarray, np.ndarray]:
    from gaiaxpy import calibrate as gxp_calibrate

    flux = np.full((len(xp), len(WAVE)), np.nan)
    err = np.full_like(flux, np.nan)
    for lo in range(0, len(xp), chunk):
        part = xp.iloc[lo : lo + chunk].copy()
        for col in part.columns:
            if col.endswith(("_coefficients", "_coefficient_errors", "_coefficient_correlations")):
                part[col] = part[col].apply(lambda v: np.asarray(v, dtype=float))
        spectra, _ = gxp_calibrate(part, sampling=WAVE, save_file=False)
        order = pd.Index(spectra["source_id"]).get_indexer(part["source_id"])
        ok = order >= 0
        flux[lo : lo + chunk][ok] = np.vstack(spectra["flux"].to_numpy())[order[ok]]
        err[lo : lo + chunk][ok] = np.vstack(spectra["flux_error"].to_numpy())[order[ok]]
        print(f"  calibrated {min(lo + chunk, len(xp)):,}/{len(xp):,}", flush=True)
    return flux, err


def load_or_calibrate(xp: pd.DataFrame, path) -> tuple[np.ndarray, np.ndarray]:
    """Reuse the sampled spectra if they cover the same sources and wavelength grid."""
    ids = xp["source_id"].to_numpy()
    if path.is_file():
        z = np.load(path)
        if np.array_equal(z["source_id"], ids) and np.array_equal(z["wave"], WAVE):
            print("  reusing sampled spectra", flush=True)
            return z["flux"], z["flux_error"]
    flux, err = calibrate(xp)
    np.savez_compressed(path, wave=WAVE, flux=flux, flux_error=err, source_id=ids)
    return flux, err


# --- blackbody residual ----------------------------------------------------------------------


def fit_blackbody(flux: np.ndarray, err: np.ndarray) -> dict[str, np.ndarray]:
    m = (WAVE >= FIT_BAND[0]) & (WAVE <= FIT_BAND[1])
    w = WAVE[m]
    f = flux[:, m]
    e = err[:, m]
    valid = np.isfinite(f) & np.isfinite(e) & (e > 0)
    level = np.nanmedian(np.where(valid, f, np.nan), axis=1)
    e_eff = np.sqrt(np.where(valid, e, 0.0) ** 2 + (SYS_FLOOR * np.abs(level))[:, None] ** 2)
    wt = np.where(valid & (e_eff > 0), 1.0 / e_eff**2, 0.0)
    f0 = np.where(valid, f, 0.0)
    shapes = planck(w, BB_T)
    shapes = shapes / shapes.max(axis=1, keepdims=True)
    best_chi = np.full(len(flux), np.inf)
    best_k = np.zeros(len(flux), int)
    best_s = np.zeros(len(flux))
    for k, b in enumerate(shapes):
        s = (wt * f0 * b).sum(1) / np.maximum((wt * b**2).sum(1), 1e-300)
        chi = (wt * (f0 - s[:, None] * b) ** 2).sum(1)
        better = chi < best_chi
        best_chi[better], best_k[better], best_s[better] = chi[better], k, s[better]
    n_pix = valid.sum(1)
    model = best_s[:, None] * shapes[best_k]
    resid = np.where(valid, f0 - model, np.nan)
    frac = resid / np.where(model > 0, model, np.nan)
    pos_def = np.nansum(np.minimum(resid, 0.0), axis=1) * STEP
    tot = np.nansum(model * valid, axis=1) * STEP
    out = {
        "bb_teff": BB_T[best_k], "bb_scale": best_s, "bb_chi2nu": best_chi / np.maximum(n_pix - 2, 1),
        "bb_n_pix": n_pix, "bb_frac_deficit": -pos_def / np.where(tot > 0, tot, np.nan),
    }
    out |= strongest_dip(frac, e / np.where(model > 0, model, np.nan), w)
    return out


def strongest_dip(frac: np.ndarray, frac_err: np.ndarray, w: np.ndarray) -> dict[str, np.ndarray]:
    n = len(frac)
    half = int(np.ceil(3 * SMOOTH_NM / STEP))
    kern = np.exp(-0.5 * (np.arange(-half, half + 1) * STEP / SMOOTH_NM) ** 2)
    width, score, sigma = np.zeros(n), np.zeros(n), np.zeros(n)
    depth, centre = np.full(n, np.nan), np.full(n, np.nan)
    for i in range(n):
        ok = np.isfinite(frac[i]) & np.isfinite(frac_err[i])
        if ok.sum() < 20:
            continue
        d = -np.convolve(np.where(ok, frac[i], 0.0), kern, "same") / np.maximum(np.convolve(ok, kern, "same"), 1e-9)
        edges = np.diff(np.r_[False, d > DIP_MIN, False].astype(int))
        for a, b in zip(np.where(edges == 1)[0], np.where(edges == -1)[0]):
            ew = d[a:b].sum() * STEP
            err = np.sqrt(OVERSAMPLE * np.nansum(frac_err[i, a:b] ** 2)) * STEP
            if err > 0 and ew / err >= DIP_SIG and ew > score[i]:
                score[i], sigma[i], depth[i] = ew, ew / err, d[a:b].max()
                width[i] = ew / depth[i]
                centre[i] = (w[a:b] * d[a:b]).sum() / d[a:b].sum()
    return {"deficit_width_nm": width, "deficit_depth": depth, "deficit_centre_nm": centre,
            "deficit_sigma": sigma, "deficit_score": score,
            "deficit_tag": np.array([tag_line(c, wd) for c, wd in zip(centre, width)], dtype=object)}


def tag_line(centre: float, width: float) -> str | None:
    if not np.isfinite(centre) or width < MIN_RUN_NM:
        return None
    tol = min(max(25.0, width / 2.0), 40.0)
    tags = [t for t in LINE_TAGS if width <= BALMER_MAX_NM or not t[0].startswith("H")]
    name, c = min(tags, key=lambda t: abs(t[1] - centre))
    return name if abs(c - centre) <= tol else "untagged"


# --- anomaly ---------------------------------------------------------------------------------


def coefficient_matrix(xp: pd.DataFrame) -> np.ndarray:
    nb = max(len(v) for v in xp["bp_coefficients"])
    nr = max(len(v) for v in xp["rp_coefficients"])
    mat = np.zeros((len(xp), nb + nr))
    for i, (b, r) in enumerate(zip(xp["bp_coefficients"], xp["rp_coefficients"])):
        mat[i, : len(b)] = np.nan_to_num(np.asarray(b, float))
        mat[i, nb : nb + len(r)] = np.nan_to_num(np.asarray(r, float))
    norm = np.linalg.norm(mat, axis=1, keepdims=True)
    return mat / np.where(norm > 0, norm, 1.0)


def pca_anomaly(mat: np.ndarray, fit: np.ndarray, var_target: float = 0.99, k_max: int = 12):
    mean = mat[fit].mean(axis=0)
    _, s, vt = np.linalg.svd(mat[fit] - mean, full_matrices=False)
    cum = np.cumsum(s**2) / np.sum(s**2)
    k = int(min(np.searchsorted(cum, var_target) + 1, k_max))
    comps = vt[:k]
    scores = (mat - mean) @ comps.T
    err = np.linalg.norm((mat - mean) - scores @ comps, axis=1)
    return err, scores, k, float(cum[k - 1])


def percentile_in_bin(values: np.ndarray, cct: np.ndarray, pop: np.ndarray) -> np.ndarray:
    """Percent of population stars in the same CCT bin that lie strictly below each value.

    Strictly below, so the many stars tied at deficit_score = 0 rank 0, not near 100.
    """
    out = np.full(len(values), np.nan)
    bins = np.digitize(cct, CCT_EDGES) - 1
    for b in range(len(CCT_EDGES) - 1):
        ref = np.sort(values[pop & (bins == b) & np.isfinite(values)])
        sel = (bins == b) & np.isfinite(values)
        if len(ref) >= 20 and sel.any():
            out[sel] = 100.0 * np.searchsorted(ref, values[sel], side="left") / len(ref)
    return out


# --- main ------------------------------------------------------------------------------------

BASE_COLS = ["source_id", "ra", "dec", "l", "b", "parallax", "parallax_over_error", "phot_g_mean_mag",
             "bp_rp", "absolute_g_mag", "ruwe", "ipd_frac_multi_peak", "blended", "phot_variable_flag"]


def main() -> None:
    check = selftest()
    print("selftest ok:", check, flush=True)
    if "--selftest" in sys.argv:
        return
    paths = analysis_paths(ANALYSIS_ID)
    cache = paths.cache_dir
    volume = pd.read_parquet(cache / "volume.parquet")
    refs = pd.read_parquet(cache / "refs_matched.parquet")
    refs = refs[refs["source_id"].notna()].copy()
    refs["source_id"] = refs["source_id"].astype("int64")
    refs = refs.drop_duplicates("source_id")
    xp = pd.read_parquet(cache / "xp_coefficients.parquet").drop_duplicates("source_id").reset_index(drop=True)
    xp["source_id"] = xp["source_id"].astype("int64")

    vol_cols = BASE_COLS + ["c_star_sigma", "volume_slice", "xp_cut"]
    extra = refs.loc[~refs["source_id"].isin(volume["source_id"]), BASE_COLS]
    base = pd.concat([volume[vol_cols].assign(in_volume=True), extra.assign(in_volume=False)], ignore_index=True)
    ref_info = refs[["source_id", "name", "set", "sptype", "cie_x", "cie_y", "cct_k", "hex"]].rename(
        columns={"name": "ref_name", "set": "ref_set", "sptype": "ref_sptype", "cie_x": "pub_x",
                 "cie_y": "pub_y", "cct_k": "pub_cct", "hex": "pub_hex"})
    df = xp[["source_id"]].merge(base, on="source_id", how="left").merge(ref_info, on="source_id", how="left")
    df["in_volume"] = df["in_volume"].fillna(False).astype(bool)
    df["xp_cut"] = df["xp_cut"].fillna(False).astype(bool)
    print(f"spectra: {len(df):,} ({int(df['in_volume'].sum()):,} in volume, "
          f"{int(df['ref_name'].notna().sum()):,} reference)", flush=True)

    flux, err = load_or_calibrate(xp, cache / "xp_sampled.npz")
    win = (WAVE > 400) & (WAVE < 900)
    df["snr"] = np.nanmedian(flux[:, win], axis=1) / np.nanmedian(err[:, win], axis=1)

    x, y = xy_from_flux(flux)
    df["xp_x"], df["xp_y"] = x, y
    df["xp_cct"], df["xp_duv"], df["cct_clipped"] = cct_duv(x, y)
    px, py = df["pub_x"].to_numpy(float), df["pub_y"].to_numpy(float)
    df["pub_cct_locus"], df["pub_duv"], _ = cct_duv(px, py)

    df = pd.concat([df, pd.DataFrame(fit_blackbody(flux, err))], axis=1)

    # Hygiene flags (flags, not cuts).
    nb = xp["bp_n_measurements"].to_numpy(float)
    nr = xp["rp_n_measurements"].to_numpy(float)
    chi_b = xp["bp_chi_squared"] / np.maximum(xp["bp_n_measurements"] - xp["bp_n_parameters"], 1)
    chi_r = xp["rp_chi_squared"] / np.maximum(xp["rp_n_measurements"] - xp["rp_n_parameters"], 1)
    pop = df["in_volume"].to_numpy()
    p99_b, p99_r = np.nanpercentile(chi_b[pop], 99), np.nanpercentile(chi_r[pop], 99)
    p01_sb = np.nanpercentile(xp["bp_relative_shrinking"][pop], 1)
    p01_sr = np.nanpercentile(xp["rp_relative_shrinking"][pop], 1)
    df["hyg_nmeas"] = (nb >= MIN_MEAS) & (nr >= MIN_MEAS)
    df["hyg_fit"] = ((chi_b <= p99_b) & (chi_r <= p99_r)
                     & (xp["bp_relative_shrinking"] >= p01_sb) & (xp["rp_relative_shrinking"] >= p01_sr)).to_numpy()
    df["ruwe_missing"] = df["ruwe"].isna()
    df["hyg_ruwe"] = (df["ruwe"] < RUWE_MAX).fillna(False)
    df["hyg_ipd"] = (df["ipd_frac_multi_peak"] <= IPD_MAX).fillna(False)
    df["hygiene_pass"] = df[["hyg_nmeas", "hyg_fit", "hyg_ruwe", "hyg_ipd"]].all(axis=1)

    # Anomaly scores: model fitted on tier A hygiene-passing volume stars.
    df["snr_tier"] = "C"
    for tier, (lo, hi) in SNR_TIERS.items():
        df.loc[(df["snr"] >= lo) & (df["snr"] < hi), "snr_tier"] = tier
    pop_all = (df["in_volume"] & df["xp_cut"] & df["hygiene_pass"]).to_numpy()
    fit = pop_all & (df["snr_tier"] == "A").to_numpy()
    mat = coefficient_matrix(xp)
    df["pca_err"], scores, k, cumvar = pca_anomaly(mat, fit)
    df["iforest_score"] = np.nan
    try:
        from sklearn.ensemble import IsolationForest

        forest = IsolationForest(n_estimators=300, random_state=20261228, n_jobs=-1).fit(scores[fit])
        df["iforest_score"] = -forest.score_samples(scores)
    except ImportError:
        print("scikit-learn not installed; iforest_score left empty", flush=True)

    cct = df["xp_cct"].to_numpy()
    # Past the 15000 K end of the locus, Duv is a distance to the endpoint, not a colour offset.
    signals = {"pct_duv": df["xp_duv"].abs().where(~df["cct_clipped"]).to_numpy(), "pct_deficit": df["deficit_score"].to_numpy(),
               "pct_pca": df["pca_err"].to_numpy()}
    for name, values in signals.items():
        out = np.full(len(df), np.nan)
        for tier in SNR_TIERS:
            in_tier = (df["snr_tier"] == tier).to_numpy()
            pct = percentile_in_bin(values, cct, pop_all & in_tier)
            out[in_tier] = pct[in_tier]
        df[name] = out
    df["anomaly_max"] = df[["pct_duv", "pct_deficit", "pct_pca"]].max(axis=1)

    df.to_parquet(cache / "features.parquet", index=False)

    summary = summarise(df, fit, k, cumvar, check)
    (cache / "features_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2), flush=True)


def summarise(df: pd.DataFrame, fit: np.ndarray, k: int, cumvar: float, check: dict) -> dict:
    pc20 = df[(df["ref_set"] == "pc20") & df["xp_duv"].notna() & df["pub_duv"].notna()]
    green = df[df["ref_name"].fillna("").str.contains("J133001")]
    pop = df[fit]

    def calib(sub: pd.DataFrame) -> dict:
        if len(sub) < 3:
            return {"n": int(len(sub))}
        d = sub["xp_duv"] - sub["pub_duv"]
        return {"n": int(len(sub)), "median_dduv": float(d.median()), "median_abs_dduv": float(d.abs().median()),
                "p84_abs_dduv": float(d.abs().quantile(0.84)),
                "r_cct": float(np.corrcoef(sub["xp_cct"], sub["pub_cct_locus"])[0, 1]),
                "r_log_cct": float(np.corrcoef(np.log(sub["xp_cct"]), np.log(sub["pub_cct_locus"]))[0, 1]),
                "median_cct_ratio": float((sub["xp_cct"] / sub["pub_cct_locus"]).median())}

    g = {}
    if len(green):
        r = green.iloc[0]
        g = {k_: (None if pd.isna(r[k_]) else (r[k_].item() if hasattr(r[k_], "item") else r[k_]))
             for k_ in ["source_id", "snr", "snr_tier", "xp_x", "xp_y", "xp_cct", "xp_duv", "pub_duv", "deficit_width_nm",
                        "deficit_depth", "deficit_centre_nm", "deficit_tag", "bb_chi2nu", "pct_deficit",
                        "pct_pca", "hygiene_pass"]}
    return {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "selftest": check,
        "n_spectra": int(len(df)), "n_in_volume": int(df["in_volume"].sum()), "n_fit_population": int(fit.sum()),
        "snr_tiers": {t: int(n) for t, n in df.loc[df["in_volume"] & df["xp_cut"] & df["hygiene_pass"], "snr_tier"].value_counts().items()},
        "n_hygiene_pass": int(df["hygiene_pass"].sum()),
        "pca": {"k": k, "cum_var": cumvar},
        "calibration_pc20_all": calib(pc20),
        "calibration_pc20_hygiene": calib(pc20[pc20["hygiene_pass"]]),
        "population": {"median_cct": float(pop["xp_cct"].median()), "median_abs_duv": float(pop["xp_duv"].abs().median()),
                       "median_duv": float(pop["xp_duv"].median()), "max_duv": float(pop["xp_duv"].max()),
                       "n_duv_gt_0p015": int((pop["xp_duv"] > 0.015).sum())},
        "green_star_J1330+6435": g,
        "credits": ("This work has made use of data from the European Space Agency (ESA) mission Gaia "
                    "(https://www.cosmos.esa.int/gaia), processed by the Gaia Data Processing and Analysis "
                    "Consortium (DPAC)."),
    }


if __name__ == "__main__":
    main()
