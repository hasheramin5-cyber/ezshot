# SPDX-License-Identifier: Apache-2.0
"""Tests for YAML film project loading and dotted --set overrides."""

from __future__ import annotations

from pathlib import Path

import pytest

from ezshot.project import load_project

EXAMPLE_PROJECT = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "minimal_studio.yaml"


def test_load_general_studio_project() -> None:
    project = load_project(EXAMPLE_PROJECT)
    assert project.name == "minimal_studio_fixture"
    assert project.output.fps == 24
    assert project.output.total_frames == 48
    assert project.camera.lens_mm == 50.0
    assert len(project.scene.objects) == 2
    assert len(project.scene.lights) == 1
    assert len(project.scene.overlays) == 1


def test_load_project_applies_dotted_overrides() -> None:
    project = load_project(
        EXAMPLE_PROJECT,
        overrides=["camera.lens_mm=85", "grade.exposure=0.5", "output.fps=12"],
    )
    assert project.camera.lens_mm == 85.0
    assert project.grade.exposure == 0.5
    assert project.output.fps == 12


def test_load_project_rejects_unknown_override_key() -> None:
    with pytest.raises(ValueError, match="Unknown override"):
        load_project(EXAMPLE_PROJECT, overrides=["camera.nonexistent=42"])


def test_load_project_rejects_bad_override_syntax() -> None:
    with pytest.raises(ValueError, match="Expected format"):
        load_project(EXAMPLE_PROJECT, overrides=["camera.lens_mm"])


def test_load_project_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_project(tmp_path / "missing.yaml")


def test_max_duration_15_minutes_enforced() -> None:
    from ezshot.project import MAX_DURATION_SECONDS, OutputConfig

    ok = OutputConfig(duration_seconds=MAX_DURATION_SECONDS)
    assert ok.duration_seconds == 900.0

    with pytest.raises(ValueError, match="15-minute maximum"):
        OutputConfig(duration_seconds=901.0)
