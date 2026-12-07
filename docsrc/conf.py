"""Sphinx configuration for Andrea Palladio — I Quattro Libri dell'Architettura (1570)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_WORKSPACE_ROOT = _REPO_ROOT.parent
_PROJECTS_ROOT = _WORKSPACE_ROOT.parent
for _extra_path in (
    _REPO_ROOT / "src",
    _WORKSPACE_ROOT / "model" / "src",
    _WORKSPACE_ROOT / ".venv" / "lib" / "python3.13" / "site-packages",
):
    if _extra_path.exists() and str(_extra_path) not in sys.path:
        sys.path.insert(0, str(_extra_path))

from photon_platform.publish.global_conf import *  # noqa: E402, F403

import phiarchitect.palladio as module  # noqa: E402

version = module.__version__

org = "phiarchitect"
org_name = "phiarchitect"
folio_github_org = "phiarchitect"

repo = "palladio"
repo_name = "palladio"

setup_globals(org, org_name, repo, repo_name)  # noqa: F405

# Restrict intersphinx_mapping strictly to offline local inventories present on disk:
for _key in list(intersphinx_mapping.keys()):  # noqa: F405
    _entry = intersphinx_mapping[_key]  # noqa: F405
    _target = _entry[1] if isinstance(_entry, tuple) and len(_entry) >= 2 else None
    _local_file = _target[0] if isinstance(_target, tuple) and _target else _target
    if not (isinstance(_local_file, str) and Path(_local_file).is_file()):
        intersphinx_mapping.pop(_key, None)  # noqa: F405

for _name, _url, _inv in (
    (
        "phi-orders",
        "https://phiarchitect.github.io/orders",
        _WORKSPACE_ROOT / "orders" / "docs" / "objects.inv",
    ),
    (
        "vignola",
        "https://phiarchitect.github.io/vignola",
        _WORKSPACE_ROOT / "vignola" / "docs" / "objects.inv",
    ),
    (
        "vitruvius",
        "https://phiarchitect.github.io/vitruvius",
        _WORKSPACE_ROOT / "vitruvius" / "docs" / "objects.inv",
    ),
    (
        "photon-orders",
        "https://photon-platform.github.io/orders",
        _PROJECTS_ROOT / "photon-platform" / "orders" / "docs" / "objects.inv",
    ),
    (
        "geometor-orders",
        "https://geometor.github.io/orders",
        _PROJECTS_ROOT / "geometor" / "orders" / "docs" / "objects.inv",
    ),
):
    if _inv.is_file():
        intersphinx_mapping[_name] = (_url, (os.fspath(_inv), None))  # noqa: F405

html_theme = "foundation"
site_title = "Andrea Palladio"
html_title = f"{site_title} • {org_name}"
blog_title = site_title
project = site_title
html_static_path: list[str] = ["_static"]
html_css_files: list[str] = ["css/custom.css", "css/palladio-3d.css"]
html_js_files: list[str] = ["js/palladio-3d-viewer.js"]
autoapi_add_toctree_entry = False
napoleon_use_ivar = True
if "intro.rst" not in exclude_patterns:  # noqa: F405
    exclude_patterns.append("intro.rst")  # noqa: F405
suppress_warnings = ["autoapi.python_import_resolution", "toc.not_included"]
