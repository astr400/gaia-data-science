"""Compile the Gaia Data Analysis Handbook (``writeups/handbook/main.tex``) to PDF."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from gaia_common.paths import course_handbook_dir, repo_root
from gaia_common.tex_build import compile_latex

# Figure exporters under analyses/*/scripts/ that feed the handbook.
_EXPORTER_GLOB = "[0-9][0-9]_*.py"
# Analyses whose exporters regenerate figures gathered into handbook/figures/.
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
    "24-01-mdwarf-gap",
    "24-03-halo-sequences",
)

# Promoted exploration modules: run scripts/explore_figures.py before gather.
_EXPLORE_FIGURE_ANALYSES = (
    "20-01-field-evolutionary-ridges",
    "20-03-wd-cooling-structure",
    "20-05-unseen-compact-companions",
    "21-02-abl-pulsator-pl",
    "21-03-5d-membership-bridge",
    "21-04-moving-groups-readiness",
    "21-05-design-weighted-densities",
)


def _run(cmd: list[str], cwd: Path, env: dict[str, str]) -> None:
    print("+", " ".join(cmd), f"(cwd={cwd})")
    subprocess.run(cmd, cwd=cwd, check=True, env=env)


def run_figure_exporters() -> None:
    """Run analysis figure exporters, then gather into ``writeups/handbook/figures/``."""
    root = repo_root()
    env = os.environ.copy()
    for analysis_id in _FIGURE_ANALYSES:
        scripts_dir = root / "analyses" / analysis_id / "scripts"
        if not scripts_dir.is_dir():
            continue
        for script in sorted(scripts_dir.glob(_EXPORTER_GLOB)):
            _run([sys.executable, str(script)], cwd=root, env=env)

    for analysis_id in _EXPLORE_FIGURE_ANALYSES:
        script = root / "analyses" / analysis_id / "scripts" / "explore_figures.py"
        if script.is_file():
            _run([sys.executable, str(script)], cwd=root, env=env)

    gather = course_handbook_dir(root) / "scripts" / "01_gather_figures.py"
    if gather.is_file():
        _run([sys.executable, str(gather)], cwd=root, env=env)


def build_writeup(*, clean: bool = False, skip_exporters: bool = False) -> Path:
    """Build the handbook PDF (``build-handbook`` / deprecated ``build-writeup``)."""
    root = repo_root()
    handbook = course_handbook_dir(root)
    if not skip_exporters:
        run_figure_exporters()
    return compile_latex(handbook, clean=clean, root=root)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Build the Gaia Data Analysis Handbook PDF at writeups/handbook/main.pdf"
        )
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
            "Note: build-handbook no longer takes an analysis id; "
            "building the Gaia Data Analysis Handbook at writeups/handbook/main.pdf",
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
