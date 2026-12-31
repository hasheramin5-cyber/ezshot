# EzShot Progress

## Done

- **English-only voice, 15m max cap, and 720p default (branch `feat/en-voice-15m-720p`):**
  - Removed Urdu and Hindi TTS, `src/ezshot/phonemize.py`, and extra voices; kept one natural Apache-2.0 English voice (`en_af_heart`, Kokoro-82M via `sherpa-onnx`).
  - Enforced 15-minute (900s) maximum video duration in `OutputConfig` with a clear validation message.
  - Updated quality tiers: `draft` (`854x480`), `standard` (`1280x720` default), `cinema` (`1920x1080` option), `2k` (`2560x1440` option).
- **Hybrid Chinese dragon (loong) benchmark stills (branch `feat/dragon-benchmark-stills`):**
  - Fetched CC0 Poly Haven sky HDRI (`the_sky_is_on_fire`, recorded in `CREDITS.md`).
  - Added `src/ezshot/dragon_preset.py` (Apache-2.0, supports optional `external_mesh_path` for downloaded CC-BY/CC0 `.glb` dragons) and `renderers/blender_worker/dragon_lookdev.py` (GPL-3.0-or-later).
  - Iterated v1 to v2 on 2 `1280x720` (28 spp, `cycles_fast`) stills saved outside the repo:
    - `dragon_still_1_golden_cloud.png`: `212.35s` wall (`208.65s` Blender), QA PASS (`mean_luma=0.4159`, `clipped=1.23%`, `sharpness=217.39`).
    - `dragon_still_2_storm_serpent.png`: `273.97s` wall (`269.65s` Blender), QA PASS (`mean_luma=0.3302`, `clipped=0.03%`, `sharpness=292.58`).
  - Kept zero sample media in `README.md` and `docs/` pending user approval of the final dragon video.
  - Honest look-dev note: v2 improves scales, framing, and mood greatly over v1, but still reads clearly procedural/stylized (smooth unscaled lower jaw, cone fangs, glowing flat eyes without cornea/iris depth, tube-like mane/dorsal spines, smooth antlers, thin limbs, soft oval cloud glow, and faint HDRI horizon silhouette on far left).
  - Free CC-BY Sketchfab high-poly dragon `.glb` models found for optional upgrade (require Sketchfab account download, not committed to Git): `Dragon with pearl` by `E_G_` (499k verts), `Eastern dragon` by `Bourbono` (124k verts), `chinesischer+drache+3d-modell` by `s8819296` (500k verts).
  - Measured 5s video estimate at `1280x720` 28 spp on this laptop CPU: ~7.1 hours (`golden_cloud_break`) to ~9.1 hours (`storm_serpent_rim`) at 24 fps (120 frames).
- **Voice, audio mixing, and 48 kHz sync (branch `feat/voice-and-audio`):**
  - Added optional `voice` extra (`sherpa-onnx 2.0.4`, Apache-2.0) in `pyproject.toml` so base installs and CI remain lightweight.
  - Added `src/ezshot/audio.py` (48 kHz stereo mixer, smooth `-10 dB` music ducking under voice, BS.1770 `loudnorm`, MP4 mux, `ffprobe` sync check), `src/ezshot/phonemize.py` (pure-Python Apache-2.0 Devanagari and Urdu rule-based IPA), and `src/ezshot/voice.py` (`ezshot voices`, `ezshot speak`).
  - Wired automatic audio mixing and muxing into `render_project_chunked()` when `scene.audio` is non-empty.
  - Audited voice licenses in `THIRD_PARTY_LICENSES.md`: English and Hindi use Apache-2.0 Kokoro-82M; no fully clean commercial-safe offline Urdu TTS voice was verified (`ur_PK-fasih-medium` carries an MIT model card but its v1 base initialized from `hi_IN-rohan-medium`, IIT Madras Indic TTS no resale; Meta MMS Urdu is `CC-BY-NC-4.0`). User-recorded Urdu audio works with full mixing and sync.
  - Generated real 48 kHz samples outside the repo: `sample_en.wav` (`5.43s`), `sample_hi.wav` (`6.92s`), `sample_ur_fasih_caveat.wav` (`3.40s`), and `sample_mixed_sync_demo.mp4` (`delta_s=0.055s`).
- **Auto GPU detection and speed optimization (branch `feat/gpu-and-speed`):**
  - Added `renderers/blender_worker/device_manager.py` (GPL-3.0-or-later) checking `OPTIX`, `CUDA`, `HIP`, `ONEAPI`, `METAL` in priority order with CPU fallback, plus `--device auto|gpu|cpu` CLI flag and device reporting in `doctor --probe-blender`.
  - Enabled Cycles `use_persistent_data` in chunk renders, `use_light_tree`, `adaptive_min_samples`, `auto_scrambling_distance`, and `volume_step_rate` tuning, plus FFmpeg `-preset fast` for draft chunks.
  - Added SHA-256 content-hash chunk caching (`src/ezshot/cache.py`) so unchanged verified chunks are skipped and edited chunks invalidate cleanly.
  - Measured before vs after on `minimal_studio.yaml` (CPU laptop, Intel i7-1355U):
    - `1280x720` @ 36 spp still: `26.999s` wall (`22.469s` Blender) down to `18.722s` wall (`14.718s` Blender), `1.53x` faster Cycles render (`30.7%` faster wall time).
    - Image parity: MAE `0.0724/255`, PSNR `59.31 dB` (visually identical).
    - Tiny 12-frame `480x270` chunk: `19.131s` to `18.819s` Blender render (`22.737s` to `23.043s` wall).
    - Profiling breakdown: Blender accounts for `99.02%` of total wall time (`prep_s=0.0055s`, `ffmpeg=0.264s`, `ffprobe=0.142s`), so rewriting Python orchestration in Rust/C++ was skipped honestly as negligible gain.
