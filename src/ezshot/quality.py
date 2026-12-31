# SPDX-License-Identifier: Apache-2.0
"""Quality tier profiles: draft (480p), standard (720p default), cinema (1080p), and 2k."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

QualityTier = Literal["draft", "standard", "cinema", "2k"]
RenderEngine = Literal["cycles", "cycles_fast", "eevee"]
DevicePreference = Literal["auto", "gpu", "cpu"]


class QualityProfile(BaseModel):
    """Engine-agnostic quality settings translated by the external renderer worker."""

    tier: QualityTier
    engine: RenderEngine = "cycles"
    device: DevicePreference = "auto"
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    samples: int = Field(gt=0)
    adaptive_threshold: float = Field(gt=0, le=1)
    max_bounces: int = Field(ge=1)
    transmission_bounces: int = Field(ge=1)
    use_denoising: bool = True
    motion_blur: bool = False
    compositor_polish: bool = False


QUALITY_PROFILES: dict[QualityTier, QualityProfile] = {
    "draft": QualityProfile(
        tier="draft",
        width=854,
        height=480,
        samples=24,
        adaptive_threshold=0.05,
        max_bounces=6,
        transmission_bounces=6,
        use_denoising=True,
        motion_blur=False,
        compositor_polish=False,
    ),
    "standard": QualityProfile(
        tier="standard",
        width=1280,
        height=720,
        samples=48,
        adaptive_threshold=0.025,
        max_bounces=8,
        transmission_bounces=8,
        use_denoising=True,
        motion_blur=True,
        compositor_polish=True,
    ),
    "cinema": QualityProfile(
        tier="cinema",
        width=1920,
        height=1080,
        samples=96,
        adaptive_threshold=0.015,
        max_bounces=10,
        transmission_bounces=10,
        use_denoising=True,
        motion_blur=True,
        compositor_polish=True,
    ),
    "2k": QualityProfile(
        tier="2k",
        width=2560,
        height=1440,
        samples=128,
        adaptive_threshold=0.01,
        max_bounces=12,
        transmission_bounces=12,
        use_denoising=True,
        motion_blur=True,
        compositor_polish=True,
    ),
}


def resolve_quality_profile(
    tier: QualityTier,
    samples_override: int | None = None,
    resolution_override: tuple[int, int] | None = None,
    engine_override: RenderEngine | None = None,
    device_override: DevicePreference | None = None,
) -> QualityProfile:
    """Return a QualityProfile with optional samples, resolution, engine, or device overrides."""
    profile = QUALITY_PROFILES[tier]
    updates: dict[str, int | str] = {}
    if samples_override is not None:
        if samples_override <= 0:
            raise ValueError("samples_override must be positive")
        updates["samples"] = samples_override
    if resolution_override is not None:
        width, height = resolution_override
        if width <= 0 or height <= 0:
            raise ValueError("resolution_override dimensions must be positive")
        updates["width"] = width
        updates["height"] = height
    if engine_override is not None:
        updates["engine"] = engine_override
    if device_override is not None:
        updates["device"] = device_override
    return profile.model_copy(update=updates) if updates else profile
