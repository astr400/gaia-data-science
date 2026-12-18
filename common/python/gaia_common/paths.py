"""Locate the repo root, external cache root, and per-analysis directories."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ANALYSES_DIRNAME = "analyses"
WRITEUPS_DIRNAME = "writeups"
HANDBOOK_DIRNAME = "handbook"
BRIEF_DIRNAME = "brief"
PAPER_DIRNAME = "paper"
EXPORTS_DIRNAME = "exports"
VIDEO_STILLS_DIRNAME = "video_stills"
DEFAULT_CACHE_ROOT = Path.home() / ".cache" / "gaia-data-science"
CACHE_ROOT_ENV = "GAIA_DS_CACHE_ROOT"


@dataclass(frozen=True)
class AnalysisPaths:
    """Path bundle for one analysis under ``analyses/``.

    Bulk samples live under ``cache_dir`` (external ``ml_cache``). The in-repo
    ``data_dir`` stays thin (``.gitkeep`` only). Exploration notebooks live in
    ``notebooks_dir``. Figures for the handbook go under ``img_dir``; the
    handbook LaTeX product lives at ``writeups/handbook/`` (see
    ``course_handbook_dir``); the companion findings brief is
    ``writeups/brief/``; the research paper is ``writeups/paper/``.
    """

    repo_root: Path
    analysis_id: str
    analysis_root: Path
    data_dir: Path
    cache_dir: Path
    img_dir: Path
    notebooks_dir: Path
    scripts_dir: Path

    @property
    def notebook_path(self) -> Path:
        """Preferred notebook path (``notebooks/<id>.ipynb``)."""
        return self.notebooks_dir / f"{self.analysis_id}.ipynb"

    @property
    def plan_path(self) -> Path:
        return self.analysis_root / "plan.md"

    @property
    def chunks_dir(self) -> Path:
        return self.cache_dir / "chunks"

    @property
    def sample_parquet_path(self) -> Path:
        return self.cache_dir / "gaia_source_sample.parquet"

    @property
    def manifest_path(self) -> Path:
        return self.cache_dir / "manifest.json"

    @property
    def writeup_figures_dir(self) -> Path:
        """Deprecated alias: analysis figure exports go to ``img_dir``."""
        return self.img_dir


def writeups_dir(root: Path | None = None) -> Path:
    """Parent directory for handbook, brief, and paper TeX products."""
    base = root if root is not None else repo_root()
    return base / WRITEUPS_DIRNAME


def course_handbook_dir(root: Path | None = None) -> Path:
    """Gaia Data Analysis Handbook TeX directory (``writeups/handbook/``)."""
    return writeups_dir(root) / HANDBOOK_DIRNAME


def course_writeup_dir(root: Path | None = None) -> Path:
    """Deprecated alias for ``course_handbook_dir``."""
    return course_handbook_dir(root)


def course_brief_dir(root: Path | None = None) -> Path:
    """Findings-brief TeX directory (``writeups/brief/``)."""
    return writeups_dir(root) / BRIEF_DIRNAME


def course_paper_dir(root: Path | None = None) -> Path:
    """Research-paper TeX directory (``writeups/paper/``)."""
    return writeups_dir(root) / PAPER_DIRNAME


def course_figures_dir(root: Path | None = None) -> Path:
    return course_handbook_dir(root) / "figures"


def video_stills_dir(root: Path | None = None) -> Path:
    """Educational video stills export root (``exports/video_stills/``)."""
    base = root if root is not None else repo_root()
    return base / EXPORTS_DIRNAME / VIDEO_STILLS_DIRNAME


def cache_root() -> Path:
    """External bulk-cache root (override with ``GAIA_DS_CACHE_ROOT``)."""
    override = os.environ.get(CACHE_ROOT_ENV)
    if override:
        return Path(override).expanduser().resolve()
    return DEFAULT_CACHE_ROOT


def _path_hints(namespace: dict | None = None) -> list[Path]:
    hints: list[Path] = []
    ns = namespace or {}
    for key in ("__vsc_ipynb_file__", "__session__"):
        value = ns.get(key)
        if value:
            hints.append(Path(value).resolve())
    hints.append(Path.cwd().resolve())
    return hints


def _is_repo_root(candidate: Path) -> bool:
    return (candidate / "pyproject.toml").is_file() and (candidate / "common").is_dir()


def repo_root(namespace: dict | None = None) -> Path:
    """Return the uv root (directory that contains pyproject.toml and common/)."""
    for hint in _path_hints(namespace):
        start = hint.parent if hint.suffix == ".ipynb" else hint
        for candidate in [start, *start.parents]:
            if _is_repo_root(candidate):
                return candidate
    raise FileNotFoundError("Could not locate repo root (missing pyproject.toml + common/).")


def list_analysis_ids(root: Path | None = None) -> list[str]:
    base = root if root is not None else repo_root()
    analyses = base / ANALYSES_DIRNAME
    if not analyses.is_dir():
        return []
    return sorted(p.name for p in analyses.iterdir() if p.is_dir())


def available_analyses_message(root: Path | None = None) -> str:
    base = root if root is not None else repo_root()
    ids = list_analysis_ids(base)
    if not ids:
        return f"No analysis directories under {base / ANALYSES_DIRNAME}."
    return "Available analyses: " + ", ".join(ids) + "."


def infer_analysis_id(namespace: dict | None = None) -> str | None:
    root = repo_root(namespace)
    analysis_dirs = list_analysis_ids(root)
    analyses = root / ANALYSES_DIRNAME
    for hint in _path_hints(namespace):
        start = hint.parent if hint.suffix == ".ipynb" else hint
        for candidate in [start, *start.parents]:
            if candidate.parent == analyses:
                return candidate.name
            if candidate.name in analysis_dirs and (analyses / candidate.name).is_dir():
                return candidate.name
    if len(analysis_dirs) == 1:
        return analysis_dirs[0]
    return None


def _require_dirs(paths: AnalysisPaths, require: tuple[str, ...]) -> None:
    for name in require:
        directory = getattr(paths, f"{name}_dir")
        if not directory.is_dir():
            raise FileNotFoundError(f"Expected project directory is missing: {directory}")


def analysis_paths(
    analysis_id: str | None = None,
    *,
    namespace: dict | None = None,
    require: tuple[str, ...] = ("data",),
    ensure_cache: bool = False,
) -> AnalysisPaths:
    """Resolve paths for one analysis under ``analyses/``.

    Notebooks should pass ``namespace=globals()``.
    Set ``ensure_cache=True`` to create ``cache_dir`` (and ``chunks/``) if missing.
    """
    root = repo_root(namespace)
    resolved_id = analysis_id or infer_analysis_id(namespace)
    if not resolved_id:
        raise FileNotFoundError(
            "Could not infer analysis directory. Pass analysis_id explicitly. "
            + available_analyses_message(root)
        )

    analysis_root = root / ANALYSES_DIRNAME / resolved_id
    if not analysis_root.is_dir():
        raise FileNotFoundError(
            f"Analysis directory missing: {analysis_root}. "
            + available_analyses_message(root)
        )

    cache_dir = cache_root() / resolved_id
    if ensure_cache:
        (cache_dir / "chunks").mkdir(parents=True, exist_ok=True)

    paths = AnalysisPaths(
        repo_root=root,
        analysis_id=resolved_id,
        analysis_root=analysis_root,
        data_dir=analysis_root / "data",
        cache_dir=cache_dir,
        img_dir=analysis_root / "img",
        notebooks_dir=analysis_root / "notebooks",
        scripts_dir=analysis_root / "scripts",
    )
    _require_dirs(paths, require)
    return paths
