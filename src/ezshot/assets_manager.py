# SPDX-License-Identifier: Apache-2.0
"""Fetch verified CC0 assets from Poly Haven and write exact license credits."""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

AssetKind = Literal["hdri", "texture", "model"]
POLYHAVEN_API = "https://api.polyhaven.com"
USER_AGENT = "EzShot/0.2 (CC0 asset fetcher)"


class AssetSpec(BaseModel):
    """Asset entry to fetch from Poly Haven."""

    asset_id: str
    kind: AssetKind
    resolution: str = "2k"
    purpose: str


class AssetCredit(BaseModel):
    """Provenance and license record for a downloaded CC0 asset."""

    asset_id: str
    name: str
    kind: AssetKind
    authors: list[str] = Field(default_factory=list)
    license: str = "CC0-1.0"
    source_url: str
    purpose: str
    files: dict[str, str] = Field(default_factory=dict)


TEA_SHOT_CC0_ASSETS: list[AssetSpec] = [
    AssetSpec(
        asset_id="comfy_cafe",
        kind="hdri",
        resolution="2k",
        purpose="Warm sunlit interior HDRI for glass reflections and ambient fill",
    ),
    AssetSpec(
        asset_id="brown_planks_09",
        kind="texture",
        resolution="2k",
        purpose="Worn wood plank photo texture set (diffuse, roughness, normal)",
    ),
    AssetSpec(
        asset_id="clay_plaster",
        kind="texture",
        resolution="1k",
        purpose="Natural plaster photo texture for soft-focus room background wall",
    ),
    AssetSpec(
        asset_id="ceramic_vase_02",
        kind="model",
        resolution="1k",
        purpose="Ceramic background prop for realistic room depth and bokeh",
    ),
    AssetSpec(
        asset_id="potted_plant_02",
        kind="model",
        resolution="1k",
        purpose="Small plant background prop for warm sunlit interior depth",
    ),
]


