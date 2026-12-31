---
name: ezshot
description: Turn plain-English video requests into photorealistic 3D renders and MP4 videos using EzShot, Blender 5.2 LTS Cycles, and FFmpeg. Always ask the user where to save outputs outside the EzShot installation folder.
---

# EzShot Agent Skill

Use this skill whenever a user asks you to create, preview, edit, or render a video with EzShot.

## Non-Negotiable Rules

1. **Always ask where to save first.** Never save user videos, stills, or project exports inside the EzShot installation folder.
2. **Show a still frame before rendering a full video.** Run `ezshot still` and `ezshot inspect`, look at the image directly, fix what looks fake, and get approval before rendering long videos.
3. **Never import Blender APIs inside Apache 2.0 code.** Write declarative YAML projects only; EzShot invokes its separate GPL-3.0-or-later Blender worker subprocess automatically.
4. **Check disk space and hardware honesty.** Explain realistic render times on CPU vs GPU. Never spend money or use cloud GPUs without explicit permission.

## Standard Workflow

### 1. Check Environment and Capabilities

```powershell
.venv\Scripts\ezshot.exe doctor --probe-blender
.venv\Scripts\ezshot.exe catalog --json
```

(Or `uv run ezshot ...` when `uv` has package access.)

### 2. Write a General Scene YAML Project

Save the project YAML inside the user's chosen external export folder (for example `<export_dir>\project.yaml`).

Supported top-level sections:

- `name`, `description`
- `output`: `fps`, `duration_seconds`, `aspect_ratio`, `chunk_seconds`
- `camera`: `lens_mm`, `f_stop`, `sensor_width_mm`, `start_pos`, `end_pos`, `target`, `focus_distance_m`, `focus_object_id`, `focus_offset_m`, optional `animate_location`, `animate_target`, `animate_lens_mm`
- `scene`:
  - `world`: `background_color`, `background_strength`, `sky_preset` (`none`, `nishita`, `night`, `studio`), `sun_elevation_deg`, `sun_rotation_deg`, `hdri_path`, `hdri_asset_id`, `hdri_strength`, `hdri_rotation_deg`, `fog_density`, `fog_color`, `fog_end_m`
  - `materials`: list of `{id, kind, base_color, secondary_color, metallic, roughness, ior, transmission, coat_weight, subsurface_weight, emission_color, emission_strength, noise_scale, bump_strength, volume_density, volume_color, texture_asset_id, texture_scale}`
  - `objects`: list of `{id, kind, location, rotation_deg, scale, material, parent, cast_shadow, size, radius, radius_minor, depth, segments, bevel_width, points, curve_bevel_depth, text, font_size, extrude, file_path, model_asset_id, normalize_height_m, ground_to_z, scatter_count, scatter_bounds, scatter_seed, scatter_shape, scatter_scale_range, animate_location, animate_rotation_deg, animate_scale, wave_motion, drift_velocity}`
  - `lights`: list of `{id, kind, location, target, rotation_deg, energy, temp_k, color, size_m, spot_size_deg, spot_blend, spread_deg, animate_location, animate_energy}`
  - `overlays`: list of crisp 2D titles or PNG logos `{id, text, image_path, start_s, end_s, position, font_size, color, bg_color, padding_px, margin_px, fade_in_s, fade_out_s}`
  - `audio`: list of 48 kHz timeline slots `{id, kind, start_s, gain_db, fade_in_s, fade_out_s, duck_under_voice, loop_to_duration, file_path, text, language, voice}`
- `grade`: `view_transform`, `look`, `exposure`, `glare_mix` (`0.0` to `0.5`)

Exact field format reminders:

- Keyframes use `{t: <seconds>, value: <float or [x, y, z]>, easing: "smoothstep"}` (use `t`, not `time_s`).
- `scatter_bounds` must be a 2-corner list: `[[xmin, ymin, zmin], [xmax, ymax, zmax]]`.

Optional CC0 Poly Haven asset download (automatically records exact license in `CREDITS.md`):

```powershell
ezshot fetch-asset <asset_id> --kind hdri --resolution 2k --purpose "Sky lighting"
```

### 3. Validate Without Launching Blender

```powershell
ezshot validate "<export_dir>\project.yaml"
```

### 4. Render and Inspect a Still First

```powershell
ezshot still "<export_dir>\project.yaml" --at 1.0 --quality draft --engine cycles_fast --width 640 --height 360 --samples 16 --out "<export_dir>\still_preview.png"
ezshot inspect "<export_dir>\still_preview.png"
```

Open the PNG and inspect composition, lighting, scale, exposure, background depth, and text legibility. Fix flaws in the YAML and re-render the still.

### 5. Render the Chunked MP4 Video

```powershell
ezshot render "<export_dir>\project.yaml" --export "<export_dir>" --quality draft --engine cycles_fast
```

EzShot encodes each chunk, verifies frame count and resolution with `ffprobe`, deletes temporary PNGs after verification, composites any 2D overlays, mixes/ducks/muxes any `scene.audio` tracks at 48 kHz, and supports crash-safe resume.

### 6. Offline English Voice (Optional Extra)

```powershell
ezshot voices
ezshot speak "Your line here" --voice en_af_heart --out "<export_dir>\vo.wav"
```

- Install optional voice extra with `uv sync --dev --extra voice` (`sherpa-onnx`, Apache 2.0).
- One natural commercial-safe English voice (`en_af_heart`, Kokoro-82M Apache 2.0).
- Maximum video length is 15 minutes (900 seconds).
- Default final quality is `standard` (`1280x720`). `draft` (`854x480`), `cinema` (`1920x1080`), and `2k` (`2560x1440`) are also available.

## Reusable Guides and Presets

Read these guides before planning a complex shot, and **update them after every finished video** with what worked and what went wrong:

- [`references/models_and_scans.md`](./references/models_and_scans.md): license checks, 4-view orientation probes, and scan coordinates.
- [`references/lighting_and_palette.md`](./references/lighting_and_palette.md): deep-red/black/white showcase palette and 3-point lighting ratios.
- [`references/materials_and_scales.md`](./references/materials_and_scales.md): Cycles AO, Pointiness, clearcoat, micro-grain, and spatial masking.
- [`references/camera_and_motion.md`](./references/camera_and_motion.md): focal lengths, 3/4 angles, DOF, slow motion, and still previews.
- [`references/mist_and_sound.md`](./references/mist_and_sound.md): soft-edged volumetric mist, 2D overlays, and 48 kHz English audio.
- [`references/common_mistakes.md`](./references/common_mistakes.md): real pitfalls from past renders.
- [`presets/showcase_red_black_white.yaml`](./presets/showcase_red_black_white.yaml): reusable brand-palette lighting and grade preset.
