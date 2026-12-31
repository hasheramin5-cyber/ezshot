# SPDX-License-Identifier: Apache-2.0
"""Tests for the engine-agnostic JSON worker protocol."""

from __future__ import annotations

from pathlib import Path

import pytest

from ezshot.worker_protocol import (
    ChunkRenderResult,
    ComputeDevice,
    ProbeResult,
    ShotRenderSpec,
    read_json_model,
    write_json_model,
)


def test_probe_result_json_round_trip(tmp_path: Path) -> None:
    original = ProbeResult(
        worker_name="ezshot-blender-worker",
        worker_license="GPL-3.0-or-later",
        blender_version="5.2.3",
        blender_version_tuple=[5, 2, 3],
        cycles_available=True,
        compute_devices=[ComputeDevice(name="CPU", device_type="CPU", use=True)],
    )
    target = tmp_path / "probe.json"
    write_json_model(original, target)
    loaded = read_json_model(ProbeResult, target)
    assert loaded == original


def test_shot_render_spec_validates_frame_range() -> None:
    valid = ShotRenderSpec(
        shot_id="shot_001",
        quality="draft",
        width=1280,
        height=720,
        fps=24,
        frame_start=1,
        frame_end=120,
        output_dir="tmp/shot_001",
    )
    valid.validate_frame_range()

    invalid = valid.model_copy(update={"frame_start": 50, "frame_end": 10})
    with pytest.raises(ValueError, match="frame_end"):
        invalid.validate_frame_range()


def test_chunk_render_result_round_trip(tmp_path: Path) -> None:
    original = ChunkRenderResult(
        shot_id="shot_001",
        frame_start=1,
        frame_end=24,
        rendered_files=["frame_0001.png", "frame_0002.png"],
        elapsed_seconds=12.5,
    )
    target = tmp_path / "chunk.json"
    write_json_model(original, target)
    assert read_json_model(ChunkRenderResult, target) == original


def test_quality_profile_engine_override() -> None:
    from ezshot.quality import resolve_quality_profile

    for engine in ("cycles", "cycles_fast", "eevee"):
        profile = resolve_quality_profile("standard", engine_override=engine)
        assert profile.engine == engine
