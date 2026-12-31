# SPDX-License-Identifier: Apache-2.0
"""Pinned tool versions and repository configuration."""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, Field

MIN_FREE_DISK_GB = 5.0


class PinnedVersions(BaseModel):
    """Tool version targets declared in ezshot.versions.json."""

    python_min: str = Field(default="3.12")
    blender_lts_series: str = Field(default="5.2")
    blender_tested_version: str = Field(default="5.2.3")
    ffmpeg_tested_version: str = Field(default="9.1")
    min_free_disk_gb: float = Field(default=MIN_FREE_DISK_GB, gt=0)


def load_pinned_versions(repo_root: Path) -> PinnedVersions:
    """Load and validate ezshot.versions.json from repo_root."""
    manifest = repo_root / "ezshot.versions.json"
    if not manifest.is_file():
        return PinnedVersions()
    data = json.loads(manifest.read_text(encoding="utf-8"))
    return PinnedVersions.model_validate(data)
