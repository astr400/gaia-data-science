"""Small helpers to write analysis notebooks as nbformat JSON."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any


def _as_lines(text: str) -> list[str]:
    if not text.endswith("\n"):
        text += "\n"
    return text.splitlines(keepends=True)


def md_cell(source: str) -> dict[str, Any]:
    return {
        "cell_type": "markdown",
        "id": uuid.uuid4().hex[:8],
        "metadata": {},
        "source": _as_lines(source),
    }


def code_cell(source: str) -> dict[str, Any]:
    return {
        "cell_type": "code",
        "id": uuid.uuid4().hex[:8],
        "metadata": {},
        "execution_count": None,
        "outputs": [],
        "source": _as_lines(source),
    }


def write_notebook(path: Path, cells: list[dict[str, Any]], *, kernel: str = "gaia-data-science") -> None:
    nb = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3 (gaia-data-science)",
                "language": "python",
                "name": kernel,
            },
            "language_info": {"name": "python", "pygments_lexer": "ipython3"},
        },
        "cells": cells,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(nb, indent=1) + "\n", encoding="utf-8")
