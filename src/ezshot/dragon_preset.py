# SPDX-License-Identifier: Apache-2.0
"""Showcase presets for the Artec 3D 'Dragon with pearl' (deep red, black, white)."""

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
    """Return a validated FilmProject matching EzShot's deep-red, black, and white palette."""
    objects: list[ObjectSpec] = []
    if external_mesh_path is not None:
        objects.append(
            ObjectSpec(
                id="dragon_external_hero",
                kind="mesh_file",
                file_path=str(external_mesh_path),
                normalize_height_m=3.2,
                ground_to_z=0.0,
            )
        )

    if preset == "storm_serpent_rim":
        # Wide full-statue showcase: uncropped pearl top, obsidian reflection floor, dark mist.
        camera = CameraConfig(
            lens_mm=46.0,
            f_stop=4.0,
            start_pos=[5.65, -5.45, 1.98],
            end_pos=[5.25, -5.05, 1.95],
            target=[0.05, 0.05, 1.56],
        )
        world = WorldConfig(
            sky_preset="none",
            background_color=[0.002, 0.002, 0.003],
            background_strength=0.05,
            fog_density=0.0,
        )
        lights = [
            LightSpec(
                id="showcase_white_rim_left",
                kind="area",
                location=[-4.0, 2.0, 3.8],
                target=[0.0, -0.1, 1.7],
                energy=135.0,
                color=[1.0, 1.0, 1.0],
                size_m=2.8,
                spread_deg=48.0,
            ),
            LightSpec(
                id="showcase_white_key",
                kind="area",
                location=[4.2, -2.5, 4.1],
                target=[0.05, -0.1, 1.8],
                energy=95.0,
                color=[1.0, 0.98, 0.98],
                size_m=2.4,
                spread_deg=60.0,
            ),
            LightSpec(
                id="showcase_crimson_under",
                kind="area",
                location=[0.8, -3.4, 0.65],
                target=[-0.05, 0.0, 1.4],
                energy=75.0,
                color=[1.0, 0.015, 0.01],
                size_m=3.2,
                spread_deg=90.0,
            ),
            LightSpec(
                id="showcase_pearl_glow",
                kind="point",
                location=[0.46, 0.31, 3.04],
                energy=14.0,
                color=[1.0, 1.0, 1.0],
                size_m=0.18,
            ),
        ]
        grade = ColorGradeConfig(
            view_transform="AgX",
            look="AgX - High Contrast",
            exposure=-0.55,
        )
        name = "dragon_showcase_wide"
        desc = "Full coiled Artec 3D dragon and glowing white pearl in deep red, black, and white."
    else:
        # Close-medium hero 3/4 portrait: roaring head, white pearl, whiskers, carved scales.
        camera = CameraConfig(
            lens_mm=65.0,
            f_stop=3.5,
            start_pos=[2.85, -2.60, 2.75],
            end_pos=[2.60, -2.36, 2.72],
            target=[0.04, -0.18, 2.66],
        )
        world = WorldConfig(
            sky_preset="none",
            background_color=[0.002, 0.002, 0.003],
            background_strength=0.05,
            fog_density=0.0,
        )
        lights = [
            LightSpec(
                id="showcase_white_rim",
                kind="area",
                location=[-3.4, 1.8, 3.6],
                target=[0.0, -0.18, 2.68],
                energy=145.0,
                color=[1.0, 1.0, 1.0],
                size_m=2.2,
                spread_deg=44.0,
            ),
            LightSpec(
                id="showcase_white_key",
                kind="area",
                location=[3.2, -2.4, 3.9],
                target=[-0.05, -0.18, 2.66],
                energy=88.0,
                color=[1.0, 0.99, 0.99],
                size_m=2.0,
                spread_deg=54.0,
            ),
            LightSpec(
                id="showcase_crimson_back",
                kind="area",
                location=[-1.8, 2.8, 2.1],
                target=[0.05, -0.15, 2.5],
                energy=125.0,
                color=[1.0, 0.01, 0.008],
                size_m=3.0,
                spread_deg=68.0,
            ),
            LightSpec(
                id="showcase_crimson_fill",
                kind="area",
                location=[1.4, -2.9, 1.55],
                target=[-0.2, -0.18, 2.55],
                energy=42.0,
                color=[1.0, 0.015, 0.01],
                size_m=2.4,
                spread_deg=85.0,
            ),
            LightSpec(
                id="showcase_pearl_glow",
                kind="point",
                location=[0.46, 0.31, 3.04],
                energy=16.0,
                color=[1.0, 1.0, 1.0],
                size_m=0.16,
            ),
        ]
        grade = ColorGradeConfig(
            view_transform="AgX",
            look="AgX - High Contrast",
            exposure=-0.50,
        )
        name = "dragon_showcase_hero"
        desc = (
            "Hero 3/4 portrait of Artec 3D roaring dragon and pearl in deep red, black, and white."
        )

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