def _http_get_json(url: str) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _download_file(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file() and dest.stat().st_size > 0:
        return dest
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        dest.write_bytes(resp.read())
    return dest


def _extract_authors(info: dict[str, Any]) -> list[str]:
    raw = info.get("authors", {})
    if isinstance(raw, dict):
        return sorted(str(k) for k in raw)
    if isinstance(raw, list):
        return [str(k) for k in raw]
    return []


def fetch_polyhaven_asset(
    spec: AssetSpec,
    cache_dir: Path,
    *,
    json_fetcher: Any = _http_get_json,
    file_downloader: Any = _download_file,
) -> AssetCredit:
    """Download one Poly Haven CC0 asset into cache_dir/asset_id/ and return credit info."""
    info = json_fetcher(f"{POLYHAVEN_API}/info/{spec.asset_id}")
    files_meta = json_fetcher(f"{POLYHAVEN_API}/files/{spec.asset_id}")

    asset_dir = cache_dir / spec.asset_id
    downloaded: dict[str, str] = {}

    if spec.kind == "hdri":
        hdri_res = files_meta["hdri"][spec.resolution]
        fmt = "hdr" if "hdr" in hdri_res else next(iter(hdri_res))
        url = hdri_res[fmt]["url"]
        dest = asset_dir / Path(url.split("?")[0]).name
        file_downloader(url, dest)
        downloaded["hdri"] = str(dest.resolve())

    elif spec.kind == "texture":
        for key, candidates in (
            ("diffuse", ("Diffuse", "diff", "col")),
            ("roughness", ("Rough", "rough")),
            ("normal", ("nor_gl", "Normal")),
        ):
            block = next((files_meta[c] for c in candidates if c in files_meta), None)
            if not block:
                continue
            res_block = block.get(spec.resolution) or block.get("1k") or next(iter(block.values()))
            fmt = "jpg" if "jpg" in res_block else ("png" if "png" in res_block else None)
            if not fmt:
                continue
            url = res_block[fmt]["url"]
            dest = asset_dir / Path(url.split("?")[0]).name
            file_downloader(url, dest)
            downloaded[key] = str(dest.resolve())

    elif spec.kind == "model":
        gltf_res = files_meta["gltf"][spec.resolution]["gltf"]
        main_url = gltf_res["url"]
        main_dest = asset_dir / Path(main_url.split("?")[0]).name
        file_downloader(main_url, main_dest)
        downloaded["gltf"] = str(main_dest.resolve())
        for rel_path, inc in gltf_res.get("include", {}).items():
            inc_dest = asset_dir / rel_path
            file_downloader(inc["url"], inc_dest)

    return AssetCredit(
        asset_id=spec.asset_id,
        name=str(info.get("name", spec.asset_id)),
        kind=spec.kind,
        authors=_extract_authors(info),
        license="CC0-1.0",
        source_url=f"https://polyhaven.com/a/{spec.asset_id}",
        purpose=spec.purpose,
        files=downloaded,
    )


def write_credits_markdown(credits: list[AssetCredit], output_path: Path) -> None:
    """Write CREDITS.md listing every downloaded CC0 asset and author."""
    lines = [
        "# Asset Credits",
        "",
        "All downloaded environment textures, HDRIs, and 3D models cached locally",
        "by EzShot are listed below with exact author and license information.",
        "",
        "Downloaded files are stored locally under `.ezshot_cache/assets/` and are",
        "not committed to Git.",
        "",
        "| Asset | Type | Author(s) | License | Source | Purpose |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for item in credits:
        authors = ", ".join(item.authors) if item.authors else "Poly Haven Contributors"
        lines.append(
            f"| `{item.asset_id}` ({item.name}) | {item.kind} | {authors} | "
            f"`{item.license}` | [Source]({item.source_url}) | {item.purpose} |"
        )
    lines.append("")
    output_path.write_text("\n".join(lines), encoding="utf-8")


def _load_manifest_dict(manifest_path: Path) -> dict[str, Any]:
    if not manifest_path.is_file():
        return {}
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def fetch_polyhaven_by_id(
    repo_root: Path,
    asset_id: str,
    kind: AssetKind,
    resolution: str = "2k",
    purpose: str = "User scene asset",
) -> AssetCredit:
    """Fetch one Poly Haven CC0 asset, merge into manifest.json, and update CREDITS.md."""
    cache_dir = repo_root / ".ezshot_cache" / "assets"
    cache_dir.mkdir(parents=True, exist_ok=True)
    spec = AssetSpec(asset_id=asset_id, kind=kind, resolution=resolution, purpose=purpose)
    credit = fetch_polyhaven_asset(spec, cache_dir)

    manifest_path = cache_dir / "manifest.json"
    merged = _load_manifest_dict(manifest_path)
    merged[asset_id] = credit.model_dump()
    manifest_path.write_text(json.dumps(merged, indent=2), encoding="utf-8")

    credits = [AssetCredit.model_validate(entry) for entry in merged.values()]
    write_credits_markdown(credits, repo_root / "CREDITS.md")
    return credit


def fetch_tea_shot_assets(
    repo_root: Path,
    specs: list[AssetSpec] | None = None,
) -> dict[str, AssetCredit]:
    """Download the legacy tea-shot CC0 bundle and update CREDITS.md."""
    cache_dir = repo_root / ".ezshot_cache" / "assets"
    cache_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = cache_dir / "manifest.json"
    merged = _load_manifest_dict(manifest_path)
    bundle: dict[str, AssetCredit] = {}
    for spec in specs or TEA_SHOT_CC0_ASSETS:
        credit = fetch_polyhaven_asset(spec, cache_dir)
        bundle[spec.asset_id] = credit
        merged[spec.asset_id] = credit.model_dump()

    manifest_path.write_text(json.dumps(merged, indent=2), encoding="utf-8")
    credits = [AssetCredit.model_validate(entry) for entry in merged.values()]
    write_credits_markdown(credits, repo_root / "CREDITS.md")
    return bundle


def load_all_cached_assets(repo_root: Path) -> dict[str, dict[str, str]]:
    """Return {asset_id: files_dict} across manifest.json and legacy tea manifest."""
    cache_dir = repo_root / ".ezshot_cache" / "assets"
    combined: dict[str, Any] = {}
    for name in ("tea_shot_manifest.json", "manifest.json"):
        path = cache_dir / name
        if path.is_file():
            combined.update(json.loads(path.read_text(encoding="utf-8")))

    result: dict[str, dict[str, str]] = {}
    for asset_id, entry in combined.items():
        files = entry.get("files", {})
        if files and all(Path(p).is_file() for p in files.values()):
            result[asset_id] = files
    return result


def load_cached_tea_assets(repo_root: Path) -> dict[str, dict[str, str]]:
    """Compatibility wrapper returning all locally cached verified assets."""
    return load_all_cached_assets(repo_root)
