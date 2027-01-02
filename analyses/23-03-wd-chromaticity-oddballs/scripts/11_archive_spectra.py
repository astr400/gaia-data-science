#!/usr/bin/env python3
"""Look for existing spectra of the four stars in ``10_expert_summary.py``.

Sends public Gaia positions to SIMBAD, ESO, SDSS, DESI (Astro Data Lab) and LAMOST.
Each archive is also asked for spectra within 1 degree, so that "none here" can be
told apart from "field not observed". A failed request is "not checked", never "none".

Writes ``data/archive_spectra.csv``. Also downloads the public X-Shooter blue and
visible spectra of A1 (ESO programme 114.272S.001) into the cache.
"""

from __future__ import annotations

import io
import time
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd

from gaia_common.paths import analysis_paths

STARS = [6852872246369917056, 568089105130012800, 503422703132016384, 3534053469454724224]
CONTROL = (150.1, 2.2)  # COSMOS field: every spectroscopic archive here has data
RADIUS = 15.0 / 3600.0  # deg; covers proper motion between surveys and Gaia epoch 2017.5


def fetch(url: str, data: dict | None = None) -> str:
    body = urllib.parse.urlencode(data).encode() if data else None
    request = urllib.request.Request(url, data=body, headers={"User-Agent": "gaia-data-science"})
    last = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                return response.read().decode("utf-8", "replace")
        except Exception as exc:  # network: retry, then report as not checked
            last = exc
            time.sleep(10)
    raise RuntimeError(str(last))


def tap(url: str, query: str) -> pd.DataFrame:
    text = fetch(url, dict(REQUEST="doQuery", LANG="ADQL", FORMAT="csv", QUERY=query))
    if text.lstrip().startswith("<"):
        raise RuntimeError("TAP error: " + text[text.find("QUERY_STATUS") :][:160])
    return pd.read_csv(io.StringIO(text))


def box(ra: float, dec: float, radius: float, ra_col: str, dec_col: str) -> str:
    half_ra = radius / np.cos(np.radians(dec))
    return (f"{ra_col} BETWEEN {ra - half_ra:.5f} AND {ra + half_ra:.5f} "
            f"AND {dec_col} BETWEEN {dec - radius:.5f} AND {dec + radius:.5f}")


def eso(ra, dec, radius):
    t = tap("https://archive.eso.org/tap_obs/sync",
            "SELECT TOP 50 instrument_name, proposal_id, dp_id, t_min, em_min, em_max, snr, target_name "
            f"FROM ivoa.ObsCore WHERE dataproduct_type='spectrum' AND {box(ra, dec, radius, 's_ra', 's_dec')}")
    return len(t), "; ".join(f"{r.instrument_name} {r.proposal_id} {r.dp_id}" for r in t.itertuples())


def desi(ra, dec, radius):
    t = tap("https://datalab.noirlab.edu/tap/sync",
            "SELECT TOP 20 targetid, spectype FROM desi_dr1.zpix WHERE "
            f"{box(ra, dec, radius, 'mean_fiber_ra', 'mean_fiber_dec')}")
    return len(t), "; ".join(f"{r.targetid} {r.spectype}" for r in t.itertuples())


def sdss(ra, dec, radius):
    query = f"SELECT TOP 20 specObjID, class FROM SpecObj WHERE {box(ra, dec, radius, 'ra', 'dec')}"
    text = fetch("https://skyserver.sdss.org/dr18/SkyServerWS/SearchTools/SqlSearch?"
                 + urllib.parse.urlencode(dict(cmd=query, format="csv")))
    if not text.startswith("#Table1"):
        raise RuntimeError("unexpected reply")
    rows = [line for line in text.splitlines()[2:] if line and line != "No objects have been found"]
    return len(rows), "; ".join(rows)


def lamost(ra, dec, radius):
    text = fetch(f"https://www.lamost.org/dr9/v2.0/voservice/conesearch?ra={ra}&dec={dec}&sr={radius}")
    if 'value="OK"' not in text:
        raise RuntimeError("no OK status")
    return text.count("<TR>"), ""


XSHOOTER_A1 = ("053", "057", "074", "078")  # UVB and VIS arms, two exposures each


def download_xshooter(cache) -> None:
    folder = cache / "eso_A1"
    folder.mkdir(parents=True, exist_ok=True)
    for tag in XSHOOTER_A1:
        path = folder / f"ADP_{tag}.fits"
        if not path.is_file():
            url = f"https://dataportal.eso.org/dataPortal/file/ADP.2024-10-10T08:04:19.{tag}"
            request = urllib.request.Request(url, headers={"User-Agent": "gaia-data-science"})
            with urllib.request.urlopen(request, timeout=300) as response:
                path.write_bytes(response.read())


ARCHIVES = {"ESO": eso, "DESI DR1": desi, "SDSS DR18": sdss, "LAMOST DR9": lamost}


def simbad(source_id: int) -> str:
    script = ('format object "@@%MAIN_ID|%SP(S)|%BIBCODELIST"\n' f"query id Gaia DR3 {source_id}")
    text = fetch("https://simbad.harvard.edu/simbad/sim-script", dict(script=script))
    data = text.split("::data::", 1)[-1]  # the reply echoes the script before the data
    if "::data::" not in text or "@@" not in data:
        return "not found"
    return " ".join(data.split("@@", 1)[1].split())


def main() -> None:
    paths = analysis_paths("23-03-wd-chromaticity-oddballs", ensure_cache=True)
    queue = pd.read_csv(paths.data_dir / "review_queue.csv").set_index("source_id")
    rows = []
    for name, search in ARCHIVES.items():
        try:
            n = search(*CONTROL, 0.3)[0]
        except RuntimeError as exc:
            n = 0
            print(name, "control failed:", exc)
        rows.append(dict(archive=name, status="control", n_here=n, detail="0.3 deg around the control position"))
        if n == 0:
            print("WARNING: empty control for", name, "- its results below mean nothing")
    for sid in STARS:
        ra, dec = queue.loc[sid, ["ra", "dec"]]
        for name, search in ARCHIVES.items():
            row = dict(source_id=sid, archive=name)
            try:
                row["n_here"], row["detail"] = search(ra, dec, RADIUS)
                row["n_within_1deg"] = search(ra, dec, 1.0)[0]  # capped at the query's TOP
                row["status"] = "checked"
            except RuntimeError as exc:
                row["status"], row["detail"] = "not checked", str(exc)[:200]
            rows.append(row)
        try:
            rows.append(dict(source_id=sid, archive="SIMBAD", status="checked", detail=simbad(sid)))
        except RuntimeError as exc:
            rows.append(dict(source_id=sid, archive="SIMBAD", status="not checked", detail=str(exc)[:200]))
    download_xshooter(paths.cache_dir)
    out = pd.DataFrame(rows)
    out.to_csv(paths.data_dir / "archive_spectra.csv", index=False)
    print(out.assign(detail=out["detail"].str[:600]).to_string(index=False))


if __name__ == "__main__":
    main()
