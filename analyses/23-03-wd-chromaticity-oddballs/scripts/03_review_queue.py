#!/usr/bin/env python3
"""Pick white dwarfs for human review and draw one panel per candidate.

Reads ``features.parquet``, ``xp_sampled.npz`` (``01_features.py``) and ``volume.parquet``.

Selection uses Gaia quantities only (hygiene-passing volume stars):

1. the top ``TAG_K`` stars by dip strength for each line family (Na, Ca, C2, H, untagged);
2. then round-robin over CCT bin x G bin strata, best ``anomaly_max`` first, up to the tier
   budget. Percentiles are capped by bin size, so a global cut would miss small bins.

Tier A (S/N >= 10) and tier B (S/N 5-10) are separate lists. Published classifications are
looked up afterwards; they set the review order and never the selection:

- spectroscopic types: O'Brien+2024 (40 pc) and the Hollands+2026 reference table;
- archival spectra: SDSS DR18 only (SkyServer). DESI and LAMOST are NOT checked. The SDSS
  class is the pipeline's and is often wrong for peculiar white dwarfs;
- known variables: AAVSO VSX;
- machine predictions from Gaia XP: Vincent+2024 and Garcia-Zamora+2023. These are not
  spectroscopic, and they use the same kind of XP data as this analysis.

White dwarf + M dwarf pairs are set aside before selection: at least ``ABOVE_SEQUENCE_MAG``
above the sequence and brighter at 850-950 nm than at 600-700 nm. Their red rise mimics a
wide H-alpha dip. This rule was added after the first queue, where they took ~10 slots.

A lookup that fails is recorded as "not checked", never as "no match".

Outputs: ``data/review_queue.csv`` (``verdict`` and ``note`` already filled in are kept on
rerun), ``data/review_wd_mdwarf.csv``, ``data/review_failed_hygiene.csv``, ``img/review_sheet_*.png``.
Run on the compute host: ``uv run python scripts/03_review_queue.py``. Copy an edited CSV
back to the host before rerunning there.
"""

from __future__ import annotations

import re
import time
import warnings
from concurrent.futures import ThreadPoolExecutor

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests

from gaia_common.paths import analysis_paths
from gaia_common.plotting import configure_plots
from gaia_common.tap import run_adql_sync

ANALYSIS_ID = "23-03-wd-chromaticity-oddballs"
BUDGET = {"A": 50, "B": 15}
TAG_K = {"A": 2, "B": 1}
CCT_EDGES = [0, 4000, 5000, 6000, 7500, 10000, 15000, np.inf]
G_EDGES = [0, 17.0, 18.5, np.inf]
FAMILY = {"NaD": "Na", "CaI": "Ca", "CaHK": "Ca", "C2_470": "C2", "C2_563": "C2", "C2/Mg_517": "C2",
          "Halpha": "H", "Hbeta": "H", "Hgamma": "H", "untagged": "untagged"}
ABOVE_SEQUENCE_MAG = 1.0  # flag: this much brighter than the sequence at the same colour

VIZIER_SERVER = "vizier.cfa.harvard.edu"  # CDS was down on 2026-12-28
CATALOGUES = {"obrien24": ("J/MNRAS/527/8687/tablea1", "SpType"),
              "vincent24": ("J/A+A/682/A5", "SpType"),
              "garciazamora23": ("J/A+A/679/A127", "SPPred"),
              "vsx": ("B/vsx/vsx", "Type")}
LOOKUPS = [*CATALOGUES, "sdss18"]
SKYSERVER = "https://skyserver.sdss.org/dr18/SkyServerWS/SearchTools/SqlSearch"
SDSS_EPOCH = 2005.0
MATCH_ARCSEC = {"vsx": 6.0}  # VSX positions are not propagated to 2016; others: 2 arcsec
CAT_EPOCH = 2016.0

BLUE, ORANGE, INK, MUTED = "#2a78d6", "#eb6834", "#0b0b0b", "#898781"


# --- selection ---------------------------------------------------------------------------


