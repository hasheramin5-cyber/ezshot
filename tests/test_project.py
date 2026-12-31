# SPDX-License-Identifier: Apache-2.0
"""Tests for YAML film project loading and dotted --set overrides."""

from __future__ import annotations

from pathlib import Path

import pytest

from ezshot.project import load_project

EXAMPLE_PROJECT = (
    Path(__file__).resolve().parents[1] / "examples" / "tea_shot" / "option_a_golden_backlight.yaml"
)


def test_load_example_tea_project() -> None:
    project = load_project(EXAMPLE_PROJECT)
    assert project.name == "tea_option_a_golden_backlight"
    assert project.output.fps == 24
    assert project.output.total_frames == 120
    assert project.camera.lens_mm == 85.0


def test_load_project_applies_dotted_overrides() -> None:
    project = load_project(
        EXAMPLE_PROJECT,
        overrides=["camera.lens_mm=50", "lighting.key_temp_k=3200", "scene.show_spoon=false"],
    )
    assert project.camera.lens_mm == 50.0
    assert project.lighting.key_temp_k == 3200.0
    assert project.scene.show_spoon is False


def test_load_project_rejects_unknown_override_key() -> None:
    with pytest.raises(ValueError, match="Unknown override"):
        load_project(EXAMPLE_PROJECT, overrides=["camera.nonexistent=42"])


def test_load_project_rejects_bad_override_syntax() -> None:
    with pytest.raises(ValueError, match="Expected format"):
        load_project(EXAMPLE_PROJECT, overrides=["camera.lens_mm"])


def test_load_project_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_project(tmp_path / "missing.yaml")
