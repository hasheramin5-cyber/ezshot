# SPDX-License-Identifier: Apache-2.0
"""Tests for chunk splitting, disk-floor guard, verify-before-delete, and resume."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from ezshot.chunk_pipeline import (
    ChunkSpec,
    render_project_chunked,
    split_chunks,
    verify_video_with_ffprobe,
)
from ezshot.paths import find_ffmpeg_executable
from ezshot.project import CameraConfig, FilmProject, OutputConfig
from ezshot.quality import QUALITY_PROFILES
from ezshot.renderer import DiskSpaceError, ensure_disk_floor


def _make_tiny_project(duration_seconds: float = 0.5, chunk_seconds: float = 0.25) -> FilmProject:
    return FilmProject(
        name="unit_chunk_test",
        output=OutputConfig(fps=8, duration_seconds=duration_seconds, chunk_seconds=chunk_seconds),
        camera=CameraConfig(
            start_pos=[0.0, -0.5, 0.2],
            end_pos=[0.0, -0.4, 0.2],
            target=[0.0, 0.0, 0.05],
        ),
    )


def test_split_chunks_covers_exact_frames() -> None:
    chunks = split_chunks(total_frames=120, fps=24, chunk_seconds=2.5)
    assert len(chunks) == 2
    assert chunks[0].frame_start == 1 and chunks[0].frame_end == 60
    assert chunks[1].frame_start == 61 and chunks[1].frame_end == 120

    odd = split_chunks(total_frames=10, fps=4, chunk_seconds=1.0)
    assert [(c.frame_start, c.frame_end) for c in odd] == [(1, 4), (5, 8), (9, 10)]


def test_ensure_disk_floor_raises_when_below_limit(tmp_path: Path) -> None:
    with pytest.raises(DiskSpaceError, match="Low disk space"):
        ensure_disk_floor(tmp_path, min_free_gb=999_999.0)


def test_ensure_external_export_dir_blocks_repo_folder(tmp_path: Path) -> None:
    from ezshot.chunk_pipeline import ensure_external_export_dir

    fake_repo = tmp_path / "ezshot_install"
    (fake_repo / "exports").mkdir(parents=True)
    with pytest.raises(ValueError, match="inside the EzShot installation folder"):
        ensure_external_export_dir(fake_repo / "exports", repo_root=fake_repo)
    outside = tmp_path / "user_videos"
    assert ensure_external_export_dir(outside, repo_root=fake_repo) == outside.resolve()


def test_chunk_pipeline_encodes_verifies_deletes_and_resumes(tmp_path: Path) -> None:
    if not find_ffmpeg_executable("ffmpeg") or not find_ffmpeg_executable("ffprobe"):
        pytest.skip("ffmpeg/ffprobe not installed on this runner")

    project = _make_tiny_project(duration_seconds=0.5, chunk_seconds=0.25)
    profile = QUALITY_PROFILES["draft"]
    export_dir = tmp_path / "export"
    calls: list[str] = []

    def _fake_render(chunk: ChunkSpec, out_dir: Path) -> None:
        calls.append(chunk.chunk_id)
        for frame_idx in range(chunk.frame_start, chunk.frame_end + 1):
            img = Image.new("RGB", (profile.width, profile.height), (120, 80, 45))
            img.save(out_dir / f"frame_{frame_idx:04d}.png")

    final_mp4 = render_project_chunked(
        project,
        export_dir=export_dir,
        quality="draft",
        min_free_gb=0.01,
        chunk_render_fn=_fake_render,
    )
    assert final_mp4.is_file()
    assert calls == ["chunk_0000", "chunk_0001"]
    verify_video_with_ffprobe(final_mp4, project.output.total_frames, profile.width, profile.height)

    # Confirm temporary PNG folders were deleted after verification
    tmp_root = export_dir / ".work" / f"{project.name}_draft" / "tmp_frames"
    assert not (tmp_root / "chunk_0000").exists()
    assert not (tmp_root / "chunk_0001").exists()

    # Re-run to verify crash-resume skips already-verified chunks
    calls.clear()
    resumed_mp4 = render_project_chunked(
        project,
        export_dir=export_dir,
        quality="draft",
        min_free_gb=0.01,
        chunk_render_fn=_fake_render,
    )
    assert resumed_mp4 == final_mp4
    assert calls == []
