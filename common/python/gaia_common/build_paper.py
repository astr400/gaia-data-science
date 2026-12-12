"""Compile the research paper (``writeups/paper/main.tex``) to PDF."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from gaia_common.paths import course_paper_dir, repo_root
from gaia_common.tex_build import compile_latex


def build_paper(*, clean: bool = False) -> Path:
    root = repo_root()
    paper = course_paper_dir(root)
    return compile_latex(paper, clean=clean, root=root)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build the research paper PDF at writeups/paper/main.pdf"
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Remove LaTeX auxiliary files before compiling",
    )
    args = parser.parse_args(argv)
    try:
        build_paper(clean=args.clean)
    except (FileNotFoundError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
