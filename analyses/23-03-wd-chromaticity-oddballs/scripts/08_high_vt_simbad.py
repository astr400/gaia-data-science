#!/usr/bin/env python3
"""Look the candidates up in SIMBAD -> high_vt_wd_simbad.csv.

Sends public Gaia source IDs and positions to SIMBAD (Harvard mirror). SIMBAD
changes over time, so a later run need not match an earlier one.
"""

from __future__ import annotations

import argparse
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from gaia_common.paths import analysis_paths

URL = "https://simbad.harvard.edu/simbad/sim-script"
FMT = ('format object "@@%MAIN_ID|%OTYPE(S)|%SP(S)|%RV(V;Q)|%IDLIST(Gaia DR3)'
       '|%COO(d;A D;ICRS;2000)|%BIBCODELIST"')


def run(script: str) -> str:
    request = urllib.request.Request(URL, data=urllib.parse.urlencode({"script": script}).encode(),
                                     headers={"User-Agent": "gaia-data-science"})
    with urllib.request.urlopen(request, timeout=300) as response:
        text = response.read().decode("utf-8", "replace")
    return text.split("::data::", 1)[1] if "::data::" in text else ""


def main() -> None:
    cache = analysis_paths("23-03-wd-chromaticity-oddballs").cache_dir
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=cache)
    out = parser.parse_args().out

    h = pd.read_csv(out / "high_vt_wd_candidates.csv")
    dt = 2000 - 2017.5
    ra = h["ra"] + h["pmra"] * dt / 3.6e6 / np.cos(np.radians(h["dec"]))
    dec = h["dec"] + h["pmdec"] * dt / 3.6e6
    rows = []
    for sid, a, d in zip(h["source_id"], ra, dec):
        data, how = run(f"{FMT}\nquery id Gaia DR3 {sid}"), "id"
        if "@@" not in data:
            data = run(f"{FMT}\nquery coo {a:.6f} {d:+.6f} radius=5s frame=ICRS epoch=J2000 equi=2000")
            how = "position"
        records = data.split("@@")[1:]
        if not records:
            print("no match", sid)
            continue
        f = [x.strip() for x in records[0].split("|")]
        rows.append(dict(source_id=sid, how=how, main_id=f[0], otype=f[1], sp=f[2], rv=f[3],
                         gaia=f[4], coo=f[5], bib=" ".join(f[6].split())))
    if not rows:
        raise SystemExit("SIMBAD returned nothing; not writing")
    pd.DataFrame(rows).to_csv(out / "high_vt_wd_simbad.csv", index=False)
    print(f"{len(rows)} of {len(h)} matched")


if __name__ == "__main__":
    main()
