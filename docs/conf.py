"""Sphinx configuration for iact-sim documentation."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

project = "iact-sim"
author = "zhipzhang"
copyright = "2026, zhipzhang"
release = "0.1.0"

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "sphinx_copybutton",
]

templates_path = ["_templates"]
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

html_theme = "furo"
html_title = "iact-sim"
html_static_path: list[str] = []

autodoc_typehints = "description"
autodoc_member_order = "bysource"
