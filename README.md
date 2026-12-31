# EzShot

EzShot is an open, code-first film studio. Connect any AI agent, describe a
video in plain words, choose where to save it, and get a finished video.

Status: **Milestone 1 (stills and speed check)** in progress. See
[`PROGRESS.md`](./PROGRESS.md) and [`ARCHITECTURE.md`](./ARCHITECTURE.md).

## Licenses

EzShot keeps two licenses strictly separated by folder and process:

- **Apache 2.0** ([`LICENSE`](./LICENSE)): core CLI, pipeline, tests, and docs.
  Never imports Blender code.
- **GPL-3.0-or-later** ([`renderers/blender_worker/LICENSE`](./renderers/blender_worker/LICENSE)):
  only `renderers/blender_worker/`, run as a separate Blender subprocess.

Both sides exchange plain JSON files and images. Blender and FFmpeg are not
bundled. See [`NOTICE`](./NOTICE) and
[`THIRD_PARTY_LICENSES.md`](./THIRD_PARTY_LICENSES.md).

## Setup (Windows)

```powershell
# Exact Blender 5.2 LTS (5.2.3)
winget install --id BlenderFoundation.Blender --exact --version 5.2.3

# FFmpeg (includes ffprobe)
winget install --id Gyan.FFmpeg --exact

# Project environment
uv sync --dev
uv run ezshot doctor --probe-blender
```

A single guided `ezshot setup` command (asking permission before installing
anything) is on the roadmap.

## Basic Commands

```powershell
uv run ezshot doctor --probe-blender
uv run ezshot still examples/tea_shot/option_a_golden_backlight.yaml --at 2.5 --out C:\path\to\export\tea.png
uv run ezshot inspect C:\path\to\export\tea.png
uv run ezshot render examples/tea_shot/option_a_golden_backlight.yaml --export C:\path\to\export --quality draft
```

Always save rendered videos to a folder outside the EzShot installation folder.

## Contributing

- Default branch: **`ezshot`** (not `main`).
- One branch per task, pull request back into `ezshot`, merge when CI passes.
- Checks: `uv run ruff check .`, `uv run ruff format --check .`, `uv run pytest -v`.
