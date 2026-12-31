# SPDX-License-Identifier: Apache-2.0
"""Verify the real dual-license separation between Apache-2.0 and GPL-3.0-or-later."""

from __future__ import annotations

import ast
from pathlib import Path

FORBIDDEN_BLENDER_MODULES = {
    "bpy",
    "bmesh",
    "mathutils",
    "bl_math",
    "blf",
    "bpy_extras",
    "gpu",
    "idprop",
    "freestyle",
    "aud",
}

REPO_ROOT = Path(__file__).resolve().parents[1]
GPL_WORKER_DIR = (REPO_ROOT / "renderers" / "blender_worker").resolve()
IGNORED_PARTS = {".venv", ".git", "__pycache__", ".pytest_cache", ".ruff_cache", "build", "dist"}


def _iter_python_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for path in root.rglob("*.py"):
        if any(part in IGNORED_PARTS for part in path.parts):
            continue
        files.append(path)
    return sorted(files)


def _find_blender_imports(py_file: Path) -> list[str]:
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    violations: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                if top in FORBIDDEN_BLENDER_MODULES:
                    violations.append(f"line {node.lineno}: import {alias.name}")
        elif isinstance(node, ast.ImportFrom) and node.module:
            top = node.module.split(".")[0]
            if top in FORBIDDEN_BLENDER_MODULES:
                violations.append(f"line {node.lineno}: from {node.module} import ...")
    return violations


def test_no_blender_imports_outside_gpl_worker() -> None:
    offenders: dict[str, list[str]] = {}
    for py_file in _iter_python_files(REPO_ROOT):
        resolved = py_file.resolve()
        if resolved.is_relative_to(GPL_WORKER_DIR):
            continue
        violations = _find_blender_imports(py_file)
        if violations:
            offenders[str(py_file.relative_to(REPO_ROOT))] = violations
    assert not offenders, (
        f"Forbidden Blender imports outside renderers/blender_worker/: {offenders}"
    )


def test_license_files_exist_and_match_expected_texts() -> None:
    root_license = (REPO_ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "Apache License" in root_license
    assert "Version 2.0" in root_license

    worker_license = (GPL_WORKER_DIR / "LICENSE").read_text(encoding="utf-8")
    assert "GNU GENERAL PUBLIC LICENSE" in worker_license
    assert "Version 3" in worker_license

    assert (REPO_ROOT / "NOTICE").is_file()
    assert (REPO_ROOT / "THIRD_PARTY_LICENSES.md").is_file()


def test_spdx_headers_match_directory_licenses() -> None:
    for py_file in _iter_python_files(REPO_ROOT / "src" / "ezshot"):
        head = "\n".join(py_file.read_text(encoding="utf-8").splitlines()[:3])
        assert "SPDX-License-Identifier: Apache-2.0" in head, (
            f"Missing Apache-2.0 SPDX header in {py_file.relative_to(REPO_ROOT)}"
        )

    for py_file in _iter_python_files(GPL_WORKER_DIR):
        head = "\n".join(py_file.read_text(encoding="utf-8").splitlines()[:3])
        assert "SPDX-License-Identifier: GPL-3.0-or-later" in head, (
            f"Missing GPL-3.0-or-later SPDX header in {py_file.relative_to(REPO_ROOT)}"
        )
