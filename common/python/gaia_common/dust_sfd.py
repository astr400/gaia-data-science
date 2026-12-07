"""SFD E(B-V) queries for exploration (local FITS under cache)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from numpy.typing import ArrayLike

from gaia_common.paths import cache_root


def sfd_data_dir() -> Path:
    """Directory containing ``sfd/SFD_dust_4096_{ngp,sgp}.fits``."""
    root = cache_root() / "dustmaps"
    if not (root / "sfd").is_dir():
        alt = Path.home() / ".cache" / "gaia-data-science" / "dustmaps"
        if (alt / "sfd").is_dir():
            return alt
    return root


def configure_dustmaps(data_dir: Path | None = None) -> Path:
    """Point ``dustmaps`` at the local SFD tree; return the data dir used."""
    from dustmaps.config import config

    path = Path(data_dir) if data_dir is not None else sfd_data_dir()
    path.mkdir(parents=True, exist_ok=True)
    config["data_dir"] = str(path)
    return path


def ebv_sfd(l_deg: ArrayLike, b_deg: ArrayLike) -> np.ndarray:
    r"""Schlegel et al. $E(B-V)$ at Galactic $(\ell,b)$ in degrees."""
    from astropy.coordinates import SkyCoord
    import astropy.units as u
    from dustmaps.sfd import SFDQuery

    configure_dustmaps()
    l = np.asarray(l_deg, dtype=float)
    b = np.asarray(b_deg, dtype=float)
    coords = SkyCoord(l=l * u.deg, b=b * u.deg, frame="galactic")
    return np.asarray(SFDQuery()(coords), dtype=float)
