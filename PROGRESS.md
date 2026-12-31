# EzShot Progress

## Done

- **Milestone 0 (merged in PR #1 into `ezshot`):**
  - Verified and installed **Blender 5.2.3 LTS** (`BlenderFoundation.Blender --exact --version 5.2.3`) and **FFmpeg / ffprobe 9.1** (`Gyan.FFmpeg`, `GPL-3.0`).
  - Established real dual-license separation: `Apache-2.0` core (`src/ezshot/`, `tests/`, docs) and `GPL-3.0-or-later` Blender worker (`renderers/blender_worker/`), enforced by `tests/test_license_boundary.py`.
  - Passed `ezshot doctor --probe-blender` on this Windows 11 laptop and GitHub Actions CI on Ubuntu and Windows.
- **Milestone 1 (Phase 1 on branch `feat/m1-tea-shot`, pushed, not yet merged):**
  - Built core pipeline modules: `quality.py`, `project.py`, `worker_protocol.py`, `inspect_frame.py`, `renderer.py`, `chunk_pipeline.py`, updated `cli.py`, and `--engine cycles|cycles_fast|eevee` comparison flag.
  - Built procedural Cycles tea-table scene (`renderers/blender_worker/tea_scene.py`) and 3 distinct presets in `examples/tea_shot/`.
  - Rendered and visually inspected v1 drafts, fixed 3-stop overexposure, milky scatter in tea, opaque steam, and wood/wall tone; rendered 3 final review stills at `1280x720`, 96 samples (saved locally in `exports/m1_stills/`):
    - `option_a_golden_backlight.png`: `272.72s` (`clipped_white=4.74%`, `crushed_black=0.02%`)
    - `option_b_side_window.png`: `345.07s` (`clipped_white=0.02%`, `crushed_black=0.01%`)
    - `option_c_moody_afternoon.png`: `233.58s` (`clipped_white=24.07%`, warning noted)
  - Ran real 3-way same-frame engine comparison on Option A (`1280x720`, `--at 2.5`):
    - Cycles (96 spp, caustics ON): `272.72s` — cleanest glass, tea, steam.
    - Optimized Cycles (`cycles_fast`, 36 spp, caustics OFF): `110.83s` (`2.46x` faster, nearly identical look).
    - EEVEE (`BLENDER_EEVEE`, raytracing ON): `92.94s` (`2.93x` faster, but tea/glass rendered opaque black — `40.13%` crushed blacks).
  - Added 5 new product requirements to `ARCHITECTURE.md` and simplified `README.md`.

## Next

- Wait for user to share Blood/Bloodshot reference screenshots, choose a still option (or tweaks), and decide on render approach (local `cycles_fast`, local Cycles, optional cloud GPU, or hybrid).
- Do not run the full 1080p cinema benchmark or render the 5-second video until approved.
- Planned later: marketplace install + any-agent skill, mandatory external export folder prompt, one-step `ezshot setup` with permission, reference-video style transfer and existing video editing, audio/multilingual TTS (EN/UR/HI + recorded voice), long-video tests (asking before 30m and 60m), and local browser UI.

## Problems

- CPU-only rendering on this laptop (Intel i7-1355U, ~7.5 GB usable RAM, integrated Intel UHD graphics) makes full 96-sample Cycles slow (~3.9–5.8 min per 1280x720 frame); `cycles_fast` cuts that to ~1.8 min with very close quality.
- EEVEE in Blender 5.2 headless on integrated Intel UHD graphics renders nested glass + volumetric tea black without heavy fake-transparency shaders, and still took `92.94s`.
- Option C still shows `24.07%` highlight clipping on the right dark-walnut plank and clips the spoon edge.
- I have only read about the Blood and Bloodshot launch videos, not watched them; awaiting user screenshots for direct visual comparison.