- **General scene system and agent skill (branch `feat/general-scene-and-skill`):**
  - Replaced tea-only schema/worker with general `src/ezshot/scene.py` (Apache-2.0) and `renderers/blender_worker/scene_builder.py` (GPL-3.0-or-later).
  - Added 2D Pillow/FFmpeg overlay compositor (`src/ezshot/overlays.py`), `ezshot catalog`, `ezshot validate`, generalized `ezshot fetch-asset`, interactive external export prompt, and `.agents/skills/ezshot/SKILL.md`.
  - Verified with 3 distinct fresh-agent video requests saved outside the repo (`480x270`, 8 fps, 12 frames, 1.50s each, `ffprobe` and `ezshot inspect` passed):
    - `monolith`: still `3.96s`, MP4 `28.14s` (`64,739` bytes).
    - `neon_alley`: still `8.88s`, MP4 `116.49s` (`106,772` bytes).
    - `planet_orbit`: still `1.98s`, MP4 `20.92s` (`76,093` bytes).
  - Documented 3 schema hints (`keyframe.t`, `scatter_bounds` 2-corner list, `grade.glare_mix` range `0.0` to `0.5`) after the fresh-agent test surfaced them.
- **Repo automation and clean-slate site (branch `feat/repo-automation-and-clean-site`):**
  - Added monthly `.github/dependabot.yml` (`uv` and `github-actions`, targeting `ezshot`) and `.coderabbit.yaml`.
  - Removed `examples/`, `assets/sample-tea-option-a.png`, and `docs/assets/renders/`. Moved the unit test fixture into `tests/fixtures/`.
  - Updated `README.md` and `docs/` to use the original logo image (`assets/ezshot-logo-original.png`), added more pure `#FF0000` accents, removed all tea/draft media, and simplified first-time user steps.
- **Milestone 0 (PR #1, merged into `ezshot`):**
  - Installed and verified Blender `5.2.3 LTS` and FFmpeg/ffprobe `9.1` (`GPL-3.0`).
  - Dual-license boundary enforced in CI (`Apache-2.0` core vs `GPL-3.0-or-later` `renderers/blender_worker/`).
- **Task 1: Brand and README (PR #3, merged):** Pure `#000000`, `#FFFFFF`, `#FF0000` vector logos, 4 badges, clean `README.md`, and `AGENTS.md`.
- **Task 2: Website (PR #4, merged):** Minimal three-color interactive site in `docs/` with hygiene checks for secrets, personal paths, colors, and dashes.
- **Task 3: Option A CC0 Realism (PR #5, merged):** Poly Haven `CC0-1.0` photo wood, cafe HDRI, clay plaster wall, ceramic vase, potted plant, sculpted concave spoon, curling steam, and `CREDITS.md`.
- **Motion test and public launch readiness (branch `feat/motion-test-and-launch`):**
  - Optimized chunk rendering to build the scene once per chunk with fixed seed `42` and update only camera pose and steam drift per frame.
  - Added external export folder guard (`ensure_external_export_dir`) blocking writes inside the EzShot installation folder.
  - Rendered and verified a real 5-second low-quality tea motion test outside the install folder (`480x270`, 12 samples, 12 fps, 60 frames, 2 verified chunks, `h264`, `262 KB`, `984.45s` / 16m 24s on CPU, temp chunk PNGs deleted after `ffprobe` verification).
  - Measured frame-to-frame luminance delta: average `0.00046`, max `0.00134` at chunk seam `frame 29 -> 30` (smooth slow push-in, low flicker).
  - Tested website at real phone widths via Chrome CDP: `360x800` (`overflow: 0`) and `390x844` (`overflow: 0`).
  - Full git history scan across all branches found zero real secrets, zero private emails (only GitHub noreply), and zero personal paths (only test regex patterns).
  - Checked `feat/m1-tea-shot`: left untouched and not merged again; all its pipeline code is already in `ezshot`, and its 5 product requirements were added to `ARCHITECTURE.md`.
  - Updated `ARCHITECTURE.md` and `AGENTS.md` with the Chinese dragon (loong) main benchmark, voice goals, and semantic pre-release policy.

## Next

- Wait for user review of the v2 Chinese dragon benchmark stills (and choice on supplying a free CC-BY Sketchfab `.glb` dragon model, or approving a draft render) before rendering any 5-second dragon video.
- Wait for user review of the 4 generated audio samples (`sample_en.wav`, `sample_hi.wav`, `sample_ur_fasih_caveat.wav`, `sample_mixed_sync_demo.mp4`).
- Review the 4 open major Dependabot PRs (#8 to #11) before merging.

## Problems

- At `480x270` and 12 samples with OpenImageDenoise, the faint curling steam wisps in the tea motion test become very subtle and hard to read in individual frames.
- Local CPU speed (`16.41s/frame` at `480x270` 12 spp; `195.97s/frame` at `1280x720` 48 spp) makes long photorealistic dragon renders impractical on this laptop without optimization or an optional cloud GPU.
- Old procedural tea Option A notes still apply to the quick test scene (bright vase on far left, copper-orange tea tone, plant pot visible more than leaves).