def select(tier_df: pd.DataFrame, budget: int, tag_k: int) -> pd.DataFrame:
    df = tier_df.copy()
    pct = np.sort(df[["pct_duv", "pct_deficit", "pct_pca"]].fillna(0).to_numpy(), axis=1)
    df["_second"] = pct[:, 1]
    df["_stratum"] = [f"{c}-{g}" for c, g in zip(np.digitize(df["xp_cct"], CCT_EDGES), np.digitize(df["phot_g_mean_mag"], G_EDGES))]
    order = df.sort_values(["anomaly_max", "_second"], ascending=False)
    picked: dict[int, str] = {}
    for fam in ["Na", "Ca", "C2", "H", "untagged"]:
        for sid in df[df["line_family"] == fam].nlargest(tag_k, "deficit_score")["source_id"]:
            picked.setdefault(int(sid), f"strongest {fam} dip")
    queues = {k: list(v["source_id"].astype(int)) for k, v in order.groupby("_stratum")}
    while len(picked) < budget and any(queues.values()):
        for key in sorted(queues):
            while queues[key]:
                sid = queues[key].pop(0)
                if sid not in picked:
                    picked[sid] = "top of CCT/G stratum"
                    break
            if len(picked) >= budget:
                break
    out = df[df["source_id"].isin(picked)].drop(columns=["_second", "_stratum"])
    return out.assign(picked_as=out["source_id"].map(picked))


def height_above_sequence(df: pd.DataFrame, ref: pd.DataFrame) -> np.ndarray:
    """Magnitudes brighter than the median M_G at the same BP-RP (positive = above)."""
    bins = np.arange(-0.6, 2.6, 0.1)
    med = ref.groupby(np.digitize(ref["bp_rp"], bins))["absolute_g_mag"].agg(["median", "size"])
    med = med[med["size"] >= 10]
    x = bins[med.index.to_numpy() - 1] + 0.05
    return np.interp(df["bp_rp"], x, med["median"]) - df["absolute_g_mag"].to_numpy()


# --- lookups -----------------------------------------------------------------------------


def catalogue_match(args) -> tuple[str, pd.Series | None]:
    """Nearest-match value per source; None if the service failed."""
    import astropy.units as u
    from astropy.coordinates import SkyCoord
    from astroquery.vizier import Vizier

    key, df = args
    cat, col = CATALOGUES[key]
    pos = SkyCoord(df["ra16"].to_numpy() * u.deg, df["dec16"].to_numpy() * u.deg)
    for attempt in range(2):
        try:
            tabs = Vizier(vizier_server=VIZIER_SERVER, columns=["*", "+_r", col], row_limit=2000,
                          timeout=60).query_region(pos, radius=MATCH_ARCSEC.get(key, 2.0) * u.arcsec, catalog=cat)
            out = pd.Series("", index=df.index, dtype=object)
            if len(tabs):
                t = tabs[0].to_pandas().sort_values("_r").drop_duplicates("_q")
                out.iloc[t["_q"].to_numpy() - 1] = t[col].fillna("").astype(str).str.strip().to_numpy()
            return key, out
        except Exception as exc:  # noqa: BLE001 - reported below as "not checked"
            print(f"  {key}: {str(exc)[:100]} (attempt {attempt + 1})", flush=True)
            time.sleep(3)
    return key, None


def sdss_spectra(df: pd.DataFrame) -> pd.Series:
    """SDSS DR18 pipeline class of any spectrum within 3 arcsec (position moved to ~2005)."""

    def one(row) -> str:
        dt = SDSS_EPOCH - row.ref_epoch
        dec = row.dec + np.nan_to_num(row.pmdec) * dt / 3.6e6
        ra = row.ra + np.nan_to_num(row.pmra) * dt / 3.6e6 / np.cos(np.radians(row.dec))
        sql = ("SELECT s.class, s.subClass FROM dbo.fGetNearbySpecObjEq("
               f"{ra},{dec},0.05) n JOIN SpecObj s ON s.specObjID=n.specObjID")
        for _ in range(2):
            try:
                text = requests.get(SKYSERVER, params={"cmd": sql, "format": "csv"}, timeout=20)
                text.raise_for_status()
                lines = text.text.strip().splitlines()
                if len(lines) >= 2 and lines[1].startswith("class"):
                    return " / ".join(sorted({x.replace(",", " ").strip() for x in lines[2:]}))
            except requests.RequestException:
                pass
            time.sleep(1)
        return "not checked"

    with ThreadPoolExecutor(5) as pool:
        return pd.Series(list(pool.map(one, df.itertuples())), index=df.index)


