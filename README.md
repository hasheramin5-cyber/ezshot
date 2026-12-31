# EzShot

EzShot is an open, code-first film studio. Connect an AI agent, describe a film
in plain language, choose an export folder, and render a finished video using
proven open-source engines (Blender Cycles and FFmpeg).

> Status: **Milestone 0 (foundation and environment verification)** is active.
> Rendering scenes, audio synthesis, long-video orchestration, and the local
> browser UI arrive in later milestones. See [`PROGRESS.md`](./PROGRESS.md) and
> [`ARCHITECTURE.md`](./ARCHITECTURE.md).

## Licensing (Dual-License Separation)

EzShot maintains a real, tested separation between two open-source licenses:

- **Apache License 2.0** ([`LICENSE`](./LICENSE)): applies to everything outside
  `renderers/blender_worker/` (including `src/ezshot/`, `tests/`, docs, and
  future UI/CLI code). Apache-2.0 code **never** imports Blender Python modules
  (`bpy`, `bmesh`, `mathutils`, etc.).
- **GPL-3.0-or-later** ([`renderers/blender_worker/LICENSE`](./renderers/blender_worker/LICENSE)):
  applies to `renderers/blender_worker/`, which imports Blender's `bpy` API and
  runs only inside a separate Blender subprocess.

The two sides communicate exclusively through plain JSON files and rendered
media files on disk. External binaries (Blender and FFmpeg) are invoked as
separate command-line programs and are never bundled into EzShot.

See [`NOTICE`](./NOTICE) and [`THIRD_PARTY_LICENSES.md`](./THIRD_PARTY_LICENSES.md)
for details. `tests/test_license_boundary.py` enforces this boundary in CI.

## Prerequisites

EzShot targets these pinned versions (also recorded in
[`ezshot.versions.json`](./ezshot.versions.json)):

| Tool | Required / Tested | Notes |
| --- | --- | --- |
| Python | `>= 3.12` | Core runtime (managed inside `.venv` by `uv`) |
| `uv` | `0.11+` | Environment and lockfile manager |
| Git | `2.x` | Version control |
| Blender | `5.2.x` LTS (tested `5.2.3`) | Separate GPL-3.0-or-later subprocess |
| FFmpeg / ffprobe | `9.1` | Separate CLI media encoder and verifier |

### Installing External Tools on Windows (`winget`)

```powershell
# Exact Blender 5.2 LTS (5.2.3)
winget install --id BlenderFoundation.Blender --exact --version 5.2.3

# FFmpeg (includes ffprobe)
winget install --id Gyan.FFmpeg --exact
```

Note: `BlenderFoundation.Blender.LTS.5.2` is not currently published as a
separate winget package ID, so we pin `BlenderFoundation.Blender --version 5.2.3`.

## Quick Setup

```powershell
uv sync --dev
uv run ezshot doctor --probe-blender
```

`ezshot doctor` checks Python, `uv`, Git, Blender (`5.2.x` LTS strictly),
FFmpeg, `ffprobe`, RAM, free disk space (minimum 5 GB floor), and the
dual-license files. Adding `--probe-blender` runs the GPL-3.0-or-later worker
in headless Blender to verify subprocess communication and available Cycles
CPU/GPU devices.

## Commands (Milestone 0)

```powershell
uv run ezshot version
uv run ezshot doctor
uv run ezshot doctor --json
uv run ezshot doctor --probe-blender
```

## Development & Branch Convention

- Default branch: **`ezshot`** (not `main`).
- Create one branch per task from `ezshot`, open a pull request back into
  `ezshot`, and merge only after all tests and CI checks pass.
- Local checks:

```powershell
uv run ruff check .
uv run ruff format --check .
uv run pytest -v
```
