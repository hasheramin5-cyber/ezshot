# SPDX-License-Identifier: Apache-2.0
"""Verify website color palette, privacy, secrets, media rules, and writing rules."""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = REPO_ROOT / "docs"
ALLOWED_HEX = {"#000000", "#FFFFFF", "#FF0000"}
HEX_RE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")

SECRET_PATTERNS = [
    re.compile(r"gho_[A-Za-z0-9]{10,}"),
    re.compile(r"ghp_[A-Za-z0-9]{10,}"),
    re.compile(r"sk-[A-Za-z0-9]{16,}"),
    re.compile(r"AIza[A-Za-z0-9_-]{20,}"),
    re.compile(r"BEGIN PRIVATE KEY"),
]

PERSONAL_PATH_PATTERNS = [
    re.compile(r"C:\\Users\\", re.IGNORECASE),
    re.compile(r"C:/Users/", re.IGNORECASE),
    re.compile(r"/Users/"),
    re.compile(r"Desktop\\Github", re.IGNORECASE),
    re.compile(r"AppData", re.IGNORECASE),
]


def test_website_hero_logo_and_no_draft_renders() -> None:
    assert (DOCS_DIR / "assets" / "ezshot-logo-original.png").is_file()
    assert not (DOCS_DIR / "assets" / "renders").exists()
    html = (DOCS_DIR / "index.html").read_text(encoding="utf-8")
    assert "./assets/ezshot-logo-original.png" in html
    assert "renders/" not in html


def test_website_files_use_only_black_white_and_red() -> None:
    targets = [
        DOCS_DIR / "index.html",
        DOCS_DIR / "styles.css",
        *sorted((DOCS_DIR / "assets").glob("*.svg")),
    ]
    for path in targets:
        text = path.read_text(encoding="utf-8")
        low = text.lower()
        assert "rgba(" not in low, f"rgba() forbidden in {path.relative_to(REPO_ROOT)}"
        assert "linear-gradient" not in low, f"gradient forbidden in {path.relative_to(REPO_ROOT)}"
        assert "radial-gradient" not in low, f"gradient forbidden in {path.relative_to(REPO_ROOT)}"
        assert "lineargradient" not in low, f"gradient forbidden in {path.relative_to(REPO_ROOT)}"
        found = {m.upper() for m in HEX_RE.findall(text)}
        bad = found - ALLOWED_HEX
        assert not bad, f"Disallowed colors {sorted(bad)} in {path.relative_to(REPO_ROOT)}"


def test_website_has_no_secrets_or_personal_paths() -> None:
    for path in sorted(DOCS_DIR.rglob("*")):
        if not path.is_file() or path.suffix.lower() in {".png", ".jpg", ".webp"}:
            continue
        text = path.read_text(encoding="utf-8")
        for pat in SECRET_PATTERNS:
            assert not pat.search(text), f"Possible secret in {path.relative_to(REPO_ROOT)}"
        for pat in PERSONAL_PATH_PATTERNS:
            assert not pat.search(text), f"Personal path in {path.relative_to(REPO_ROOT)}"


def test_website_follows_dash_rules() -> None:
    for path in (DOCS_DIR / "index.html", DOCS_DIR / "styles.css", DOCS_DIR / "app.js"):
        text = path.read_text(encoding="utf-8")
        assert "\u2014" not in text, f"Em dash found in {path.relative_to(REPO_ROOT)}"
        assert "\u2013" not in text, f"En dash found in {path.relative_to(REPO_ROOT)}"
