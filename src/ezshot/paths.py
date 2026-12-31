# SPDX-License-Identifier: Apache-2.0
"""Cross-platform discovery for EzShot repo paths and external CLI tools."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


def find_repo_root(start: Path | None = None) -> Path:
    """Locate the EzShot repository root containing pyproject.toml and renderers/."""
    candidates: list[Path] = []
    if start is not None:
        candidates.append(start.resolve())
    candidates.append(Path.cwd().resolve())
    candidates.append(Path(__file__).resolve().parents[2])

    for base in candidates:
        for directory in (base, *base.parents):
            if (directory / "ezshot.versions.json").is_file() and (
                directory / "renderers" / "blender_worker" / "worker.py"
            ).is_file():
                return directory
    return Path(__file__).resolve().parents[2]


def find_blender_worker_script(repo_root: Path) -> Path:
    """Return the path to the standalone GPL-3.0-or-later Blender worker script."""
    return repo_root / "renderers" / "blender_worker" / "worker.py"


def _windows_winget_tool_paths(executable_name: str, package_prefix: str) -> list[Path]:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        return []
    base = Path(local_app_data) / "Microsoft" / "WinGet"
    results: list[Path] = [base / "Links" / executable_name]
    packages_dir = base / "Packages"
    if packages_dir.is_dir():
        for pkg_dir in sorted(packages_dir.glob(f"{package_prefix}*")):
            results.extend(sorted(pkg_dir.rglob(executable_name)))
    return results


def find_blender_executable(lts_series: str = "5.2") -> Path | None:
    """Locate the Blender CLI executable without importing any Blender API."""
    env_override = os.environ.get("EZSHOT_BLENDER_BIN")
    if env_override:
        override_path = Path(env_override)
        if override_path.is_file():
            return override_path

    on_path = shutil.which("blender")
    if on_path:
        return Path(on_path)

    candidates: list[Path] = []
    if sys.platform == "win32":
        program_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        candidates.append(
            program_files / "Blender Foundation" / f"Blender {lts_series}" / "blender.exe"
        )
        blender_dir = program_files / "Blender Foundation"
        if blender_dir.is_dir():
            for child in sorted(blender_dir.glob("Blender*"), reverse=True):
                candidates.append(child / "blender.exe")
    elif sys.platform == "darwin":
        candidates.append(Path("/Applications/Blender.app/Contents/MacOS/Blender"))
    else:
        candidates.extend([Path("/usr/bin/blender"), Path("/usr/local/bin/blender")])

    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def find_ffmpeg_executable(tool_name: str = "ffmpeg") -> Path | None:
    """Locate ffmpeg or ffprobe on PATH or in standard WinGet install folders."""
    env_key = f"EZSHOT_{tool_name.upper()}_BIN"
    env_override = os.environ.get(env_key)
    if env_override:
        override_path = Path(env_override)
        if override_path.is_file():
            return override_path

    on_path = shutil.which(tool_name)
    if on_path:
        return Path(on_path)

    if sys.platform == "win32":
        exe_name = f"{tool_name}.exe"
        for candidate in _windows_winget_tool_paths(exe_name, "Gyan.FFmpeg"):
            if candidate.is_file():
                return candidate
    return None


def find_tool_on_path(tool_name: str) -> Path | None:
    """Locate a standard CLI tool (such as uv or git) on PATH."""
    found = shutil.which(tool_name)
    return Path(found) if found else None
