"""Compile the Gaia Data Analysis Handbook (``writeup/main.tex``) to PDF."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from gaia_common.paths import course_writeup_dir, repo_root

# Figure exporters under analyses/*/scripts/ that feed the handbook.
_EXPORTER_GLOB = "[0-9][0-9]_*.py"
# Analyses whose exporters regenerate figures gathered into writeup/figures/.
_FIGURE_ANALYSES = (
    "01-poc-hr-diagram",
    "02-02-cmd-selection-bias",
    "03-volume-limited-cmd",
    "04-cmd-population-clusters",
    "05-ruwe-binary-cmd",
    "06-extinction-sightlines",
    "07-open-cluster-cmd",
    "08-01-local-wd-sequence",
    "08-02-moving-groups-kinematics",
    "08-03-young-association-cmd",
    "09-01-pulsators-cmd",
    "09-02-nss-orbits-cmd",
    "10-01-extinction-corrected-cmd",
    "11-01-ap-xp-teaser",
    "12-01-ap-rvs-gspspec",
    "13-01-ap-chem-abundances",
    "14-01-tge-vs-stellar-extinction",
    "15-01-variability-census",
    "16-01-nss-solution-census",
    "17-01-ap-chem-multi-element",
)


def _run(cmd: list[str], cwd: Path, env: dict[str, str]) -> None:
    print("+", " ".join(cmd), f"(cwd={cwd})")
    subprocess.run(cmd, cwd=cwd, check=True, env=env)


def run_figure_exporters() -> None:
    """Run analysis figure exporters, then gather into ``writeup/figures/``."""
    root = repo_root()
    env = os.environ.copy()
    for analysis_id in _FIGURE_ANALYSES:
        scripts_dir = root / "analyses" / analysis_id / "scripts"
        if not scripts_dir.is_dir():
            continue
        for script in sorted(scripts_dir.glob(_EXPORTER_GLOB)):
            _run([sys.executable, str(script)], cwd=root, env=env)

    gather = root / "writeup" / "scripts" / "01_gather_figures.py"
    if gather.is_file():
        _run([sys.executable, str(gather)], cwd=root, env=env)


def build_writeup(*, clean: bool = False, skip_exporters: bool = False) -> Path:
    root = repo_root()
    writeup = course_writeup_dir(root)
    main_tex = writeup / "main.tex"
    if not main_tex.is_file():
        raise FileNotFoundError(f"No writeup/main.tex at {main_tex}")

    env = os.environ.copy()
    env["TEXINPUTS"] = f"{root / 'common' / 'tex'}:{env.get('TEXINPUTS', '')}"

    if clean:
        for pattern in (
            "*.aux",
            "*.log",
            "*.out",
            "*.toc",
            "*.fls",
            "*.fdb_latexmk",
            "*.synctex.gz",
        ):
            for leftover in writeup.glob(pattern):
                leftover.unlink()

    if not skip_exporters:
        run_figure_exporters()

    latexmk = shutil.which("latexmk")
    if latexmk:
        _run(
            [
                latexmk,
                "-pdf",
                "-interaction=nonstopmode",
                "-halt-on-error",
                "main.tex",
            ],
            cwd=writeup,
            env=env,
        )
    else:
        pdflatex = shutil.which("pdflatex")
        if not pdflatex:
            raise FileNotFoundError(
                "Neither latexmk nor pdflatex is on PATH. "
                "Install TeX Live (e.g. sudo apt install texlive-latex-extra "
                "texlive-fonts-extra latexmk)."
            )
        cmd = [
            pdflatex,
            "-interaction=nonstopmode",
            "-halt-on-error",
            "main.tex",
        ]
        _run(cmd, cwd=writeup, env=env)
        _run(cmd, cwd=writeup, env=env)

    pdf = writeup / "main.pdf"
    if not pdf.is_file():
        raise RuntimeError(f"Expected PDF was not produced: {pdf}")
    print(f"Wrote {pdf}")
    return pdf


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build the Gaia Data Analysis Handbook PDF at writeup/main.pdf"
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Remove LaTeX auxiliary files before compiling",
    )
    parser.add_argument(
        "--skip-exporters",
        action="store_true",
        help="Skip figure exporters / gather (TeX-only rebuild)",
    )
    # Accept and ignore legacy analysis_id positional for one release.
    parser.add_argument(
        "legacy_analysis_id",
        nargs="?",
        default=None,
        help=argparse.SUPPRESS,
    )
    args = parser.parse_args(argv)
    if args.legacy_analysis_id:
        print(
            "Note: build-writeup no longer takes an analysis id; "
            "building the Gaia Data Analysis Handbook at writeup/main.pdf",
            file=sys.stderr,
        )
    try:
        build_writeup(clean=args.clean, skip_exporters=args.skip_exporters)
    except (FileNotFoundError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
