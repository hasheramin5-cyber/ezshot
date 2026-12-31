<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/ezshot-logo-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/ezshot-logo-light.svg" />
    <img src="./assets/ezshot-logo-light.svg" alt="EZSHOT 简单" width="460" />
  </picture>
</p>

<p align="center">
  Open, code-first film studio for any AI agent. Describe a shot, pick a folder, render real video.
</p>

<p align="center">
  <a href="./LICENSE"><img src="./assets/badges/license.svg" alt="License: Apache 2.0 and GPL 3.0" /></a>
  <a href="./ezshot.versions.json"><img src="./assets/badges/python.svg" alt="Python 3.12+" /></a>
  <a href="./ezshot.versions.json"><img src="./assets/badges/blender.svg" alt="Blender 5.2 LTS" /></a>
  <a href="./.github/workflows/ci.yml"><img src="./assets/badges/branch.svg" alt="Branch: ezshot" /></a>
</p>

---

<p align="center">
  <img src="./assets/sample-tea-option-a.png" alt="Real Cycles render of a glass cup of tea on a wooden table" width="760" />
</p>
<p align="center">
  <sub>Real frame rendered by EzShot in Blender Cycles with CC0 Poly Haven assets (1280x720, 48 samples, CPU). See <a href="./CREDITS.md">CREDITS.md</a>.</sub>
</p>

## Quick Start

Install the external tools once, then verify your machine:

```powershell
winget install --id BlenderFoundation.Blender --exact --version 5.2.3
winget install --id Gyan.FFmpeg --exact
uv sync --dev
uv run ezshot doctor --probe-blender
```

Check version info:

```powershell
uv run ezshot version
```

Always save user renders outside the EzShot installation folder.

## Features

Available now (on branch `ezshot`):

- Dual-license core with strict process isolation between Apache 2.0 code and the GPL 3.0 Blender worker.
- Environment checker (`ezshot doctor`) that confirms Python, `uv`, Git, Blender 5.2 LTS, FFmpeg, disk space, and headless Cycles IPC.
- Still renderer (`ezshot still`), engine comparison (`cycles`, `cycles_fast`, `eevee`), frame QA (`ezshot inspect`), and chunked encode, verify, delete pipeline.
- CC0 Poly Haven asset fetcher (`ezshot fetch-assets`) with automatic [`CREDITS.md`](./CREDITS.md).
- Automated tests, AST import-boundary guard, brand/website hygiene tests, and GitHub Actions CI on Ubuntu and Windows.

In progress / planned:

- Low-quality motion test and full 5-second video for Option A (waiting for approval).
- Director presets for weather, acting, physics, color grade, and sound.
- Offline voiceover in English, Urdu, and Hindi, plus your own recorded voice.
- Long-video tests up to 60 minutes with resume after crashes.
- One-step `ezshot setup` that asks permission before installing tools.
- Marketplace install and agent skill at `.agents/skills/ezshot/SKILL.md`.
- Reference-video style transfer and existing video editing.
- Local browser UI and optional cloud GPU plug-ins.

## Use With Any AI Agent

Connect any coding agent to this repository and read [`AGENTS.md`](./AGENTS.md).
Describe the video in plain English, let the agent edit readable YAML project files, approve stills first, and pick an export folder before rendering.

## Roadmap

1. **M0 (done):** Setup, dual-license foundation, CI, `ezshot doctor`.
2. **M1 (active):** 5-second tea shot with still approval and speed check.
3. **M2:** Director controls, presets, CC0 assets, external export folder rule.
4. **M3:** Frame-locked audio, recorded voice, EN/UR/HI TTS audit, reference-video editing.
5. **M4:** Caching, resume, low-disk stop, endurance tests (10s to 60m).
6. **M5:** Agent skill, marketplace package, one-step setup, short docs.
7. **M6:** Local browser UI and optional cloud GPU plug-ins.

See [`ARCHITECTURE.md`](./ARCHITECTURE.md) and [`PROGRESS.md`](./PROGRESS.md) for details.

## Website Preview

A static three-color site lives in [`docs/index.html`](./docs/index.html) (`#000000`, `#FFFFFF`, `#FF0000`).
It is not published yet while this repository is private. Preview locally:

```powershell
python -m http.server 8000 --directory docs
```

## License

EzShot splits its code across two open licenses:

- **Apache 2.0** ([`LICENSE`](./LICENSE)): core app, CLI, tests, and docs. Never imports Blender APIs.
- **GPL-3.0-or-later** ([`renderers/blender_worker/LICENSE`](./renderers/blender_worker/LICENSE)): only `renderers/blender_worker/`, called as a separate Blender subprocess.

Both sides communicate only through plain JSON files and images. External tools (Blender 5.2.3 LTS and FFmpeg 9.1) are not bundled. See [`NOTICE`](./NOTICE) and [`THIRD_PARTY_LICENSES.md`](./THIRD_PARTY_LICENSES.md).