def neighbours(df: pd.DataFrame, cache) -> pd.Series:
    """Number of other DR4 sources within 3 arcsec brighter than G + 3 (NaN if not checked)."""
    path = cache / "review_neighbours.parquet"
    known = pd.read_parquet(path) if path.is_file() else pd.DataFrame({"source_id": pd.Series(dtype="int64"), "n_neighbour": pd.Series(dtype=float)})
    todo = df[~df["source_id"].isin(known["source_id"])]

    def one(row) -> tuple[int, float]:
        query = ("SELECT source_id, phot_g_mean_mag FROM gaiadr4.gaia_source WHERE 1 = CONTAINS("
                 f"POINT('ICRS', ra, dec), CIRCLE('ICRS', {row.ra}, {row.dec}, {3 / 3600}))")
        for _ in range(2):
            try:
                hit = run_adql_sync(query, timeout_s=45)
                if (hit["source_id"] == row.source_id).any():
                    other = hit[hit["source_id"] != row.source_id]
                    return row.source_id, float((other["phot_g_mean_mag"] < row.phot_g_mean_mag + 3).sum())
            except Exception:  # noqa: BLE001 - left as NaN = not checked
                time.sleep(2)
        return row.source_id, np.nan

    if len(todo):
        with ThreadPoolExecutor(6) as pool:
            new = pd.DataFrame(list(pool.map(one, todo.itertuples())), columns=["source_id", "n_neighbour"])
        known = pd.concat([known, new.dropna()], ignore_index=True)
        known.to_parquet(path, index=False)
    return df["source_id"].map(known.set_index("source_id")["n_neighbour"])


def novelty(row) -> str:
    spec = row["obrien24"] if row["obrien24"] not in ("", "not checked") else (row["ref_sptype"] or "")
    if row["vsx"] not in ("", "not checked") or row["ref_set"] in ("dz", "dq", "ir_faint") or re.search(r"[ZQHPX]", spec):
        return "known peculiar"
    if spec:
        return "known ordinary"
    return "untyped" if row["obrien24"] != "not checked" else "not checked"


# --- figures -----------------------------------------------------------------------------


