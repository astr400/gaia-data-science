"""Shared LaTeX compile helper for handbook and findings-brief PDFs."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from gaia_common.paths import repo_root

_AUX_PATTERNS = (
    "*.aux",
    "*.log",
    "*.out",
    "*.toc",
    "*.fls",
    "*.fdb_latexmk",
    "*.synctex.gz",
    "*.bbl",
    "*.blg",
)


def _run(cmd: list[str], cwd: Path, env: dict[str, str]) -> None:
    print("+", " ".join(cmd), f"(cwd={cwd})")
    subprocess.run(cmd, cwd=cwd, check=True, env=env)


def clean_latex_aux(tex_dir: Path) -> None:
    """Remove top-level LaTeX auxiliaries in ``tex_dir``."""
    for pattern in _AUX_PATTERNS:
        for leftover in tex_dir.glob(pattern):
            leftover.unlink()


def tex_env(root: Path | None = None) -> dict[str, str]:
    """Environment with ``TEXINPUTS`` pointing at ``common/tex``."""
    base = root if root is not None else repo_root()
    env = os.environ.copy()
    env["TEXINPUTS"] = f"{base / 'common' / 'tex'}:{env.get('TEXINPUTS', '')}"
    return env


def compile_latex(
    tex_dir: Path,
    *,
    main_name: str = "main.tex",
    clean: bool = False,
    root: Path | None = None,
) -> Path:
    """Compile ``tex_dir/main_name`` to a sibling PDF via latexmk or pdflatex×2."""
    main_tex = tex_dir / main_name
    if not main_tex.is_file():
        raise FileNotFoundError(f"No {main_name} at {main_tex}")

    if clean:
        clean_latex_aux(tex_dir)

    env = tex_env(root)
    latexmk = shutil.which("latexmk")
    if latexmk:
        _run(
            [
                latexmk,
                "-pdf",
                "-interaction=nonstopmode",
                "-halt-on-error",
                main_name,
            ],
            cwd=tex_dir,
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
            main_name,
        ]
        _run(cmd, cwd=tex_dir, env=env)
        _run(cmd, cwd=tex_dir, env=env)

    pdf = tex_dir / (Path(main_name).stem + ".pdf")
    if not pdf.is_file():
        raise RuntimeError(f"Expected PDF was not produced: {pdf}")
    print(f"Wrote {pdf}")
    return pdf
