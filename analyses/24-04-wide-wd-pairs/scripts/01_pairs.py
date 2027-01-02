#!/usr/bin/env python3
"""Wide white dwarf pairs and a cooling-order test (``plan.md``, W0-W2).

``--max-au`` reruns with another separation limit; outputs get an ``_<limit>au`` suffix.
"""

from __future__ import annotations

import argparse
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots

MAX_AU, SHIFT_DEG, SEED, N_NULL = 50_000.0, 0.5, 20270102, 5000
R_SUN, L_SUN, SIGMA = 6.957e8, 3.828e26, 5.670374e-8
PC = 3.0857e16
TEMPS = np.logspace(np.log10(3000.0), np.log10(40000.0), 600)


def unit(ra: np.ndarray, dec: np.ndarray) -> np.ndarray:
    r, d = np.radians(ra), np.radians(dec)
    return np.column_stack([np.cos(d) * np.cos(r), np.cos(d) * np.sin(r), np.sin(d)])


def find_pairs(s: pd.DataFrame, shift: float = 0.0) -> pd.DataFrame:
    """Pairs (i, j) passing the separation, parallax and proper motion cuts."""
    base = unit(s["ra"].to_numpy(), s["dec"].to_numpy())
    moved = unit(s["ra"].to_numpy(), s["dec"].to_numpy() + shift)
    # Widest angle any star can need: MAX_AU at 100 pc parallax floor of 10 mas.
    plx = s["parallax"].to_numpy()
    radius = np.radians(MAX_AU * plx.max() / 1000.0 / 3600.0)
    near = cKDTree(base).query_ball_point(moved, 2 * np.sin(radius / 2))
    ij = np.array([(i, j) for i, js in enumerate(near) for j in js if i < j], int).reshape(-1, 2)
    i, j = ij[:, 0], ij[:, 1]
    theta = 2 * np.arcsin(np.linalg.norm(moved[i] - base[j], axis=1) / 2) * 206264.806
    mean_plx = (plx[i] + plx[j]) / 2
    err = s["parallax_error"].to_numpy()
    sig = np.hypot(err[i], err[j])
    dmu = np.hypot(s["pmra"].to_numpy()[i] - s["pmra"].to_numpy()[j], s["pmdec"].to_numpy()[i] - s["pmdec"].to_numpy()[j])
    keep = ((theta * 1000.0 / mean_plx < MAX_AU) & (np.abs(plx[i] - plx[j]) < 3 * sig)
            & (dmu < 0.44 * mean_plx**1.5 / np.sqrt(np.maximum(theta, 0.1)) + 3 * sig))
    return pd.DataFrame({"i": i[keep], "j": j[keep], "sep_au": (theta * 1000.0 / mean_plx)[keep]})


