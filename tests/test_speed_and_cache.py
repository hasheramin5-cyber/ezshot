# SPDX-License-Identifier: Apache-2.0
"""Tests for content-hash chunk caching, invalidation, and device preferences."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

from ezshot.cache import compute_chunk_content_hash
from ezshot.chunk_pipeline import ChunkSpec, render_project_chunked
from ezshot.paths import find_ffmpeg_executable
from ezshot.project import CameraConfig, FilmProject, OutputConfig
from ezshot.quality import QUALITY_PROFILES, resolve_quality_profile


def _tiny_project(exposure: float = 0.0) -> FilmProject:
    proj = FilmProject(
        name="cache_test",
        output=OutputConfig(fps=8, duration_seconds=0.5, chunk_seconds=0.25),
        camera=CameraConfig(
            start_pos=[0.0, -3.0, 1.0],
            end_pos=[0.0, -2.5, 1.0],
            target=[0.0, 0.0, 0.5],
        ),
    )
    proj.grade.exposure = exposure
    return proj


def test_content_hash_determinism_and_invalidation() -> None:
    p1 = _tiny_project(exposure=0.0)
    p2 = _tiny_project(exposure=0.5)
    prof = QUALITY_PROFILES["draft"]

    h1a = compute_chunk_content_hash(p1.model_dump(), prof.model_dump(), 1, 2)
    h1b = compute_chunk_content_hash(p1.model_dump(), prof.model_dump(), 1, 2)
    h2 = compute_chunk_content_hash(p2.model_dump(), prof.model_dump(), 1, 2)
    h_range = compute_chunk_content_hash(p1.model_dump(), prof.model_dump(), 3, 4)

    assert h1a == h1b
    assert h1a != h2
    assert h1a != h_range


def test_chunk_cache_invalidates_when_project_changes(tmp_path: Path) -> None:
    if not find_ffmpeg_executable("ffmpeg") or not find_ffmpeg_executable("ffprobe"):
        pytest.skip("ffmpeg/ffprobe not installed on this runner")

    prof = QUALITY_PROFILES["draft"]
    export_dir = tmp_path / "export"
    calls: list[str] = []

    def _fake_render(chunk: ChunkSpec, out_dir: Path) -> None:
        calls.append(chunk.chunk_id)
        for frame_idx in range(chunk.frame_start, chunk.frame_end + 1):
            Image.new("RGB", (prof.width, prof.height), (40, 80, 120)).save(
                out_dir / f"frame_{frame_idx:04d}.png"
            )

    p1 = _tiny_project(exposure=0.0)
    render_project_chunked(
        p1, export_dir=export_dir, quality="draft", min_free_gb=0.01, chunk_render_fn=_fake_render
    )
    assert calls == ["chunk_0000", "chunk_0001"]

    # Unchanged inputs reuse both cached chunks.
    calls.clear()
    render_project_chunked(
        p1, export_dir=export_dir, quality="draft", min_free_gb=0.01, chunk_render_fn=_fake_render
    )
    assert calls == []

    # Modified exposure invalidates cache and forces re-render.
    p2 = _tiny_project(exposure=0.75)
    calls.clear()
    render_project_chunked(
        p2, export_dir=export_dir, quality="draft", min_free_gb=0.01, chunk_render_fn=_fake_render
    )
    assert calls == ["chunk_0000", "chunk_0001"]


def test_device_override_on_quality_profile() -> None:
    for dev in ("auto", "gpu", "cpu"):
        prof = resolve_quality_profile("draft", device_override=dev)
        assert prof.device == dev


def test_gpu_backend_priority_via_worker_subprocess() -> None:
    worker_dir = Path(__file__).resolve().parents[1] / "renderers" / "blender_worker"
    code = (
        f"import json, sys; sys.path.insert(0, {str(worker_dir)!r}); "
        "from device_manager import select_best_backend; "
        "cases = ["
        "select_best_backend({"
        "'CUDA': [{'name':'RTX','type':'CUDA'}], "
        "'OPTIX': [{'name':'RTX','type':'OPTIX'}]}), "
        "select_best_backend({'HIP': [{'name':'RX','type':'HIP'}]}), "
        "select_best_backend({'CUDA': [{'name':'RTX','type':'CUDA'}]}, preference='cpu'), "
        "select_best_backend({})"
        "]; print(json.dumps(cases))"
    )
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    results = json.loads(proc.stdout)
    assert results[0]["backend"] == "OPTIX"
    assert results[1]["backend"] == "HIP"
    assert results[2]["backend"] == "CPU"
    assert results[3]["backend"] == "CPU"
