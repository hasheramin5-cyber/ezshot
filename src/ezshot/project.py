# SPDX-License-Identifier: Apache-2.0
"""Readable YAML film project schema and dotted --set override loader."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class OutputConfig(_StrictModel):
    """Output timing and chunking settings."""

    fps: int = Field(default=24, gt=0, le=120)
    duration_seconds: float = Field(default=5.0, gt=0)
    aspect_ratio: str = Field(default="16:9")
    chunk_seconds: float = Field(default=2.5, gt=0)

    @property
    def total_frames(self) -> int:
        return max(1, round(self.fps * self.duration_seconds))


class CameraConfig(_StrictModel):
    """Physical lens and slow push-in camera path (world coordinates in meters)."""

    lens_mm: float = Field(default=85.0, gt=10.0, le=300.0)
    f_stop: float = Field(default=2.2, ge=0.95, le=22.0)
    sensor_width_mm: float = Field(default=36.0, gt=5.0, le=100.0)
    start_pos: list[float] = Field(min_length=3, max_length=3)
    end_pos: list[float] = Field(min_length=3, max_length=3)
    target: list[float] = Field(min_length=3, max_length=3)
    shutter_angle: float = Field(default=180.0, ge=0.0, le=360.0)
    focus_offset_m: float = Field(default=0.0, ge=-0.5, le=0.5)


class LightingConfig(_StrictModel):
    """Window light, cool sky fill, and rim lighting controls."""

    preset: str = Field(default="golden_backlight")
    key_azimuth_deg: float = Field(default=145.0, ge=-180.0, le=180.0)
    key_elevation_deg: float = Field(default=22.0, ge=2.0, le=85.0)
    key_temp_k: float = Field(default=3600.0, ge=1800.0, le=12000.0)
    key_energy: float = Field(default=240.0, ge=0.0)
    key_size_m: float = Field(default=0.55, gt=0.02, le=5.0)
    window_mullions: bool = True
    fill_temp_k: float = Field(default=7200.0, ge=1800.0, le=15000.0)
    fill_energy: float = Field(default=22.0, ge=0.0)
    rim_energy: float = Field(default=18.0, ge=0.0)
    ambient_strength: float = Field(default=0.04, ge=0.0)
    room_haze_density: float = Field(default=0.0, ge=0.0, le=0.1)


class TeaSceneConfig(_StrictModel):
    """Physical props and material parameters for the tea-table scene."""

    scene_type: Literal["tea_table"] = "tea_table"
    wood_tone: Literal["walnut", "warm_oak", "dark_walnut"] = "walnut"
    wood_roughness: float = Field(default=0.28, ge=0.05, le=0.95)
    glass_thickness_mm: float = Field(default=3.0, ge=1.0, le=8.0)
    glass_has_handle: bool = True
    tea_level: float = Field(default=0.76, ge=0.5, le=0.9)
    tea_absorption_density: float = Field(default=62.0, gt=0.0, le=250.0)
    tea_scatter_density: float = Field(default=1.8, ge=0.0, le=30.0)
    steam_density: float = Field(default=0.10, ge=0.0, le=1.0)
    show_coaster: bool = False
    show_spoon: bool = True


class ColorGradeConfig(_StrictModel):
    """Filmic view transform and subtle post-polish."""

    view_transform: str = Field(default="AgX")
    look: str = Field(default="AgX - Medium High Contrast")
    exposure: float = Field(default=0.0, ge=-5.0, le=5.0)
    glare_mix: float = Field(default=0.07, ge=0.0, le=0.5)
    vignette_strength: float = Field(default=0.08, ge=0.0, le=0.6)
    grain_strength: float = Field(default=0.0, ge=0.0, le=0.2)


class FilmProject(_StrictModel):
    """Top-level EzShot YAML project definition."""

    name: str = Field(min_length=1)
    description: str = ""
    output: OutputConfig = Field(default_factory=OutputConfig)
    camera: CameraConfig
    lighting: LightingConfig = Field(default_factory=LightingConfig)
    scene: TeaSceneConfig = Field(default_factory=TeaSceneConfig)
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
