# SPDX-License-Identifier: Apache-2.0
"""Verify brand color palette, required logo assets, and prose writing rules."""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ALLOWED_HEX = {"#000000", "#FFFFFF", "#FF0000"}
HEX_RE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
MEDIA_SUFFIXES = {".gif", ".jpeg", ".jpg", ".mov", ".mp4", ".png", ".webm", ".webp"}


def _strip_code(markdown: str) -> str:
    no_fences = re.sub(r"```.*?```", "", markdown, flags=re.DOTALL)
    return re.sub(r"`[^`]*`", "", no_fences)


def test_brand_assets_exist_and_samples_removed() -> None:
    expected = [
        REPO_ROOT / "assets" / "ezshot-logo-original.png",
        REPO_ROOT / "assets" / "ezshot-logo-light.svg",
        REPO_ROOT / "assets" / "ezshot-logo-dark.svg",
    ]
    for path in expected:
        assert path.is_file(), f"Missing required brand asset: {path.relative_to(REPO_ROOT)}"
    media = [p for p in (REPO_ROOT / "examples").rglob("*") if p.suffix.lower() in MEDIA_SUFFIXES]
    assert not media, f"Sample media must stay out of examples/: {media}"
    assert not (REPO_ROOT / "assets" / "sample-tea-option-a.png").exists()


def test_readme_uses_original_logo_without_sample_images() -> None:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "assets/ezshot-logo-original.png" in readme
    assert "sample-tea" not in readme.lower()


def test_svgs_use_only_black_white_and_red() -> None:
    svg_files = sorted((REPO_ROOT / "assets").rglob("*.svg"))
    assert svg_files, "No SVG files found in assets/"
    for svg in svg_files:
        text = svg.read_text(encoding="utf-8")
        low = text.lower()
        assert "lineargradient" not in low, f"Gradient forbidden in {svg}"
        assert "radialgradient" not in low, f"Gradient forbidden in {svg}"
        assert "opacity" not in low, f"Opacity forbidden in {svg}"
        found = {m.upper() for m in HEX_RE.findall(text)}
        bad = found - ALLOWED_HEX
        assert not bad, f"Disallowed colors {sorted(bad)} in {svg.relative_to(REPO_ROOT)}"


def test_docs_follow_dash_rules() -> None:
    for doc_name in ("README.md", "AGENTS.md", "PROGRESS.md"):
        prose = _strip_code((REPO_ROOT / doc_name).read_text(encoding="utf-8"))
        assert "\u2014" not in prose, f"Em dash found in {doc_name}"
        assert "\u2013" not in prose, f"En dash found in {doc_name}"
        for line in prose.splitlines():
            stripped = line.strip()
            if stripped == "---":
                continue
            assert "--" not in line, f"Double dash found in {doc_name}: {line}"
