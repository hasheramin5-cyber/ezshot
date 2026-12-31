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

<p align="center">
  <a href="https://hasheramin5-cyber.github.io/ezshot/">Website</a> /
  <a href="./CREDITS.md">Asset Credits</a> /
  <a href="./PROGRESS.md">Progress</a> /
  <a href="./ARCHITECTURE.md">Architecture</a>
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
- Proven 5-second low-quality motion test (`480x270`, 12 fps, 60 frames, 16m 24s on CPU) saved outside the install folder with external-export guard.
- CC0 Poly Haven asset fetcher (`ezshot fetch-assets`) with automatic [`CREDITS.md`](./CREDITS.md).
- Pure three-color brand assets and live website tested at `360px` and `390px` phone widths.
- Automated tests, AST import-boundary guard, brand/website hygiene tests, and GitHub Actions CI on Ubuntu and Windows.

In progress / planned:

- Chinese dragon (loong) as the new main photorealism benchmark (tea shot remains as a quick pipeline test).
- Voiceover in English, Urdu, and Hindi, your own recordings, music, and sound effects mixed and synced at 48 kHz.
- Director presets for weather, acting, physics, color grade, and sound.
- Long-video tests up to 60 minutes with resume after crashes (asking before 30m and 60m).
- One-step `ezshot setup` that asks permission before installing tools.
- Marketplace install and agent skill at `.agents/skills/ezshot/SKILL.md`.
- Reference-video style transfer and existing video editing.
- Local browser UI and optional cloud GPU plug-ins.

## Use With Any AI Agent

Connect any coding agent to this repository and read [`AGENTS.md`](./AGENTS.md).
Describe the video in plain English, let the agent edit readable YAML project files, approve stills first, and pick an export folder before rendering.

## Roadmap

1. **M0 (done):** Setup, dual-license foundation, CI, `ezshot doctor`.
2. **M1 (quick test done):** Tea shot stills, CC0 upgrade, and 5-second chunked motion test.
3. **M2 (next main benchmark):** Chinese dragon (loong) options, stills, cinematic mist, and motion.
4. **M3:** Director controls, presets, audio sync, recorded voice, EN/UR/HI TTS samples, and video editing.
5. **M4:** Caching, resume, low-disk stop, endurance tests (10s to 60m).
6. **M5:** Agent skill, marketplace package, one-step setup, short docs.
7. **M6:** Local browser UI and optional cloud GPU plug-ins.

Releases use semantic version tags. Completed milestones publish as pre-releases. A full Latest release is only published after user approval.

See [`ARCHITECTURE.md`](./ARCHITECTURE.md) and [`PROGRESS.md`](./PROGRESS.md) for details.

## Website

Live site (GitHub Pages from `docs/` on branch `ezshot`):
[hasheramin5-cyber.github.io/ezshot](https://hasheramin5-cyber.github.io/ezshot/)

Preview locally:

```powershell
python -m http.server 8000 --directory docs
```

## License

EzShot splits its code across two open licenses:

- **Apache 2.0** ([`LICENSE`](./LICENSE)): core app, CLI, tests, and docs. Never imports Blender APIs.
- **GPL-3.0-or-later** ([`renderers/blender_worker/LICENSE`](./renderers/blender_worker/LICENSE)): only `renderers/blender_worker/`, called as a separate Blender subprocess.

Both sides communicate only through plain JSON files and images. External tools (Blender 5.2.3 LTS and FFmpeg 9.1) are not bundled. See [`NOTICE`](./NOTICE) and [`THIRD_PARTY_LICENSES.md`](./THIRD_PARTY_LICENSES.md).
