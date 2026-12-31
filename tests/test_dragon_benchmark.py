# SPDX-License-Identifier: Apache-2.0
"""Tests for the Chinese dragon benchmark presets and clean-site media policy."""

from __future__ import annotations

from pathlib import Path

from ezshot.dragon_preset import build_dragon_project

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_dragon_presets_validate() -> None:
    p1 = build_dragon_project("golden_cloud_break")
    assert p1.scene.dragon_preset == "golden_cloud_break"
    assert p1.scene.world.sky_preset == "none"
    assert len(p1.scene.lights) >= 4

    p2 = build_dragon_project("storm_serpent_rim")
    assert p2.scene.dragon_preset == "storm_serpent_rim"
    assert p2.name != p1.name


def test_credits_and_skill_guides_exist() -> None:
    credits = (REPO_ROOT / "CREDITS.md").read_text(encoding="utf-8")
    assert "Artec 3D" in credits
    assert "CC-BY-4.0" in credits

    refs = REPO_ROOT / ".agents" / "skills" / "ezshot" / "references"
    for name in (
        "models_and_scans.md",
        "lighting_and_palette.md",
        "materials_and_scales.md",
        "camera_and_motion.md",
        "mist_and_sound.md",
        "common_mistakes.md",
    ):
        assert (refs / name).is_file(), f"Missing skill guide: {name}"
    preset = (
        REPO_ROOT / ".agents" / "skills" / "ezshot" / "presets" / "showcase_red_black_white.yaml"
    )
    assert preset.is_file()


def test_dragon_external_mesh_option() -> None:
    fake_glb = Path("dragon.glb")
    proj = build_dragon_project("golden_cloud_break", external_mesh_path=fake_glb)
    assert len(proj.scene.objects) == 1
    assert proj.scene.objects[0].id == "dragon_external_hero"
    assert proj.scene.objects[0].kind == "mesh_file"


def test_readme_and_site_keep_zero_sample_media() -> None:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    html = (REPO_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert "dragon_still" not in readme.lower()
    assert "dragon_still" not in html.lower()
    assert "<video" not in html.lower()
