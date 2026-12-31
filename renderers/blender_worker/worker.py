# SPDX-License-Identifier: GPL-3.0-or-later
"""Standalone Blender subprocess worker for EzShot.

This file imports Blender's Python API (`bpy`) and is therefore licensed under
the GNU General Public License v3.0 or later (see ./LICENSE). It communicates
with the Apache-2.0 EzShot core solely via JSON files on disk.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import bpy

# Ensure sibling modules are importable when Blender runs this script via --python.
_WORKER_DIR = str(Path(__file__).resolve().parent)
if _WORKER_DIR not in sys.path:
    sys.path.insert(0, _WORKER_DIR)


def _parse_args() -> argparse.Namespace:
    argv = sys.argv
    script_args = argv[argv.index("--") + 1 :] if "--" in argv else []
    parser = argparse.ArgumentParser(description="EzShot GPL-3.0-or-later Blender worker")
    parser.add_argument("--mode", choices=["probe", "still", "chunk"], required=True)
    parser.add_argument("--spec", help="Input JSON spec file path (required for still/chunk)")
    parser.add_argument("--out", required=True, help="Output JSON file path")
    return parser.parse_args(script_args)


def _collect_probe() -> dict[str, object]:
    from device_manager import probe_available_backends, select_best_backend

    engine_ids = {
        getattr(engine, "bl_idname", None) for engine in bpy.types.RenderEngine.__subclasses__()
    }
    cycles_available = "CYCLES" in engine_ids or hasattr(bpy.context.scene, "cycles")

    devices: list[dict[str, object]] = []
    available = probe_available_backends() if cycles_available else {}
    chosen = select_best_backend(available, preference="auto")
    for backend, dev_list in available.items():
        for dev in dev_list:
            devices.append(
                {
                    "name": str(dev["name"]),
                    "device_type": str(backend),
                    "use": backend == chosen["backend"],
                }
            )
    if not devices:
        devices.append({"name": "CPU", "device_type": "CPU", "use": True})

    return {
        "worker_name": "ezshot-blender-worker",
        "worker_license": "GPL-3.0-or-later",
        "blender_version": str(bpy.app.version_string),
        "blender_version_tuple": [int(v) for v in bpy.app.version[:3]],
        "cycles_available": bool(cycles_available),
        "compute_devices": devices,
        "selected_backend": chosen["backend"],
        "selected_device": chosen["device"],
    }


def _render_still(spec_path: Path) -> dict[str, object]:
    from scene_builder import build_scene

    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    project = spec["project"]
    profile = spec["profile"]
    at_seconds = float(spec["at_seconds"])
    output_png = Path(spec["output_png"])
    output_png.parent.mkdir(parents=True, exist_ok=True)

    fps = int(project["output"]["fps"])
    frame_index = max(1, round(at_seconds * fps) + 1)

    t0 = time.perf_counter()
    scene = build_scene(project, profile, at_seconds, assets=spec.get("assets") or {})
    device_info = scene.get("_ezshot_device_info", {"device": "CPU", "backend": "CPU"})
    scene.render.filepath = str(output_png)
    bpy.ops.render.render(write_still=True)
    elapsed = time.perf_counter() - t0

    return {
        "output_png": str(output_png),
        "width": int(profile["width"]),
        "height": int(profile["height"]),
        "samples": int(profile["samples"]),
        "at_seconds": at_seconds,
        "frame_index": frame_index,
        "elapsed_seconds": round(elapsed, 3),
        "blender_version": str(bpy.app.version_string),
        "engine": str(scene.render.engine),
        "compute_device": str(device_info["device"]),
        "compute_backend": str(device_info["backend"]),
    }


def _render_chunk(spec_path: Path) -> dict[str, object]:
    from scene_builder import build_scene, update_scene_for_time

    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    project = spec["project"]
    profile = spec["profile"]
    frame_start = int(spec["frame_start"])
    frame_end = int(spec["frame_end"])
    output_dir = Path(spec["output_dir"])
    output_dir.mkdir(parents=True, exist_ok=True)
    fps = int(project["output"]["fps"])
    assets = spec.get("assets") or {}

    rendered_files: list[str] = []
    t0 = time.perf_counter()
    first_time = (frame_start - 1) / float(fps)
    scene = build_scene(project, profile, first_time, assets=assets)
    # Reuse BVH, meshes, shaders, and textures across frames inside this chunk.
    if hasattr(scene.render, "use_persistent_data"):
        scene.render.use_persistent_data = True
    device_info = scene.get("_ezshot_device_info", {"device": "CPU", "backend": "CPU"})
    for frame_idx in range(frame_start, frame_end + 1):
        at_seconds = (frame_idx - 1) / float(fps)
        if frame_idx > frame_start:
            update_scene_for_time(scene, project, at_seconds)
        out_png = output_dir / f"frame_{frame_idx:04d}.png"
        scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        rendered_files.append(str(out_png))
    elapsed = time.perf_counter() - t0

    return {
        "shot_id": str(spec["shot_id"]),
        "frame_start": frame_start,
        "frame_end": frame_end,
        "rendered_files": rendered_files,
        "elapsed_seconds": round(elapsed, 3),
        "compute_device": str(device_info["device"]),
        "compute_backend": str(device_info["backend"]),
    }


def main() -> int:
    args = _parse_args()
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if args.mode == "probe":
        payload = _collect_probe()
    elif args.mode == "still":
        if not args.spec:
            raise ValueError("--spec is required for --mode still")
        payload = _render_still(Path(args.spec))
    elif args.mode == "chunk":
        if not args.spec:
            raise ValueError("--spec is required for --mode chunk")
        payload = _render_chunk(Path(args.spec))
    else:
        raise ValueError(f"Unsupported mode: {args.mode}")

    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
