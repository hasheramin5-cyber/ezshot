# SPDX-License-Identifier: Apache-2.0
"""General declarative scene schema for any EzShot film project.

This module is pure Apache-2.0 data modeling with zero Blender imports.
The external GPL-3.0-or-later worker translates these specs into Blender nodes.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


EasingMode = Literal["linear", "smoothstep", "ease_in", "ease_out"]
SkyPreset = Literal["none", "nishita", "night", "studio"]
MaterialKind = Literal[
    "pbr",
    "glass",
    "metal",
    "emission",
    "volume",
    "procedural_wood",
    "procedural_stone",
    "procedural_scales",
]
ObjectKind = Literal[
    "plane",
    "cube",
    "sphere",
    "cylinder",
    "cone",
    "torus",
    "curve_tube",
    "text_3d",
    "mesh_file",
    "volumetric_cloud",
    "scatter",
]
ScatterShape = Literal["sphere", "cube", "streak"]
LightKind = Literal["area", "sun", "spot", "point"]
OverlayPosition = Literal["center", "top", "bottom", "top_left", "bottom_left", "bottom_right"]
AudioKind = Literal["tts", "recording", "music", "sfx"]
AxisName = Literal["x", "y", "z"]


class Keyframe(_StrictModel):
    """Single keyframe value at timestamp t seconds with easing into the next keyframe."""

    t: float = Field(ge=0.0)
    value: float | list[float]
    easing: EasingMode = "smoothstep"


class WorldConfig(_StrictModel):
    """World lighting, sky model, optional HDRI, and global distance fog."""

    background_color: list[float] = Field(
        default_factory=lambda: [0.02, 0.025, 0.035], min_length=3, max_length=3
    )
    background_strength: float = Field(default=0.2, ge=0.0)
    sky_preset: SkyPreset = "none"
    sun_elevation_deg: float = Field(default=18.0, ge=-10.0, le=90.0)
    sun_rotation_deg: float = Field(default=35.0, ge=-360.0, le=360.0)
    hdri_path: str | None = None
    hdri_asset_id: str | None = None
    hdri_strength: float = Field(default=1.0, ge=0.0)
    hdri_rotation_deg: float = Field(default=0.0, ge=-360.0, le=360.0)
    fog_density: float = Field(default=0.0, ge=0.0, le=1.0)
    fog_color: list[float] = Field(
        default_factory=lambda: [0.68, 0.76, 0.88], min_length=3, max_length=3
    )
    fog_anisotropy: float = Field(default=0.45, ge=-0.9, le=0.9)
    fog_start_m: float = Field(default=0.0, ge=0.0)
    fog_end_m: float = Field(default=40.0, gt=0.0)


class MaterialSpec(_StrictModel):
    """Physically based, procedural, volumetric, or textured material definition."""

    id: str = Field(min_length=1)
    kind: MaterialKind = "pbr"
    base_color: list[float] = Field(
        default_factory=lambda: [0.7, 0.7, 0.7], min_length=3, max_length=3
    )
    secondary_color: list[float] | None = Field(default=None, min_length=3, max_length=3)
    metallic: float = Field(default=0.0, ge=0.0, le=1.0)
    roughness: float = Field(default=0.35, ge=0.0, le=1.0)
    ior: float = Field(default=1.5, ge=1.0, le=3.5)
    transmission: float = Field(default=0.0, ge=0.0, le=1.0)
    coat_weight: float = Field(default=0.0, ge=0.0, le=1.0)
    coat_roughness: float = Field(default=0.1, ge=0.0, le=1.0)
    subsurface_weight: float = Field(default=0.0, ge=0.0, le=1.0)
    emission_color: list[float] = Field(
        default_factory=lambda: [1.0, 1.0, 1.0], min_length=3, max_length=3
    )
    emission_strength: float = Field(default=0.0, ge=0.0)
    noise_scale: float = Field(default=8.0, gt=0.0)
    bump_strength: float = Field(default=0.2, ge=0.0, le=2.0)
    volume_density: float = Field(default=0.15, ge=0.0, le=200.0)
    volume_color: list[float] = Field(
        default_factory=lambda: [0.9, 0.92, 0.96], min_length=3, max_length=3
    )
    volume_anisotropy: float = Field(default=0.5, ge=-0.9, le=0.9)
    texture_asset_id: str | None = None
    texture_diffuse: str | None = None
    texture_roughness: str | None = None
    texture_normal: str | None = None
    texture_scale: float = Field(default=1.0, gt=0.0)


class WaveMotionSpec(_StrictModel):
    """Sinusoidal secondary motion (serpentine sway, floating, breathing)."""

    axis: AxisName = "z"
    amplitude: float = Field(default=0.15, ge=0.0)
    frequency: float = Field(default=1.0, ge=0.0)
    speed: float = Field(default=1.0, ge=0.0)
    phase_offset: float = 0.0


class ObjectSpec(_StrictModel):
    """General 3D object, imported mesh, curve tube, cloud volume, or scatter group."""

    id: str = Field(min_length=1)
    kind: ObjectKind = "cube"
    location: list[float] = Field(
        default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3
    )
    rotation_deg: list[float] = Field(
        default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3
    )
    scale: list[float] = Field(default_factory=lambda: [1.0, 1.0, 1.0], min_length=3, max_length=3)
    material: str | None = None
    parent: str | None = None
    cast_shadow: bool = True
    # Primitive geometry options
    size: float = Field(default=1.0, gt=0.0)
    radius: float = Field(default=0.5, gt=0.0)
    radius_minor: float = Field(default=0.15, gt=0.0)
    depth: float = Field(default=1.0, gt=0.0)
    segments: int = Field(default=48, ge=4, le=256)
    bevel_width: float = Field(default=0.0, ge=0.0)
    # Curve tube options (each point is [x, y, z] or [x, y, z, radius])
    points: list[list[float]] = Field(default_factory=list)
    curve_bevel_depth: float = Field(default=0.04, ge=0.0)
    curve_resolution: int = Field(default=16, ge=2, le=64)
    # 3D text options
    text: str | None = None
    font_size: float = Field(default=0.4, gt=0.0)
    extrude: float = Field(default=0.04, ge=0.0)
    # External mesh import options
    file_path: str | None = None
    model_asset_id: str | None = None
    normalize_height_m: float | None = Field(default=None, gt=0.0)
    ground_to_z: float | None = None
    # Scatter / instanced particle options (rain, dust, stars, debris)
    scatter_count: int = Field(default=0, ge=0, le=5000)
    scatter_bounds: list[list[float]] | None = None
    scatter_seed: int = 42
    scatter_shape: ScatterShape = "sphere"
    scatter_scale_range: list[float] = Field(
        default_factory=lambda: [0.01, 0.04], min_length=2, max_length=2
    )
    # Animation options
    animate_location: list[Keyframe] = Field(default_factory=list)
    animate_rotation_deg: list[Keyframe] = Field(default_factory=list)
    animate_scale: list[Keyframe] = Field(default_factory=list)
    wave_motion: WaveMotionSpec | None = None
    drift_velocity: list[float] | None = Field(default=None, min_length=3, max_length=3)

    @field_validator("scatter_bounds")
    @classmethod
    def _validate_bounds(cls, value: list[list[float]] | None) -> list[list[float]] | None:
        if value is None:
            return None
        if len(value) != 2 or any(len(corner) != 3 for corner in value):
            raise ValueError("scatter_bounds must be [[xmin, ymin, zmin], [xmax, ymax, zmax]]")
        return value


class LightSpec(_StrictModel):
    """Physical studio or natural light source."""

    id: str = Field(min_length=1)
    kind: LightKind = "area"
    location: list[float] = Field(
        default_factory=lambda: [2.0, -2.0, 3.0], min_length=3, max_length=3
    )
    target: list[float] | None = Field(default=None, min_length=3, max_length=3)
    rotation_deg: list[float] = Field(
        default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3
    )
    energy: float = Field(default=100.0, ge=0.0)
    temp_k: float | None = Field(default=None, ge=1000.0, le=20000.0)
    color: list[float] | None = Field(default=None, min_length=3, max_length=3)
    size_m: float = Field(default=1.0, gt=0.01)
    spot_size_deg: float = Field(default=45.0, gt=1.0, le=180.0)
    spot_blend: float = Field(default=0.35, ge=0.0, le=1.0)
    spread_deg: float = Field(default=110.0, gt=1.0, le=180.0)
    animate_location: list[Keyframe] = Field(default_factory=list)
    animate_energy: list[Keyframe] = Field(default_factory=list)


class TextOverlaySpec(_StrictModel):
    """Razor-sharp 2D title, caption, or PNG logo overlay composited outside 3D."""

    id: str = Field(min_length=1)
    text: str | None = None
    image_path: str | None = None
    start_s: float = Field(default=0.0, ge=0.0)
    end_s: float = Field(gt=0.0)
    position: OverlayPosition = "bottom"
    font_size: int = Field(default=44, ge=10, le=240)
    color: str = Field(default="#FFFFFF")
    bg_color: str | None = None
    padding_px: int = Field(default=18, ge=0, le=120)
    margin_px: int = Field(default=48, ge=0, le=400)
    fade_in_s: float = Field(default=0.25, ge=0.0)
    fade_out_s: float = Field(default=0.25, ge=0.0)

    @field_validator("end_s")
    @classmethod
    def _check_end_after_start(cls, value: float, info: Any) -> float:
        start = info.data.get("start_s", 0.0)
        if value <= start:
            raise ValueError(f"Overlay end_s ({value}) must be greater than start_s ({start})")
        return value


class AudioTrackSpec(_StrictModel):
    """Declarative 48 kHz audio timeline slot for TTS, recordings, music, and SFX."""

    id: str = Field(min_length=1)
    kind: AudioKind = "sfx"
    start_s: float = Field(default=0.0, ge=0.0)
    gain_db: float = Field(default=0.0, ge=-48.0, le=24.0)
    fade_in_s: float = Field(default=0.05, ge=0.0)
    fade_out_s: float = Field(default=0.1, ge=0.0)
    duck_under_voice: bool = False
    loop_to_duration: bool = False
    file_path: str | None = None
    text: str | None = None
    language: str = "en"
    voice: str | None = None


DragonPreset = Literal["golden_cloud_break", "storm_serpent_rim"]


class GeneralSceneConfig(_StrictModel):
    """Complete scene description supporting arbitrary subjects and styles."""

    world: WorldConfig = Field(default_factory=WorldConfig)
    materials: list[MaterialSpec] = Field(default_factory=list)
    objects: list[ObjectSpec] = Field(default_factory=list)
    lights: list[LightSpec] = Field(default_factory=list)
    overlays: list[TextOverlaySpec] = Field(default_factory=list)
    audio: list[AudioTrackSpec] = Field(default_factory=list)
    dragon_preset: DragonPreset | None = None


def get_scene_catalog() -> dict[str, Any]:
    """Return structured capability discovery data for humans and AI agents."""
    return {
        "schema_version": "2.0",
        "world": {
            "sky_presets": ["none", "nishita", "night", "studio"],
            "supports_hdri": True,
            "supports_distance_fog": True,
        },
        "materials": {
            "kinds": [
                "pbr",
                "glass",
                "metal",
                "emission",
                "volume",
                "procedural_wood",
                "procedural_stone",
                "procedural_scales",
            ],
            "supports_polyhaven_textures": True,
        },
        "objects": {
            "kinds": [
                "plane",
                "cube",
                "sphere",
                "cylinder",
                "cone",
                "torus",
                "curve_tube",
                "text_3d",
                "mesh_file",
                "volumetric_cloud",
                "scatter",
            ],
            "scatter_shapes": ["sphere", "cube", "streak"],
            "supported_mesh_formats": [".glb", ".gltf", ".obj", ".fbx"],
            "supports_parenting": True,
            "supports_keyframes": True,
            "supports_wave_motion": True,
            "supports_drift_velocity": True,
        },
        "lights": {
            "kinds": ["area", "sun", "spot", "point"],
            "supports_blackbody_kelvin": True,
            "supports_keyframes": True,
        },
        "camera": {
            "supports_start_end_push": True,
            "supports_keyframes": ["animate_location", "animate_target", "animate_lens_mm"],
            "supports_physical_dof": True,
        },
        "overlays": {
            "positions": ["center", "top", "bottom", "top_left", "bottom_left", "bottom_right"],
            "supports_text": True,
            "supports_png_logo": True,
            "supports_fade": True,
        },
        "audio": {
            "kinds": ["tts", "recording", "music", "sfx"],
            "sample_rate_hz": 48000,
            "supports_music_ducking": True,
        },
        "easing_modes": ["linear", "smoothstep", "ease_in", "ease_out"],
        "schema_notes": {
            "keyframe_format": {
                "t": "float seconds >= 0",
                "value": "float or [x, y, z]",
                "easing": "smoothstep",
            },
            "scatter_bounds_format": "[[xmin, ymin, zmin], [xmax, ymax, zmax]]",
            "grade_glare_mix_range": [0.0, 0.5],
        },
    }
