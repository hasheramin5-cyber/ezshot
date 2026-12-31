# SPDX-License-Identifier: Apache-2.0
"""Deterministic SHA-256 content hashing for incremental chunk caching."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def fingerprint_asset_files(assets: dict[str, dict[str, str]]) -> dict[str, dict[str, str]]:
    """Return stable size+mtime fingerprints for cached asset files."""
    result: dict[str, dict[str, str]] = {}
    for asset_id, file_map in sorted(assets.items()):
        fp_map: dict[str, str] = {}
        for role, raw_path in sorted(file_map.items()):
            path = Path(raw_path)
            if path.is_file():
                stat = path.stat()
                fp_map[role] = f"{path.name}:{stat.st_size}:{stat.st_mtime_ns}"
            else:
                fp_map[role] = f"{path.name}:missing"
        result[asset_id] = fp_map
    return result


def compute_chunk_content_hash(
    project_data: dict[str, Any],
    profile_data: dict[str, Any],
    frame_start: int,
    frame_end: int,
    assets: dict[str, dict[str, str]] | None = None,
) -> str:
    """Compute SHA-256 hash identifying a chunk's exact render inputs."""
    payload = {
        "schema": "ezshot-chunk-cache-v1",
        "project": project_data,
        "profile": profile_data,
        "frame_start": frame_start,
        "frame_end": frame_end,
        "assets": fingerprint_asset_files(assets or {}),
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()
