"""Gaia ESA Archive TAP access via ``requests`` (CSV results)."""

from __future__ import annotations

import io
import time
from xml.etree import ElementTree as ET

import pandas as pd
import requests
from requests.exceptions import ChunkedEncodingError, ConnectionError, Timeout

TAP_BASE = "https://gea.esac.esa.int/tap-server/tap"
TAP_SYNC = f"{TAP_BASE}/sync"
TAP_ASYNC = f"{TAP_BASE}/async"
_UWS = {"uws": "http://www.ivoa.net/xml/UWS/v1.0"}

# Transient client/server drops while polling; do not restart the UWS job.
_TRANSIENT = (ConnectionError, ChunkedEncodingError, Timeout)


def _session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": "gaia-data-science/0.1 (requests TAP)"})
    return session


def run_adql_sync(
    query: str,
    *,
    session: requests.Session | None = None,
    timeout_s: float = 60.0,
) -> pd.DataFrame:
    """Synchronous TAP query; returns a DataFrame (CSV)."""
    sess = session or _session()
    response = sess.post(
        TAP_SYNC,
        data={
            "REQUEST": "doQuery",
            "LANG": "ADQL",
            "FORMAT": "csv",
            "QUERY": query,
        },
        timeout=timeout_s,
    )
    response.raise_for_status()
    text = response.text
    if text.lstrip().startswith("<?xml") or "<VOTABLE" in text[:200]:
        raise RuntimeError(f"TAP sync returned XML/error instead of CSV:\n{text[:500]}")
    return pd.read_csv(io.StringIO(text))


def _job_phase(job_xml: str) -> str:
    root = ET.fromstring(job_xml)
    phase = root.findtext("uws:phase", default="", namespaces=_UWS)
    if not phase:
        phase_el = root.find("{http://www.ivoa.net/xml/UWS/v1.0}phase")
        phase = phase_el.text if phase_el is not None and phase_el.text else ""
    return phase.strip().upper()


def _get_with_reconnect(
    sess: requests.Session,
    url: str,
    *,
    timeout_s: float,
    retries: int = 6,
    verbose: bool = False,
    label: str = "GET",
) -> requests.Response:
    """HTTP GET that survives RemoteDisconnected / connection resets."""
    last: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            response = sess.get(url, timeout=timeout_s)
            response.raise_for_status()
            return response
        except _TRANSIENT as exc:  # noqa: BLE001
            last = exc
            wait = min(20, 2 * attempt)
            if verbose:
                print(f"  {label} transient ({exc}); retry {attempt}/{retries} in {wait}s", flush=True)
            time.sleep(wait)
            # Fresh TCP connection after a drop.
            sess.close()
    assert last is not None
    raise last


def run_adql_async(
    query: str,
    *,
    session: requests.Session | None = None,
    poll_s: float = 3.0,
    timeout_s: float = 180.0,
    verbose: bool = True,
) -> pd.DataFrame:
    """Asynchronous TAP query with UWS polling; returns CSV DataFrame."""
    sess = session or _session()
    create = sess.post(
        TAP_ASYNC,
        data={
            "REQUEST": "doQuery",
            "LANG": "ADQL",
            "FORMAT": "csv",
            "PHASE": "RUN",
            "QUERY": query,
        },
        timeout=60.0,
        allow_redirects=False,
    )
    job_url = create.headers.get("Location")
    if not job_url:
        create.raise_for_status()
        raise RuntimeError(f"No Location header from TAP async create: {create.status_code}")

    if verbose:
        print(f"TAP job: {job_url}", flush=True)

    deadline = time.monotonic() + timeout_s
    phase = "QUEUED"
    while time.monotonic() < deadline:
        status = _get_with_reconnect(
            sess, job_url, timeout_s=60.0, verbose=verbose, label="poll"
        )
        phase = _job_phase(status.text)
        if verbose:
            print(f"  phase={phase}", flush=True)
        if phase in {"COMPLETED", "ERROR", "ABORTED"}:
            break
        time.sleep(poll_s)
    else:
        raise TimeoutError(f"TAP job timed out in phase={phase}: {job_url}")

    if phase != "COMPLETED":
        raise RuntimeError(f"TAP job ended in phase={phase}: {job_url}")

    results = _get_with_reconnect(
        sess,
        f"{job_url}/results/result",
        timeout_s=180.0,
        verbose=verbose,
        label="results",
    )
    text = results.text
    if text.lstrip().startswith("<?xml") and "<VOTABLE" in text[:300]:
        raise RuntimeError(f"Expected CSV from TAP; got VOTable/XML:\n{text[:400]}")
    return pd.read_csv(io.StringIO(text))


def run_adql(
    query: str,
    *,
    prefer_sync: bool = False,
    verbose: bool = True,
    retries: int = 4,
) -> pd.DataFrame:
    """Run ADQL via ``requests``. Default to async (sync often stalls on DR4)."""
    sess = _session()
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            if prefer_sync:
                try:
                    if verbose:
                        print(f"TAP sync attempt {attempt}/{retries} …", flush=True)
                    return run_adql_sync(query, session=sess, timeout_s=45.0)
                except Exception as sync_exc:  # noqa: BLE001
                    if verbose:
                        print(f"  sync failed ({sync_exc}); trying async …", flush=True)
            if verbose:
                print(f"TAP async attempt {attempt}/{retries} …", flush=True)
            return run_adql_async(query, session=sess, verbose=verbose, timeout_s=180.0)
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            wait = min(30, 4 * attempt)
            if verbose:
                print(f"TAP attempt {attempt}/{retries} failed: {exc}", flush=True)
                print(f"  sleeping {wait}s …", flush=True)
            if attempt < retries:
                time.sleep(wait)
                sess.close()
                sess = _session()
    assert last_error is not None
    raise last_error
