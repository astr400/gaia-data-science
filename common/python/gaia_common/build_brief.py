"""Compile the Gaia findings brief (``writeups/brief/main.tex``) to PDF."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from gaia_common.paths import course_brief_dir, course_figures_dir, repo_root
from gaia_common.tex_build import compile_latex

# Hero figures required from handbook/figures/ (gathered by build-handbook).
_HERO_FIGURES = (
    "poc_cmd_density.png",
    "ruwe_overlay.png",
    "extinction_plane_vs_pole.png",
    "gspspec_mh_compare.png",
    "nsscensus_ruwe.png",
)


def _require_hero_figures(root: Path) -> None:
    figures = course_figures_dir(root)
    missing = [name for name in _HERO_FIGURES if not (figures / name).is_file()]
    if missing:
        listed = ", ".join(missing)
        raise FileNotFoundError(
            f"Missing handbook figures under {figures}: {listed}. "
            "Run `uv run build-handbook` (or at least the figure gather step) first."
        )


def build_brief(*, clean: bool = False) -> Path:
    root = repo_root()
    brief = course_brief_dir(root)
    _require_hero_figures(root)
    return compile_latex(brief, clean=clean, root=root)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build the Gaia findings brief PDF at writeups/brief/main.pdf"
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Remove LaTeX auxiliary files before compiling",
    )
    args = parser.parse_args(argv)
    try:
        build_brief(clean=args.clean)
    except (FileNotFoundError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
