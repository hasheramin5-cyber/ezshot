# SPDX-License-Identifier: Apache-2.0
"""Tests for the general scene schema, catalog, and 2D overlay compositor."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from ezshot.overlays import (
    apply_overlays_to_image,
    apply_overlays_to_video,
    compute_overlay_alpha,
    render_overlay_layer,
)
from ezshot.paths import find_ffmpeg_executable
from ezshot.scene import (
    GeneralSceneConfig,
    Keyframe,
    ObjectSpec,
    TextOverlaySpec,
    get_scene_catalog,
)


def test_scene_catalog_lists_core_capabilities() -> None:
    cat = get_scene_catalog()
    assert "curve_tube" in cat["objects"]["kinds"]
    assert "mesh_file" in cat["objects"]["kinds"]
    assert "procedural_scales" in cat["materials"]["kinds"]
    assert "tts" in cat["audio"]["kinds"]


def test_object_spec_validates_scatter_bounds() -> None:
    good = ObjectSpec(
        id="rain",
        kind="scatter",
        scatter_count=200,
        scatter_shape="streak",
        scatter_bounds=[[-5, -5, 0], [5, 5, 6]],
        drift_velocity=[0.0, 0.0, -4.0],
    )
    assert good.scatter_shape == "streak"

    with pytest.raises(ValueError, match="scatter_bounds"):
        ObjectSpec(id="bad", kind="scatter", scatter_bounds=[[0, 0, 0]])


def test_overlay_alpha_and_still_composite(tmp_path: Path) -> None:
    ov = TextOverlaySpec(
        id="t1",
        text="TEST TITLE",
        start_s=0.5,
        end_s=2.0,
        position="center",
        font_size=40,
        color="#FFFFFF",
        bg_color="#FF0000",
        fade_in_s=0.5,
        fade_out_s=0.5,
    )
    assert compute_overlay_alpha(ov, 0.2) == 0.0
    assert compute_overlay_alpha(ov, 0.75) == pytest.approx(0.5)
    assert compute_overlay_alpha(ov, 1.2) == 1.0
    assert compute_overlay_alpha(ov, 2.5) == 0.0

    layer = render_overlay_layer(ov, 320, 180, alpha_factor=1.0)
    assert layer.size == (320, 180)
    assert layer.getchannel("A").getextrema()[1] > 200

    img_path = tmp_path / "frame.png"
    Image.new("RGB", (320, 180), (10, 15, 25)).save(img_path)
    apply_overlays_to_image(img_path, [ov], at_seconds=1.2)
    out = Image.open(img_path)
    px = out.getpixel((160, 90))
    assert px != (10, 15, 25)


def test_overlay_video_composite_with_ffmpeg(tmp_path: Path) -> None:
    ffmpeg = find_ffmpeg_executable("ffmpeg")
    if not ffmpeg:
        pytest.skip("ffmpeg not installed on this runner")

    import subprocess

    raw_mp4 = tmp_path / "raw.mp4"
    out_mp4 = tmp_path / "out.mp4"
    subprocess.run(
        [
            str(ffmpeg),
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=black:s=320x180:r=10:d=1",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(raw_mp4),
        ],
        check=True,
        capture_output=True,
    )
    ov = TextOverlaySpec(
        id="cap",
        text="HELLO",
        start_s=0.1,
        end_s=0.9,
        position="bottom",
        color="#FFFFFF",
        bg_color="#FF0000",
        fade_in_s=0.1,
        fade_out_s=0.1,
    )
    apply_overlays_to_video(raw_mp4, out_mp4, [ov], width=320, height=180, ffmpeg_bin=ffmpeg)
    assert out_mp4.is_file() and out_mp4.stat().st_size > 0


def test_keyframes_round_trip() -> None:
    cfg = GeneralSceneConfig(
        objects=[
            ObjectSpec(
                id="orb",
                kind="sphere",
                animate_location=[
                    Keyframe(t=0.0, value=[0.0, 0.0, 0.5], easing="smoothstep"),
                    Keyframe(t=2.0, value=[1.0, 0.0, 1.5], easing="linear"),
                ],
            )
        ]
    )
    assert cfg.objects[0].animate_location[1].t == 2.0
