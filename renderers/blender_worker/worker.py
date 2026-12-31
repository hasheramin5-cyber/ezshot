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
from pathlib import Path

import bpy


def _parse_args() -> argparse.Namespace:
    argv = sys.argv
    script_args = argv[argv.index("--") + 1 :] if "--" in argv else []
    parser = argparse.ArgumentParser(description="EzShot GPL-3.0-or-later Blender worker")
    parser.add_argument("--mode", choices=["probe"], required=True)
    parser.add_argument("--out", required=True, help="Output JSON file path")
    return parser.parse_args(script_args)


def _collect_probe() -> dict[str, object]:
    engine_ids = {
        getattr(engine, "bl_idname", None) for engine in bpy.types.RenderEngine.__subclasses__()
    }
    cycles_available = "CYCLES" in engine_ids or hasattr(bpy.context.scene, "cycles")

    devices: list[dict[str, object]] = []
    if cycles_available and "cycles" in bpy.context.preferences.addons:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        try:
            prefs.get_devices()
        except Exception:
            pass
        for dev in getattr(prefs, "devices", []):
            devices.append(
                {
                    "name": str(dev.name),
                    "device_type": str(dev.type),
                    "use": bool(dev.use),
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
    }


def main() -> int:
    args = _parse_args()
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if args.mode == "probe":
        payload = _collect_probe()
        out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return 0
    raise ValueError(f"Unsupported mode: {args.mode}")


if __name__ == "__main__":
    raise SystemExit(main())
