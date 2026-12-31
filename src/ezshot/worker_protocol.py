# SPDX-License-Identifier: Apache-2.0
"""Engine-agnostic JSON protocol shared with renderers/blender_worker/.

The Apache-2.0 core and the GPL-3.0-or-later Blender worker communicate solely
by reading and writing JSON files matching these schemas on disk.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from ezshot.project import FilmProject
from ezshot.quality import QualityProfile


class ProbeRequest(BaseModel):
    """Request payload sent to an external renderer worker to report capabilities."""

    mode: Literal["probe"] = "probe"
    output_path: str = Field(min_length=1)


class ComputeDevice(BaseModel):
    """Compute device reported by the external renderer."""

    name: str
    device_type: str
    use: bool = False


class ProbeResult(BaseModel):
    """Capability report returned by the external renderer subprocess."""

    worker_name: str
    worker_license: str
    blender_version: str
    blender_version_tuple: list[int] = Field(min_length=3, max_length=3)
    cycles_available: bool
    compute_devices: list[ComputeDevice] = Field(default_factory=list)
    selected_backend: str = "CPU"
    selected_device: str = "CPU"


class ShotRenderSpec(BaseModel):
    """Minimal engine-agnostic shot description passed to a renderer worker."""

    schema_version: Literal["1.0"] = "1.0"
    shot_id: str = Field(min_length=1)
    quality: Literal["draft", "standard", "cinema", "2k"] = "standard"
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    fps: int = Field(gt=0)
    frame_start: int = Field(ge=1)
    frame_end: int = Field(ge=1)
    output_dir: str = Field(min_length=1)

    def validate_frame_range(self) -> None:
        if self.frame_end < self.frame_start:
            raise ValueError(
                f"frame_end ({self.frame_end}) must be >= frame_start ({self.frame_start})"
            )


class StillRenderRequest(BaseModel):
    """Request payload sent to the external renderer to render one still frame."""

    schema_version: Literal["1.0"] = "1.0"
    project: FilmProject
    profile: QualityProfile
    at_seconds: float = Field(ge=0.0)
    output_png: str = Field(min_length=1)
    assets: dict[str, dict[str, str]] = Field(default_factory=dict)


class StillRenderResult(BaseModel):
    """Result returned after rendering a single still frame."""

    output_png: str
    width: int
    height: int
    samples: int
    at_seconds: float
    frame_index: int
    elapsed_seconds: float = Field(ge=0.0)
    blender_version: str
    engine: str = "CYCLES"
    compute_device: str = "CPU"
    compute_backend: str = "CPU"


class ChunkRenderRequest(BaseModel):
    """Request payload sent to the external renderer to render a frame chunk."""

    schema_version: Literal["1.0"] = "1.0"
    shot_id: str = Field(min_length=1)
    project: FilmProject
    profile: QualityProfile
    frame_start: int = Field(ge=1)
    frame_end: int = Field(ge=1)
    output_dir: str = Field(min_length=1)
    assets: dict[str, dict[str, str]] = Field(default_factory=dict)

    def validate_frame_range(self) -> None:
        if self.frame_end < self.frame_start:
            raise ValueError(
                f"frame_end ({self.frame_end}) must be >= frame_start ({self.frame_start})"
            )


class ChunkRenderResult(BaseModel):
    """Result returned by a renderer worker after writing a frame chunk."""

    shot_id: str
    frame_start: int
    frame_end: int
    rendered_files: list[str] = Field(default_factory=list)
    elapsed_seconds: float = Field(ge=0.0)
    compute_device: str = "CPU"
    compute_backend: str = "CPU"


class BenchmarkSample(BaseModel):
    """Single measured benchmark frame timing on the current machine."""

    tier: Literal["draft", "standard", "cinema", "2k"]
    measured: bool
    estimation_note: str | None = None
    width: int
    height: int
    samples: int
    seconds_per_frame: float = Field(ge=0.0)
    output_png: str | None = None
    projected_minutes: dict[str, float] = Field(default_factory=dict)


class BenchmarkReport(BaseModel):
    """Measured 1-draft + 1-cinema benchmark and projected render times."""

    project_name: str
    fps: int
    at_seconds: float
    ram_total_gb: float | None = None
    ram_available_gb: float | None = None
    disk_free_gb: float | None = None
    samples: list[BenchmarkSample] = Field(default_factory=list)


def write_json_model(model: BaseModel, path: Path) -> None:
    """Serialize a Pydantic model to UTF-8 JSON on disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(model.model_dump_json(indent=2), encoding="utf-8")


def read_json_model[T: BaseModel](model_type: type[T], path: Path) -> T:
    """Read and validate a Pydantic model from UTF-8 JSON on disk."""
    return model_type.model_validate_json(path.read_text(encoding="utf-8"))
