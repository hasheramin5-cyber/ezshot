# SPDX-License-Identifier: Apache-2.0
"""Declarative presets for the hybrid Chinese dragon (loong) benchmark stills."""

from __future__ import annotations

from pathlib import Path

from ezshot.project import CameraConfig, ColorGradeConfig, FilmProject, OutputConfig
from ezshot.scene import (
    DragonPreset,
    GeneralSceneConfig,
    LightSpec,
    ObjectSpec,
    WorldConfig,
)


def build_dragon_project(
    preset: DragonPreset = "golden_cloud_break",
    external_mesh_path: Path | None = None,
) -> FilmProject:
    """Return a validated FilmProject for the Chinese dragon benchmark."""
    objects: list[ObjectSpec] = []
    if external_mesh_path is not None:
        objects.append(
            ObjectSpec(
                id="dragon_external_hero",
                kind="mesh_file",
                file_path=str(external_mesh_path),
                normalize_height_m=4.0,
                ground_to_z=0.0,
            )
        )

    if preset == "storm_serpent_rim":
        camera = CameraConfig(
            lens_mm=42.0,
            f_stop=3.5,
            start_pos=[6.4, -3.2, 2.75],
            end_pos=[5.8, -2.8, 2.8],
            target=[-0.6, 1.85, 2.25],
        )
        world = WorldConfig(
            hdri_asset_id="the_sky_is_on_fire",
            hdri_strength=0.09,
            hdri_rotation_deg=210.0,
            background_color=[0.008, 0.012, 0.024],
            background_strength=0.08,
            fog_density=0.0,
        )
        lights = [
            LightSpec(
                id="dragon_crimson_rim",
                kind="area",
                location=[-5.8, 5.2, 4.2],
                target=[-0.2, 1.2, 2.3],
                energy=820.0,
                temp_k=2400.0,
                size_m=4.0,
                spread_deg=55.0,
            ),
            LightSpec(
                id="dragon_storm_key",
                kind="area",
                location=[4.2, -3.6, 5.8],
                target=[-0.2, 1.2, 2.2],
                energy=240.0,
                temp_k=7800.0,
                size_m=4.2,
                spread_deg=90.0,
            ),
            LightSpec(
                id="dragon_ember_under",
                kind="area",
                location=[1.8, -1.8, 0.4],
                target=[-0.2, 0.8, 2.4],
                energy=110.0,
                temp_k=3000.0,
                size_m=3.2,
                spread_deg=95.0,
            ),
        ]
        grade = ColorGradeConfig(
            view_transform="AgX",
            look="AgX - High Contrast",
            exposure=-0.35,
        )
        name = "dragon_storm_serpent_rim"
        desc = (
            "Wide serpentine Chinese dragon (loong) coiling through storm clouds "
            "with crimson/gold rim light."
        )
    else:
        # Dramatic 3/4 side profile showcasing snout, jaw, molten eye, antlers, mane, whiskers.
        camera = CameraConfig(
            lens_mm=65.0,
            f_stop=2.8,
            start_pos=[3.65, -2.05, 2.55],
            end_pos=[3.35, -1.85, 2.52],
            target=[-0.25, 0.15, 2.42],
        )
        world = WorldConfig(
            hdri_asset_id="the_sky_is_on_fire",
            hdri_strength=0.11,
            hdri_rotation_deg=200.0,
            background_color=[0.012, 0.016, 0.028],
            background_strength=0.10,
            fog_density=0.0,
        )
        lights = [
            LightSpec(
                id="dragon_golden_back_rim",
                kind="area",
                location=[-4.4, 2.4, 3.8],
                target=[0.0, 0.1, 2.45],
                energy=780.0,
                temp_k=3200.0,
                size_m=3.2,
                spread_deg=52.0,
            ),
            LightSpec(
                id="dragon_key_sculpt",
                kind="area",
                location=[3.2, -3.2, 4.4],
                target=[-0.1, 0.0, 2.42],
                energy=260.0,
                temp_k=4800.0,
                size_m=2.6,
                spread_deg=80.0,
            ),
            LightSpec(
                id="dragon_cool_sky_fill",
                kind="area",
                location=[-2.2, -4.2, 2.8],
                target=[0.0, 0.0, 2.38],
                energy=65.0,
                temp_k=9000.0,
                size_m=4.0,
                spread_deg=115.0,
            ),
        ]
        grade = ColorGradeConfig(
            view_transform="AgX",
            look="AgX - High Contrast",
            exposure=-0.25,
        )
        name = "dragon_golden_cloud_break"
        desc = "3/4 close-medium Chinese dragon (loong) portrait with golden cloud-break rim light."

    return FilmProject(
        name=name,
        description=desc,
        output=OutputConfig(fps=24, duration_seconds=5.0, aspect_ratio="16:9", chunk_seconds=2.5),
        camera=camera,
        scene=GeneralSceneConfig(
            world=world,
            objects=objects,
            lights=lights,
            dragon_preset=preset,
        ),
        grade=grade,
    )