def draw_sheet(rows: pd.DataFrame, bg: pd.DataFrame, spec: dict, path) -> None:
    w = spec["wave"]
    t = np.geomspace(1000, 15000, 200)
    lu = (0.860117757 + 1.54118254e-4 * t + 1.28641212e-7 * t**2) / (1 + 8.42420235e-4 * t + 7.08145163e-7 * t**2)
    lv = (0.317398726 + 4.22806245e-5 * t + 4.20481691e-8 * t**2) / (1 - 2.89741816e-5 * t + 1.61456053e-7 * t**2)
    den = 2 * lu - 8 * lv + 4
    fig = plt.figure(figsize=(21, 17), facecolor="white")
    grid = fig.add_gridspec(4, 3, hspace=0.42, wspace=0.14, left=0.03, right=0.99, top=0.93, bottom=0.05)
    m = (w >= 400) & (w <= 950)
    for n, r in enumerate(rows.itertuples()):
        sub = grid[n // 3, n % 3].subgridspec(2, 2, width_ratios=[3.4, 1], hspace=0.42, wspace=0.16)
        ax = fig.add_subplot(sub[:, 0])
        i = spec["row"][r.source_id]
        f, e = spec["flux"][i], spec["err"][i]
        norm = np.nanmedian(f[(w > 500) & (w < 700)])
        bb = w**-5 / np.expm1(1.438777e7 / (w * r.bb_teff))
        if r.deficit_score > 0:
            half = r.deficit_width_nm / 2
            ax.axvspan(r.deficit_centre_nm - half, r.deficit_centre_nm + half, color=ORANGE, alpha=0.18, lw=0)
        ax.fill_between(w, (f - e) / norm, (f + e) / norm, color=BLUE, alpha=0.25, lw=0)
        ax.plot(w, f / norm, color=BLUE, lw=1.6)
        ax.plot(w, r.bb_scale * bb / bb[m].max() / norm, color=MUTED, lw=1.2, ls="--")
        inside = f[m] / norm
        ax.set_ylim(min(0, np.nanpercentile(inside, 1)) - 0.1, np.nanpercentile(inside, 99.5) * 1.2)
        ax.set_xlim(340, 1015)
        ax.tick_params(labelsize=8)
        ax.set_xlabel("wavelength (nm)", fontsize=8)
        tag = f"{r.deficit_tag if isinstance(r.deficit_tag, str) else 'narrow'} dip {r.deficit_width_nm:.0f} nm" if r.deficit_score > 0 else "no dip"
        types = "  ".join(f"{k}: {v}" for k, v in [("spec", r.obrien24 or r.ref_sptype), ("V24", r.vincent24),
                                                    ("GZ23", r.garciazamora23), ("VSX", r.vsx),
                                                    ("SDSS", r.sdss18)] if v)
        ax.set_title(f"{r.review_order}. Gaia DR4 {r.source_id}   G {r.phot_g_mean_mag:.1f}   S/N {r.snr:.0f}\n"
                     f"Duv {r.xp_duv:+.3f}   CCT {r.xp_cct:.0f} K   {tag}   [{r.novelty}]\n"
                     f"{types or 'no published type'}{'   FLAGS: ' + r.flags if r.flags else ''}",
                     fontsize=8.5, loc="left", color=INK)
        c = fig.add_subplot(sub[0, 1])
        c.scatter(bg["xp_x"], bg["xp_y"], s=1, color="0.8", rasterized=True)
        c.plot(3 * lu / den, 2 * lv / den, color=MUTED, lw=1)
        c.scatter([r.xp_x], [r.xp_y], s=45, color=ORANGE, edgecolor="white", zorder=3)
        c.set(xlim=(0.22, 0.52), ylim=(0.22, 0.45))
        c.set_title("CIE x, y", fontsize=8)
        k = fig.add_subplot(sub[1, 1])
        k.scatter(bg["bp_rp"], bg["absolute_g_mag"], s=1, color="0.8", rasterized=True)
        k.scatter([r.bp_rp], [r.absolute_g_mag], s=45, color=ORANGE, edgecolor="white", zorder=3)
        k.set(xlim=(-0.6, 2.5), ylim=(17.5, 10))
        k.set_title(r"$M_G$ vs BP$-$RP", fontsize=8)
        for a in (c, k):
            a.tick_params(labelsize=7)
    fig.suptitle(f"Tier {rows['snr_tier'].iloc[0]} review sheet: XP flux relative to its 500–700 nm median (blue, 1σ band), "
                 "blackbody fit (dashed), strongest dip (shaded)", fontsize=12, y=0.985)
    fig.savefig(path, dpi=80)
    plt.close(fig)


# --- main --------------------------------------------------------------------------------


def main() -> None:
    warnings.filterwarnings("ignore")
    configure_plots()
    paths = analysis_paths(ANALYSIS_ID)
    cache = paths.cache_dir
    df = pd.read_parquet(cache / "features.parquet")
    vol = pd.read_parquet(cache / "volume.parquet", columns=["source_id", "pmra", "pmdec", "ref_epoch"])
    df = df[df["in_volume"] & df["xp_cut"]].merge(vol.drop_duplicates("source_id"), on="source_id", how="left")
    df["line_family"] = df["deficit_tag"].map(FAMILY)
    for col in ("ref_name", "ref_set", "ref_sptype"):
        df[col] = df[col].fillna("")
    z = np.load(cache / "xp_sampled.npz")
    spec = {"wave": z["wave"], "flux": z["flux"], "err": z["flux_error"],
            "row": {int(s): i for i, s in enumerate(z["source_id"])}}
    ok = df[df["hygiene_pass"]].copy()
    bg = ok[ok["snr_tier"] == "A"]
    ok["mag_above_sequence"] = height_above_sequence(ok, bg)
    f = spec["flux"][[spec["row"][int(i)] for i in ok["source_id"]]]
    w = spec["wave"]
    ok["red_ratio"] = (np.nanmedian(f[:, (w >= 850) & (w <= 950)], axis=1)
                       / np.nanmedian(f[:, (w >= 600) & (w <= 700)], axis=1))
    paths.data_dir.mkdir(exist_ok=True)
    pair = (ok["mag_above_sequence"] > ABOVE_SEQUENCE_MAG) & (ok["red_ratio"] > 1) & ok["snr_tier"].isin(["A", "B"])
    ok[pair].sort_values("phot_g_mean_mag")[["source_id", "snr_tier", "ra", "dec", "phot_g_mean_mag", "bp_rp",
        "absolute_g_mag", "mag_above_sequence", "red_ratio", "snr", "xp_duv", "ref_name"]].round(5).to_csv(
        paths.data_dir / "review_wd_mdwarf.csv", index=False)
    ok = ok[~pair]
    print(f"set aside as white dwarf + M dwarf: {int(pair.sum())}", flush=True)

    queue = pd.concat([select(ok[ok["snr_tier"] == t], BUDGET[t], TAG_K[t]) for t in BUDGET], ignore_index=True)
    dt = CAT_EPOCH - queue["ref_epoch"]
    queue["dec16"] = queue["dec"] + queue["pmdec"].fillna(0) * dt / 3.6e6
    queue["ra16"] = queue["ra"] + queue["pmra"].fillna(0) * dt / 3.6e6 / np.cos(np.radians(queue["dec"]))
    with ThreadPoolExecutor(len(CATALOGUES) + 2) as pool:
        near = pool.submit(neighbours, queue, cache)
        sdss = pool.submit(sdss_spectra, queue)
        for key, col in pool.map(catalogue_match, [(k, queue) for k in CATALOGUES]):
            queue[key] = "not checked" if col is None else col
        queue["n_neighbour"] = near.result()
        queue["sdss18"] = sdss.result()
    queue["novelty"] = queue.apply(novelty, axis=1)
    queue["flags"] = [
        ", ".join(name for name, on in [("above sequence", a > ABOVE_SEQUENCE_MAG), ("neighbour < 3\"", n > 0),
                                        ("neighbour not checked", np.isnan(n)), ("CCT off scale", c),
                                        ("M-dwarf-like spectrum", q > 1)] if on)
        for a, n, c, q in zip(queue["mag_above_sequence"], queue["n_neighbour"], queue["cct_clipped"], queue["red_ratio"])]

    rank = {"untyped": 0, "not checked": 0, "known ordinary": 1, "known peculiar": 2}
    has_sdss = ~queue["sdss18"].isin(["", "not checked"])
    queue = (queue.assign(_n=queue["novelty"].map(rank) * 2 + has_sdss)
             .sort_values(["snr_tier", "_n", "anomaly_max"], ascending=[True, True, False])
             .drop(columns="_n").reset_index(drop=True))
    queue["review_order"] = queue.groupby("snr_tier").cumcount() + 1

    out = paths.data_dir / "review_queue.csv"
    queue["verdict"], queue["note"] = "", ""
    if out.is_file():
        old = pd.read_csv(out, dtype={"source_id": "int64", "verdict": str, "note": str}, keep_default_na=False)
        done = old[(old["verdict"] != "") | (old["note"] != "")].set_index("source_id")
        for col in ("verdict", "note"):
            queue[col] = queue["source_id"].map(done[col]).fillna("")
        lost = done[~done.index.isin(queue["source_id"])]
        if len(lost):
            lost.reset_index().to_csv(paths.data_dir / f"review_dropped_{time.strftime('%Y%m%dT%H%M%S')}.csv", index=False)
            print(f"{len(lost)} reviewed stars left the queue; saved to review_dropped_*.csv", flush=True)
    cols = ["snr_tier", "review_order", "source_id", "verdict", "note", "novelty", "picked_as", "flags", "ra", "dec",
            "phot_g_mean_mag", "bp_rp", "absolute_g_mag", "mag_above_sequence", "snr", "xp_cct", "xp_duv",
            "deficit_tag", "deficit_width_nm", "deficit_depth", "deficit_score", "pct_duv", "pct_deficit", "pct_pca",
            "anomaly_max", "ref_name", "ref_sptype", *LOOKUPS, "n_neighbour"]
    queue[cols].round(5).to_csv(out, index=False)
    bad = df[~df["hygiene_pass"] & df["snr_tier"].isin(["A", "B"]) & (df["anomaly_max"] >= 99)]
    bad[["source_id", "snr_tier", "phot_g_mean_mag", "bp_rp", "snr", "xp_duv", "deficit_tag", "anomaly_max",
         "hyg_nmeas", "hyg_fit", "hyg_ruwe", "hyg_ipd", "ref_name"]].to_csv(paths.data_dir / "review_failed_hygiene.csv", index=False)

    paths.img_dir.mkdir(exist_ok=True)
    for stale in paths.img_dir.glob("review_sheet_*.png"):
        stale.unlink()
    for tier, rows in queue.groupby("snr_tier"):
        for page, lo in enumerate(range(0, len(rows), 12), 1):
            draw_sheet(rows.iloc[lo : lo + 12], bg, spec, paths.img_dir / f"review_sheet_{tier}_{page:02d}.png")

    print(queue.groupby(["snr_tier", "novelty"]).size().to_string())
    print("catalogues not checked:", {k: int((queue[k] == "not checked").sum()) for k in LOOKUPS},
          "| neighbours not checked:", int(queue["n_neighbour"].isna().sum()), "| failed hygiene list:", len(bad))
    print("SDSS spectra:", int((~queue["sdss18"].isin(["", "not checked"])).sum()),
          "| V24:", queue["vincent24"].value_counts().to_dict())


if __name__ == "__main__":
    main()
