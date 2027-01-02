#!/usr/bin/env python3
"""Match the candidates to published halo lists -> high_vt_wd_literature.csv.

Downloads each paper's arXiv source into the cache and reads its tables as text.
O'Brien et al. 2024 comes from the cached ``obrien24_tablea1.parquet``.
"""

from __future__ import annotations

import argparse
import gzip
import io
import re
import tarfile
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from gaia_common.paths import analysis_paths

KILIC, TORRES, DONG, IGOSHEV = "1810.03536", "2101.03341", "2007.05153", "2209.09915v2"


def arxiv_source(arxiv_id: str, cache: Path) -> dict[str, str]:
    """Text files of an arXiv e-print, read in memory (nothing is unpacked)."""
    path = cache / f"{arxiv_id}.eprint"
    if not path.is_file():
        cache.mkdir(parents=True, exist_ok=True)
        request = urllib.request.Request(f"https://arxiv.org/e-print/{arxiv_id}",
                                         headers={"User-Agent": "gaia-data-science"})
        with urllib.request.urlopen(request, timeout=120) as response:
            path.write_bytes(response.read())
        time.sleep(3)  # arXiv asks automated clients to go slowly
    data = path.read_bytes()
    try:
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            return {m.name: tar.extractfile(m).read().decode("latin1") for m in tar
                    if m.isfile() and m.name.lower().endswith((".tex", ".dat", ".txt", ".csv"))}
    except tarfile.ReadError:
        return {"main.tex": gzip.decompress(data).decode("latin1")}


def main() -> None:
    cache = analysis_paths("23-03-wd-chromaticity-oddballs").cache_dir
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=cache)
    out_dir = parser.parse_args().out
    refs = cache / "arxiv_sources"

    h = pd.read_csv(out_dir / "high_vt_wd_candidates.csv").set_index("source_id")

    def nearest(ra: float, dec: float, tol_arcsec: float) -> int | None:
        """Candidate within tol of a position quoted at epoch 2015.5 (Gaia DR2)."""
        dt = 2015.5 - 2017.5
        h_ra = h["ra"] + h["pmra"] * dt / 3.6e6 / np.cos(np.radians(h["dec"]))
        h_dec = h["dec"] + h["pmdec"] * dt / 3.6e6
        sep = 3600 * np.hypot((h_ra - ra) * np.cos(np.radians(dec)), h_dec - dec)
        return sep.idxmin() if sep.min() < tol_arcsec else None

    out = pd.DataFrame(index=h.index)
    out["dong"], out["dong_spt"] = "", ""
    for name, text in sorted(arxiv_source(DONG, refs).items()):
        if not re.search(r"tab[2-5].*\.tex$", name):
            continue
        group = re.search(r"set(\w)", name).group(1).upper()
        for line in text.split("\n"):
            line = line.strip()
            if "&" not in line or line.startswith("%"):
                continue
            cells = [c.strip(" \\$") for c in line.split("&")]
            if not re.fullmatch(r"\d{15,}", cells[0]):
                continue
            sid = int(cells[0])
            if sid not in h.index:
                sid = nearest(float(cells[1]), float(cells[2]), 3)
            if sid is not None:
                spt = [c for c in cells if re.fullmatch(r"D[ABCOQZ][A-Z:]{0,3}\d?(\.\d)?", c)]
                out.loc[sid, ["dong", "dong_spt"]] = [group, spt[0] if spt else ""]

    table = arxiv_source(TORRES, refs)["hwlf.tex"]
    spec, photo = table.split(r"\label{t:spec}")[1].split(r"\label{t:photo}")
    out["torres"] = h.index.isin([int(x) for x in re.findall(r"^\s*(\d{15,})\s*&", photo, re.M)])
    out["torres_spt"] = ""
    for m in re.finditer(r"^\s*(\d{15,})\s*&([^&]*)&([^&]*)&([^&]*)&([^&]*)&", spec, re.M):
        if int(m[1]) in h.index:
            out.loc[int(m[1]), "torres_spt"] = m[5].strip()

    kilic = arxiv_source(KILIC, refs)
    names = set(re.findall(r"J(\d{6}\.\d\d[+-]\d{6}\.\d)", kilic["ms.tex"] + kilic["tab2.tex"]))
    out["kilic"] = False
    for nm in names:
        ra = 15 * (int(nm[:2]) + int(nm[2:4]) / 60 + float(nm[4:9]) / 3600)
        sign = -1 if nm[9] == "-" else 1
        dec = sign * (int(nm[10:12]) + int(nm[12:14]) / 60 + float(nm[14:]) / 3600)
        sid = nearest(ra, dec, 8)
        if sid is not None:
            out.loc[sid, "kilic"] = True

    obrien = pd.read_parquet(cache / "obrien24_tablea1.parquet")
    obrien_id = pd.to_numeric(obrien["GaiaDR3"], errors="coerce")
    out["obrien_spt"] = ["".join(obrien["SpType"][obrien_id == i].astype(str)) for i in h.index]

    # Igoshev et al. 2023: source_id in any uncommented table row.
    rows = [row for text in arxiv_source(IGOSHEV, refs).values() for line in text.split("\n")
            for row in line.split("\\\\") if not row.lstrip().startswith("%")]
    joined = "\n".join(rows)
    out["igoshev"] = [str(i) in joined for i in h.index]
    out["any_halo"] = (out["dong"] != "") | out["torres"] | out["kilic"] | out["igoshev"]

    keep = h[["vt", "d", "bp_rp", "parallax_over_error", "dec"]]
    pd.concat([keep, out], axis=1).to_csv(out_dir / "high_vt_wd_literature.csv")
    print({c: int(out[c].sum()) for c in ("kilic", "torres", "igoshev", "any_halo")},
          "dong", int((out["dong"] != "").sum()))


if __name__ == "__main__":
    main()
