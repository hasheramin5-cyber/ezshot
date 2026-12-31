<p align="center">
  <img src="./assets/ezshot-logo-original.png" alt="EZSHOT 简单" width="540" />
</p>

<p align="center">
  Open, code-first film studio for any AI agent. Describe a video in plain words, pick a folder, render real footage.
</p>

<p align="center">
  <a href="./LICENSE"><img src="./assets/badges/license.svg" alt="License: Apache 2.0 and GPL 3.0" /></a>
  <a href="./ezshot.versions.json"><img src="./assets/badges/python.svg" alt="Python 3.12+" /></a>
  <a href="./ezshot.versions.json"><img src="./assets/badges/blender.svg" alt="Blender 5.2 LTS" /></a>
  <a href="./.github/workflows/ci.yml"><img src="./assets/badges/branch.svg" alt="Branch: ezshot" /></a>
</p>

<p align="center">
  <a href="https://hasheramin5-cyber.github.io/ezshot/">Website</a> /
  <a href="./PROGRESS.md">Progress</a> /
  <a href="./ARCHITECTURE.md">Architecture</a> /
  <a href="./CREDITS.md">Credits</a>
</p>

---

> Showcase video is intentionally empty until our main Chinese dragon (loong) benchmark film is approved. Only final approved videos appear here (as an animated WebP linked to the MP4).

## Quick Start in 3 Steps

### 1. Install

Install Blender 5.2.3 LTS and FFmpeg once, then install EzShot Python packages:

```powershell
winget install --id BlenderFoundation.Blender --exact --version 5.2.3
winget install --id Gyan.FFmpeg --exact
uv sync --dev
uv run ezshot doctor --probe-blender
```

### 2. Connect Any AI Agent

Open this repository in any coding agent and ask it to read [`AGENTS.md`](./AGENTS.md).

### 3. Ask for a Video

Describe the video in plain words. The agent builds the scene, checks a still frame with you first, asks where to save the video (always outside the EzShot installation folder), and renders the final MP4.

Example request:

```text
Make a 5 second cinematic shot of a dragon flying through golden storm clouds.
Show me a still frame first and ask where to save the video.
```

## Status

Available now on branch `ezshot`:

- General declarative scene system (`src/ezshot/scene.py` and `renderers/blender_worker/scene_builder.py`) supporting primitives, curve tubes, 3D text, external `.glb`/`.gltf`/`.obj`/`.fbx` models, scatter particles, PBR/procedural/volume materials, HDRI/sky/fog worlds, keyframed animation, and crisp 2D overlays.
- 48 kHz audio mixer (`src/ezshot/audio.py`) supporting TTS, user recordings, music with automatic `-10 dB` ducking under voice, SFX cues, BS.1770 loudness normalization, and synced MP4 muxing verified by `ffprobe`.
- Optional offline English voice (`uv sync --dev --extra voice`, `sherpa-onnx` Apache 2.0) using one natural Grade A voice (`en_af_heart`, Kokoro-82M Apache 2.0). See [`THIRD_PARTY_LICENSES.md`](./THIRD_PARTY_LICENSES.md).
- Video length capped at 15 minutes (900 seconds) with a clear validation message.
- Quality tiers: `draft` (480p preview), `standard` (720p default for final videos), `cinema` (1080p option), and `2k` (2560x1440 option).
- Auto GPU detection (`OPTIX`, `CUDA`, `HIP`, `ONEAPI`, `METAL`) with CPU fallback, Cycles persistent data in chunk renders, light tree, adaptive sampling, and SHA-256 content-hash chunk caching.
- Measured on CPU laptop (`1280x720`, 36 spp): Cycles render dropped from `22.47s` to `14.72s` (`1.53x` faster, `30.7%` faster wall time) at `59.31 dB` PSNR parity. Blender accounts for `99.0%` of total time, so Python orchestration was kept simple rather than rewritten in Rust/C++.
- Agent skill at [`.agents/skills/ezshot/SKILL.md`](./.agents/skills/ezshot/SKILL.md) with `ezshot catalog`, `ezshot validate`, reusable look-dev guides under `.agents/skills/ezshot/references/`, and showcase preset `showcase_red_black_white.yaml`, verified with 3 distinct fresh-agent video requests (`monolith`, `neon_alley`, `planet_orbit`).
- Artec 3D `"Dragon with pearl"` (`CC-BY-4.0`, credited in [`CREDITS.md`](./CREDITS.md)) benchmark stills verified in deep red, black, and white at `1280x720` (48 spp, `cycles_fast`) with real local CPU timings measured at 720p (`227.0s`), 1080p (`498.8s`), and 2K (`835.4s`). No sample media is published here until the final dragon video is approved.
- Dual-license isolation: Apache 2.0 core never imports Blender; GPL-3.0-or-later worker runs as a separate subprocess via JSON.
- Environment checker (`ezshot doctor`) for Python, `uv`, Git, Blender 5.2 LTS, FFmpeg, disk floor, licenses, and headless Cycles readiness.
- Chunked render pipeline: encode, verify with `ffprobe`, delete temp frames, resume after crashes, and block saving inside the EzShot folder (prompts interactively when `--export` is omitted).
- Automated frame QA (`ezshot inspect`), still renderer (`ezshot still`), engine comparison, and CC0 Poly Haven asset fetcher (`ezshot fetch-asset`) with [`CREDITS.md`](./CREDITS.md).
- Monthly Dependabot updates, CodeRabbit review config, pure black/white/red website, and Ubuntu/Windows GitHub Actions CI.

Next up:

- RIFE and Real-ESRGAN speedup benchmarks on the Artec 3D dragon clip, followed by the final approved 5 second dragon video.

## Website

Live site (GitHub Pages from `docs/` on branch `ezshot`):
[hasheramin5-cyber.github.io/ezshot](https://hasheramin5-cyber.github.io/ezshot/)

Preview locally:

```powershell
python -m http.server 8000 --directory docs
```

## License

- **Apache 2.0** ([`LICENSE`](./LICENSE)): core app, CLI, tests, and docs.
- **GPL-3.0-or-later** ([`renderers/blender_worker/LICENSE`](./renderers/blender_worker/LICENSE)): only `renderers/blender_worker/`, run as a separate Blender subprocess.

External tools (Blender 5.2.3 LTS and FFmpeg 9.1) are not bundled. See [`NOTICE`](./NOTICE) and [`THIRD_PARTY_LICENSES.md`](./THIRD_PARTY_LICENSES.md).
