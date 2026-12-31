# SPDX-License-Identifier: GPL-3.0-or-later
"""Automatic Cycles GPU backend detection with clean CPU fallback."""

from __future__ import annotations

from typing import Any

BACKEND_PRIORITY: tuple[str, ...] = ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL")


def select_best_backend(
    devices_by_backend: dict[str, list[dict[str, Any]]],
    preference: str = "auto",
) -> dict[str, str]:
    """Choose best compute backend from probed device lists (pure logic, testable)."""
    pref = preference.lower().strip()
    if pref == "cpu":
        return {"device": "CPU", "backend": "CPU", "device_name": "CPU (forced)"}

    for backend in BACKEND_PRIORITY:
        gpu_devs = [d for d in devices_by_backend.get(backend, []) if d.get("type") == backend]
        if gpu_devs:
            names = ", ".join(str(d.get("name", backend)) for d in gpu_devs)
            return {"device": "GPU", "backend": backend, "device_name": names}

    return {"device": "CPU", "backend": "CPU", "device_name": "CPU (no supported GPU backend)"}


def probe_available_backends() -> dict[str, list[dict[str, Any]]]:
    """Query Blender Cycles preferences for available devices across GPU backends."""
    import bpy

    results: dict[str, list[dict[str, Any]]] = {}
    addons = bpy.context.preferences.addons
    if "cycles" not in addons:
        return results

    prefs = addons["cycles"].preferences
    for backend in BACKEND_PRIORITY:
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            devs = [
                {"name": str(d.name), "type": str(d.type)}
                for d in getattr(prefs, "devices", [])
                if str(d.type) == backend
            ]
            if devs:
                results[backend] = devs
        except Exception:
            continue
    return results


def configure_cycles_device(scene: Any, preference: str = "auto") -> dict[str, str]:
    """Configure scene.cycles.device and Cycles preferences, returning chosen backend info."""
    import bpy

    pref = preference.lower().strip()
    if pref == "cpu":
        scene.cycles.device = "CPU"
        addons = bpy.context.preferences.addons
        if "cycles" in addons:
            try:
                addons["cycles"].preferences.compute_device_type = "NONE"
            except Exception:
                pass
        return {"device": "CPU", "backend": "CPU", "device_name": "CPU"}

    available = probe_available_backends()
    chosen = select_best_backend(available, preference=pref)

    addons = bpy.context.preferences.addons
    if chosen["device"] == "GPU" and "cycles" in addons:
        prefs = addons["cycles"].preferences
        try:
            prefs.compute_device_type = chosen["backend"]
            prefs.get_devices()
            enabled = 0
            for dev in getattr(prefs, "devices", []):
                if str(dev.type) == chosen["backend"]:
                    dev.use = True
                    enabled += 1
                else:
                    # Avoid CPU throttling GPU tile completion.
                    dev.use = False
            if enabled > 0:
                scene.cycles.device = "GPU"
                return chosen
        except Exception:
            pass

    if "cycles" in addons:
        try:
            addons["cycles"].preferences.compute_device_type = "NONE"
        except Exception:
            pass
    scene.cycles.device = "CPU"
    return {"device": "CPU", "backend": "CPU", "device_name": "CPU"}
