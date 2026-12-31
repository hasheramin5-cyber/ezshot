# SPDX-License-Identifier: Apache-2.0
"""Readable YAML film project schema and dotted --set override loader."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

from ezshot.scene import GeneralSceneConfig, Keyframe


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


MAX_DURATION_SECONDS = 900.0


class OutputConfig(_StrictModel):
    """Output timing and chunking settings (15 minutes maximum)."""

    fps: int = Field(default=24, gt=0, le=120)
    duration_seconds: float = Field(default=5.0, gt=0)
    aspect_ratio: str = Field(default="16:9")
    chunk_seconds: float = Field(default=2.5, gt=0)

    @field_validator("duration_seconds")
    @classmethod
    def _enforce_max_duration(cls, value: float) -> float:
        if value > MAX_DURATION_SECONDS:
            raise ValueError(
                f"Video length {value:g}s exceeds the 15-minute maximum "
                f"({int(MAX_DURATION_SECONDS)} seconds). Split longer videos into separate parts."
            )
        return value

    @property
    def total_frames(self) -> int:
        return max(1, round(self.fps * self.duration_seconds))


class CameraConfig(_StrictModel):
    """Physical lens and simple push-in or full keyframed camera path (meters)."""

    lens_mm: float = Field(default=50.0, gt=10.0, le=300.0)
    f_stop: float = Field(default=2.8, ge=0.95, le=22.0)
    sensor_width_mm: float = Field(default=36.0, gt=5.0, le=100.0)
    start_pos: list[float] = Field(
        default_factory=lambda: [0.0, -4.0, 1.5], min_length=3, max_length=3
    )
    end_pos: list[float] | None = Field(default=None, min_length=3, max_length=3)
    target: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.8], min_length=3, max_length=3)
    shutter_angle: float = Field(default=180.0, ge=0.0, le=360.0)
    focus_distance_m: float | None = Field(default=None, gt=0.05)
    focus_object_id: str | None = None
    focus_offset_m: float = Field(default=0.0, ge=-5.0, le=5.0)
    animate_location: list[Keyframe] = Field(default_factory=list)
    animate_target: list[Keyframe] = Field(default_factory=list)
    animate_lens_mm: list[Keyframe] = Field(default_factory=list)


class ColorGradeConfig(_StrictModel):
    """Filmic view transform and subtle post-polish."""

    view_transform: str = Field(default="AgX")
    look: str = Field(default="AgX - Medium High Contrast")
    exposure: float = Field(default=0.0, ge=-5.0, le=5.0)
    glare_mix: float = Field(default=0.0, ge=0.0, le=0.5)
    vignette_strength: float = Field(default=0.0, ge=0.0, le=0.6)
    grain_strength: float = Field(default=0.0, ge=0.0, le=0.2)


class FilmProject(_StrictModel):
    """Top-level EzShot YAML project definition for any video scene."""

    name: str = Field(min_length=1)
    description: str = ""
    output: OutputConfig = Field(default_factory=OutputConfig)
    camera: CameraConfig = Field(default_factory=CameraConfig)
    scene: GeneralSceneConfig = Field(default_factory=GeneralSceneConfig)
    grade: ColorGradeConfig = Field(default_factory=ColorGradeConfig)

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Project name cannot be empty.")
        return stripped


def _parse_scalar(raw: str) -> Any:
    try:
        return yaml.safe_load(raw)
    except yaml.YAMLError:
        return raw


def apply_overrides(data: dict[str, Any], overrides: list[str]) -> dict[str, Any]:
    """Apply dotted key=value overrides to a nested dictionary with strict key checks."""
    updated = dict(data)
    for item in overrides:
        if "=" not in item:
            raise ValueError(f"Invalid override '{item}'. Expected format: section.field=value")
        key_path, raw_value = item.split("=", 1)
        parts = [part.strip() for part in key_path.split(".") if part.strip()]
        if not parts:
            raise ValueError(f"Invalid override key in '{item}'.")

        cursor: Any = updated
        for part in parts[:-1]:
            if not isinstance(cursor, dict) or part not in cursor:
                raise ValueError(
                    f"Unknown override section '{part}' in '{key_path}'. "
                    "Check the YAML project structure."
                )
            cursor[part] = dict(cursor[part]) if isinstance(cursor[part], dict) else cursor[part]
            cursor = cursor[part]

        leaf = parts[-1]
        if not isinstance(cursor, dict) or leaf not in cursor:
            raise ValueError(
                f"Unknown override key '{key_path}'. "
                "Only fields already defined in the project schema can be overridden."
            )
        cursor[leaf] = _parse_scalar(raw_value)
    return updated


def load_project(path: Path, overrides: list[str] | None = None) -> FilmProject:
    """Load, override, and validate a FilmProject from a YAML file."""
    if not path.is_file():
        raise FileNotFoundError(f"Project file not found: {path}")
    raw_text = path.read_text(encoding="utf-8")
    loaded = yaml.safe_load(raw_text)
    if not isinstance(loaded, dict):
        raise ValueError(f"Project file {path} must contain a YAML mapping at the top level.")
    if overrides:
        defaults = FilmProject.model_validate(loaded).model_dump()
        loaded = apply_overrides(defaults, overrides)
    return FilmProject.model_validate(loaded)