def blackbody(wave: np.ndarray, flux: np.ndarray, err: np.ndarray, plx: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """T (K) and R (R_sun) from F_lambda = pi (R/d)^2 B_lambda(T)."""
    m = (wave >= 400) & (wave <= 900)
    lam = wave[m] * 1e-9
    planck = 2 * 6.626e-34 * 2.998e8**2 / lam**5 / np.expm1(6.626e-34 * 2.998e8 / (lam[None] * 1.381e-23 * TEMPS[:, None]))
    model = np.pi * planck * 1e-9  # W m^-2 nm^-1 at R = d
    temp, radius = np.full(len(flux), np.nan), np.full(len(flux), np.nan)
    for k in range(len(flux)):
        f, e = flux[k, m], err[k, m]
        ok = np.isfinite(f) & np.isfinite(e) & (e > 0)
        if ok.sum() < 50:
            continue
        w = np.where(ok, 1 / np.where(ok, e**2 + (0.02 * f) ** 2, 1), 0.0)
        f = np.where(ok, f, 0.0)
        scale = (model * (w * f)).sum(1) / (model**2 * w).sum(1)
        chi = (w * (f - scale[:, None] * model) ** 2).sum(1)
        b = chi.argmin()
        if scale[b] > 0:
            temp[k] = TEMPS[b]
            radius[k] = np.sqrt(scale[b]) * (1000.0 / plx[k]) * PC / R_SUN
    return temp, radius


def nauenberg_mass(radius: np.ndarray) -> np.ndarray:
    grid = np.linspace(0.15, 1.38, 2000)
    x = (grid / 1.454) ** (2 / 3)
    r = 0.01125 * np.sqrt(1 / x - x)
    return np.interp(radius, r[::-1], grid[::-1], left=np.nan, right=np.nan)


def main() -> None:
    global MAX_AU
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-au", type=float, default=MAX_AU)
    args = parser.parse_args()
    tag = "" if args.max_au == MAX_AU else f"_{args.max_au:.0f}au"
    MAX_AU = args.max_au
    paths = analysis_paths("24-04-wide-wd-pairs", ensure_cache=True)
    cache = analysis_paths("23-03-wd-chromaticity-oddballs").cache_dir
    s = pd.read_parquet(cache / "volume.parquet").drop_duplicates("source_id")
    s["mg"] = s["phot_g_mean_mag"] + 5 * np.log10(s["parallax"]) - 10
    s = s[(s["mg"] > 9.63 + 3.25 * s["bp_rp"]) & (s["mg"] < 18) & (s["parallax_over_error"] >= 20)
          & (s["ruwe"] < 1.4) & s["pmra"].notna()].reset_index(drop=True)

    z = np.load(cache / "xp_sampled.npz")
    rows = pd.Index(z["source_id"]).get_indexer(s["source_id"])
    have = rows >= 0
    flux, err = z["flux"][rows[have]], z["flux_error"][rows[have]]
    s["temp"], s["radius"], s["snr"] = np.nan, np.nan, np.nan
    s.loc[have, "temp"], s.loc[have, "radius"] = blackbody(z["wave"], flux, err, s.loc[have, "parallax"].to_numpy())
    win = (z["wave"] > 400) & (z["wave"] < 900)
    s.loc[have, "snr"] = np.nanmedian(flux[:, win], axis=1) / np.nanmedian(err[:, win], axis=1)
    s["mass"] = nauenberg_mass(s["radius"].to_numpy())
    lum = 4 * np.pi * (s["radius"] * R_SUN) ** 2 * SIGMA * s["temp"] ** 4 / L_SUN
    s["logt"] = (5 / 7) * np.log10(s["mass"] / lum)  # Mestel ranking; arbitrary zero

    pairs = find_pairs(s)
    chance = len(find_pairs(s, SHIFT_DEG))
    rate = chance / max(len(pairs), 1)
    good = ((s["snr"] >= 10) & s["temp"].between(4500, 20000) & s["mass"].notna()).to_numpy()
    median_mass = float(s.loc[good, "mass"].median())
    out = {"max_au": MAX_AU, "n_wd": int(len(s)), "n_pairs": int(len(pairs)), "n_chance": chance, "chance_rate": rate,
           "n_good": int(good.sum()), "median_mass": median_mass,
           "W0": "support" if rate < 0.10 else "cut", "W1": "support" if 0.5 <= median_mass <= 0.75 else "cut"}
    use = pairs[good[pairs["i"]] & good[pairs["j"]]]
    mass, logt = s["mass"].to_numpy(), s["logt"].to_numpy()
    i, j = use["i"].to_numpy(), use["j"].to_numpy()
    wide = np.abs(mass[i] - mass[j]) > 0.1
    i, j = i[wide], j[wide]
    ordered = (mass[i] - mass[j]) * (logt[i] - logt[j]) > 0
    if out["W0"] == "support" and out["W1"] == "support" and len(i) >= 30:
        rng = np.random.default_rng(SEED)
        pool = np.flatnonzero(good)
        null = np.empty(N_NULL)
        for k in range(N_NULL):
            a, b = np.empty(0, int), np.empty(0, int)
            while len(a) < len(i):
                x, y = rng.choice(pool, 4 * len(i)), rng.choice(pool, 4 * len(i))
                sel = np.abs(mass[x] - mass[y]) > 0.1
                a, b = np.r_[a, x[sel]], np.r_[b, y[sel]]
            a, b = a[: len(i)], b[: len(i)]
            null[k] = np.mean((mass[a] - mass[b]) * (logt[a] - logt[b]) > 0)
        frac = float(ordered.mean())
        out["W2_result"] = {"n": int(len(i)), "fraction": frac, "null_median": float(np.median(null)),
                            "null_99": float(np.quantile(null, 0.99)), "p": float((1 + (null >= frac).sum()) / (1 + N_NULL))}
        out["W2"] = "support" if frac > np.quantile(null, 0.99) else "cut"
    else:
        out["W2"] = f"not run ({len(i)} usable pairs)"
    table = pairs.assign(source_id_1=s["source_id"].to_numpy()[pairs["i"]], source_id_2=s["source_id"].to_numpy()[pairs["j"]])
    table.drop(columns=["i", "j"]).to_parquet(paths.cache_dir / f"wd_pairs{tag}.parquet", index=False)
    (paths.img_dir / f"summary{tag}.json").write_text(json.dumps(out, indent=2) + "\n")

    configure_plots()
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    ax.scatter(s.loc[good, "bp_rp"], s.loc[good, "mg"], s=1, color="0.8", rasterized=True)
    for a, b in zip(pairs["i"], pairs["j"]):
        ax.plot(s["bp_rp"].to_numpy()[[a, b]], s["mg"].to_numpy()[[a, b]], lw=0.5, marker=".", ms=3, color="C0", alpha=0.5)
    ax.invert_yaxis()
    ax.set_xlabel("BP − RP (mag)")
    ax.set_ylabel("$M_G$ (mag)")
    ax.set_title(f"Wide white dwarf pairs within 100 pc (N = {len(pairs):,})")
    fig.tight_layout()
    fig.savefig(paths.img_dir / f"wd_pairs{tag}.png", dpi=150)
    plt.close(fig)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
