# SPDX-License-Identifier: Apache-2.0
"""Tests for Poly Haven CC0 asset provenance and credits generation (mocked)."""

from __future__ import annotations

from pathlib import Path

from ezshot.assets_manager import (
    AssetSpec,
    fetch_polyhaven_asset,
    write_credits_markdown,
)


def test_fetch_polyhaven_texture_and_write_credits(tmp_path: Path) -> None:
    def fake_json(url: str) -> dict:
        if "/info/" in url:
            return {"name": "Brown Planks 09", "authors": {"Alice": "All"}}
        return {
            "Diffuse": {"2k": {"jpg": {"url": "https://dl.example/wood_diff.jpg"}}},
            "Rough": {"2k": {"jpg": {"url": "https://dl.example/wood_rough.jpg"}}},
            "nor_gl": {"2k": {"jpg": {"url": "https://dl.example/wood_nor.jpg"}}},
        }

    def fake_download(url: str, dest: Path) -> Path:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"ok")
        return dest

    spec = AssetSpec(
        asset_id="brown_planks_09",
        kind="texture",
        resolution="2k",
        purpose="Table wood texture",
    )
    credit = fetch_polyhaven_asset(
        spec, tmp_path / "cache", json_fetcher=fake_json, file_downloader=fake_download
    )
    assert credit.license == "CC0-1.0"
    assert credit.authors == ["Alice"]
    assert set(credit.files.keys()) == {"diffuse", "roughness", "normal"}

    credits_md = tmp_path / "CREDITS.md"
    write_credits_markdown([credit], credits_md)
    text = credits_md.read_text(encoding="utf-8")
    assert "brown_planks_09" in text
    assert "CC0-1.0" in text
    assert "Alice" in text
