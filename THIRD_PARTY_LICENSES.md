# Third-Party Licenses

EzShot separates its own code into two licenses:

- **EzShot core, CLI, tests, and docs:** `Apache-2.0` (see [`LICENSE`](./LICENSE))
- **`renderers/blender_worker/`:** `GPL-3.0-or-later` (see [`renderers/blender_worker/LICENSE`](./renderers/blender_worker/LICENSE))

Below is the audited license inventory for every external tool and locked Python
dependency used in Milestone 0.

## External Command-Line Tools (Not Bundled)

Both tools are installed separately by the user and invoked strictly as external
command-line subprocesses.

| Tool | Tested Version | License | How EzShot Uses It |
| --- | --- | --- | --- |
| Blender LTS | `5.2.3` (`BlenderFoundation.Blender --version 5.2.3`) | `GPL-3.0-or-later` | External headless renderer running `renderers/blender_worker/worker.py` |
| FFmpeg / ffprobe | `9.1` (`Gyan.FFmpeg` full build) | `GPL-3.0` (`--enable-gpl --enable-version3`) | External encoder, muxer, and stream verifier |

## Locked Python Dependencies (`uv.lock`)

Versions and license expressions read directly from the installed `.venv`
package metadata.

### Runtime Dependencies

| Package | Locked Version | License |
| --- | --- | --- |
| `annotated-doc` | `0.0.7` | `MIT` |
| `annotated-types` | `0.9.0` | `MIT` |
| `colorama` | `0.4.6` | `BSD` (PyPI classifier) |
| `markdown-it-py` | `4.4.0` | `MIT` (PyPI classifier) |
| `mdurl` | `0.1.2` | `MIT` (PyPI classifier) |
| `numpy` | `2.6.0` | `BSD-3-Clause AND 0BSD AND MIT AND CC0-1.0` |
| `pillow` | `13.0.0` | `MIT-CMU` |
| `pydantic` | `2.14.4` | `MIT` |
| `pydantic-core` | `2.50.5` | `MIT` |
| `pygments` | `2.21.1` | `BSD-2-Clause` |
| `pyyaml` | `6.0.5` | `MIT` |
| `rich` | `15.0.0` | `MIT` |
| `shellingham` | `1.5.4` | `ISC` |
| `typer` | `0.35.0` | `MIT` |
| `typing-extensions` | `4.16.0` | `PSF-2.0` |
| `typing-inspection` | `0.4.5` | `MIT` |

### Development Dependencies

| Package | Locked Version | License |
| --- | --- | --- |
| `iniconfig` | `2.3.1` | `MIT` |
| `packaging` | `26.4` | `Apache-2.0 OR BSD-2-Clause` |
| `pluggy` | `1.7.0` | `MIT` |
| `pytest` | `9.2.0` | `MIT` |
| `ruff` | `0.17.8` | `MIT` |

## Voice Engines and Models (Audited)

Optional extra installed only via `uv sync --dev --extra voice` (kept out of
base installs and CI so core stays lightweight).

| Component | Version / ID | License | Commercial-Safe? | Notes |
| --- | --- | --- | --- | --- |
| `sherpa-onnx` + `sherpa-onnx-core` | `2.0.4` | `Apache-2.0` | Yes | Local offline ONNX TTS runtime (optional extra) |
| Kokoro-82M (`kokoro-int8-multi-lang-v1_0`) | `v1.0` | `Apache-2.0` | Yes | Single English voice (`en_af_heart`, Grade A female) |

User-recorded voice clips (`.wav`, `.mp3`, `.m4a`, `.flac`, `.ogg`) also work
with full 48 kHz mixing, music auto-ducking, loudness normalization, and sync.

## 3D Models, HDRIs, Textures, and Audio Assets

Assets are stored locally under `.ezshot_cache/assets/` (git-ignored) and are
not committed to Git. Key audited showcase assets include:

- `dragon_with_pearl` ("Dragon with pearl", **Artec 3D** / `E_G_`, `CC-BY-4.0`,
  [Sketchfab](https://sketchfab.com/3d-models/dragon-with-pearl-93d65f56fdd34311ad55112f90ba4a82))
  Main showcase Chinese dragon scan (~999k faces). Commercial use allowed with attribution.
- `the_sky_is_on_fire` (HDRI, Greg Zaal and Rico Cilliers, `CC0-1.0`)
- `comfy_cafe` (HDRI, Sergej Majboroda, `CC0-1.0`)
- `brown_planks_09` (2K PBR texture set, Rob Tuytel, `CC0-1.0`)
- `clay_plaster` (1K PBR texture set, Amal Kumar, `CC0-1.0`)
- `ceramic_vase_02` (1K glTF model, James Ray Cock, `CC0-1.0`)
- `potted_plant_02` (1K glTF model, Rico Cilliers, `CC0-1.0`)

Full provenance and source URLs live in [`CREDITS.md`](./CREDITS.md).
