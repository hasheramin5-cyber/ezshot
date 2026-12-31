# EzShot Architecture

EzShot is a code-first, agent-driven film pipeline designed to run free locally
(including on 8 GB RAM laptops with integrated graphics) while scaling cleanly
to dedicated GPUs and long-form films up to 60 minutes.

## 1. Dual-License Subprocess Architecture

To respect Blender's GPL requirements honestly and unambiguously:

- **`src/ezshot/` (Apache-2.0):** CLI, project validation, cache, chunk
  orchestration, disk-space guard, benchmarking, audio timeline, FFmpeg
  assembly, and future local web UI. Never imports `bpy`, `bmesh`, `mathutils`,
  or any Blender module.
- **`renderers/blender_worker/` (GPL-3.0-or-later):** Standalone script run by
  `blender --background --factory-startup --python renderers/blender_worker/worker.py`.
  Translates engine-agnostic JSON shot specifications into Blender Cycles or
  EEVEE renders and reports hardware/probe data as JSON.
- **Boundary enforcement:** `tests/test_license_boundary.py` parses every Python
  file outside `renderers/blender_worker/` via `ast` and fails CI if any Blender
  module import appears.

## 2. Pipeline Flow

1. **Readable project files (`film.yaml` + `scenes/`):** Director controls for
   camera/lens, lighting, weather, PBR materials with imperfections, acting,
   physics, timing, shots, transitions, color grade, music, voiceover, SFX,
   resolution, frame rate, and aspect ratio.
2. **Pre-flight check (`ezshot doctor` / future `ezshot check`):** Validates
   tools, pinned versions, disk space, and project schema with plain-English
   error messages.
3. **Real hardware benchmark (`ezshot benchmark` — Milestone 1):** Before any
   long render, renders one draft frame and one cinema frame on the current
   machine and shows measured seconds/frame, memory usage, and estimated total
   render time.
4. **Assets & credits (Milestone 2):** Combines procedural scenes, CC0
   models/HDRIs/textures, and rigged characters. Tracks provenance and licenses
   and generates `CREDITS.md` automatically.
5. **Streaming chunk render & disk guard (Milestone 1 & 4):**
   - Films are split into independent Scenes -> Shots -> Chunks.
   - Each shot runs in a fresh Blender subprocess to bound RAM usage.
   - Raw frames for a long film are never kept all at once.
   - Per chunk: check free disk (default safety floor: 5.0 GB) -> render chunk
     frames -> encode intermediate video segment with FFmpeg -> verify segment
     with `ffprobe` (frame count, resolution, fps, readability) -> delete only
     that chunk's temporary frames -> save atomic checkpoint for crash resume.
   - Content-hash caching ensures editing one shot only re-renders what changed.
   - Low disk space triggers a safe stop without losing completed chunks.
6. **Audio, sync & multilingual voiceover (Milestone 3):**
   - Frame-locked 48 kHz WAV stems with broadcast loudness normalization.
   - Direct import of the user's own recorded voice.
   - Free offline TTS supporting **English, Urdu, and Hindi**. Before selecting a
     default engine, EzShot will audit licenses of both code and model
     weights/datasets and generate short samples for the user to listen to and
     approve.
   - Optional plug-in interface for paid AI voice/music services (disabled by
     default).
7. **Assembly & verification (Milestone 1 & 4):** FFmpeg concatenates verified
   chunks, applies transitions and film color grade, mixes synced audio, and
   `ffprobe` confirms final duration and A/V sync.
8. **Optional cloud GPU plug-in boundary (Milestone 6):** Clean render backend
   interface with local CPU/GPU built in and cloud GPU strictly opt-in.
9. **Local browser app screen (Milestone 6):** Lightweight local web UI
   (`ezshot ui`) running identically on Windows, macOS, and Linux.

## 3. Quality Tiers & Long-Video Verification

- Tiers: **Draft**, **Standard**, **Cinema**.
- Endurance testing progression: **10s -> 1m -> 5m -> 30m -> 60m** in draft
  quality.
- The **30-minute** and **60-minute** tests use very simple scenes (minimal
  geometry, frame/timecode overlay, periodic audio sync markers) and require
  explicit user approval after reviewing real benchmark estimates.

## 4. Product Requirements

1. **Marketplace install and any-agent workflow:** Users install EzShot from a
   marketplace, connect any AI agent (via `.agents/skills/ezshot/SKILL.md`), and
   ask for a video in plain words.
2. **External Export Folder rule:** Before rendering any video, EzShot asks
   where to save it and refuses to save user videos inside the EzShot
   installation folder.
3. **One-step setup with permission:** `ezshot setup` checks missing tools
   (exact versions, download sizes, licenses), asks explicit permission, and
   installs only what is approved.
4. **Reference-video style and existing video editing:** Users can provide a
   reference video to guide pacing, lighting, and style with their own text,
   logo, voice, or footage, and can edit existing videos (cut, trim, re-grade,
   captions, logos, voiceover, music, shot swaps).
5. **Short, clean, simple documentation:** Keep user-facing docs concise and
   readable for non-coders.

## 5. Main Benchmark and Voice Direction

- **Main benchmark (Chinese dragon / loong):** Long serpentine body, detailed
  scales, flowing whiskers, antlers, mane, claws, cinematic light, mist, and
  movement. Stills come before any animation, with honest notes on what looks
  fake. The glass cup of tea remains as a quick pipeline test.
- **Voice and audio:** Every video can include voiceover in English, Urdu, and
  Hindi, the user's own recordings, music, and sound effects mixed and synced
  at 48 kHz. Users hear short samples before choosing a default voice engine.
- **Releases:** Semantic version tags with clear release notes. Publish a
  pre-release when a milestone is complete and tested. Publish a full Latest
  release only at a major stable point after asking the user first.

## 6. Planned Milestone Order

- **M0 (done):** Verified setup (Blender 5.2.3 LTS + FFmpeg 9.1), dual-license
  split, CI, `ezshot doctor`.
- **M1 (quick test):** Tea shot stills, CC0 realism upgrade, and 5-second low
  quality chunked motion test.
- **M2 (main benchmark):** Chinese dragon (loong) chosen path, stills approved,
  cinematic lighting, mist, and motion test.
- **M3:** Director controls, presets, external export folder checks, audio
  mixing, recorded voice, EN/UR/HI TTS samples, and reference-video editing.
- **M4:** Caching, crash/resume tests, low-disk stop test, endurance tests
  from 10 seconds to 60 minutes (asking before 30m and 60m).
- **M5:** Agent skill (`.agents/skills/ezshot/SKILL.md`), marketplace package,
  one-step `ezshot setup` with permission, `ezshot catalog`, and short docs.
- **M6:** Local browser UI (`ezshot ui`) and optional cloud GPU or AI video
  plug-ins (disabled by default; user approves before any cost).
