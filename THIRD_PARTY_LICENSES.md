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
| `pillow` | `11.3.0` | `MIT-CMU` |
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
| `pytest` | `8.4.2` | `MIT` |
| `ruff` | `0.17.8` | `MIT` |

## Voice Engines and Models (Audited)

Optional extra installed only via `uv sync --dev --extra voice` (kept out of
base installs and CI so core stays lightweight).

| Component | Version / ID | License | Commercial-Safe? | Notes |
| --- | --- | --- | --- | --- |
| `sherpa-onnx` + `sherpa-onnx-core` | `2.0.4` | `Apache-2.0` | Yes | Local offline ONNX TTS runtime (optional extra) |
| Kokoro-82M (`kokoro-int8-multi-lang-v1_0`) | `v1.0` | `Apache-2.0` | Yes | English (`af_heart`, `am_michael`) and Hindi (`hf_alpha`, `hm_omega`) weights; archive includes `espeak-ng-data` (`GPL-3.0-or-later` data files) |
| `ur_PK-fasih-medium` | `v2` (2026) | `MIT` model card | No (caveat) | v1 was initialized from `hi_IN-rohan-medium` (IIT Madras Indic TTS, no resale). Offered only as a preview; use recorded Urdu audio for commercial work. |
| Piper `hi_IN-pratham` / `hi_IN-priyamvada` | N/A (not used) | `CC BY-NC-SA 4.0` | No | Audited and excluded in favor of Kokoro Hindi |
| Piper `en_US-lessac-medium` | N/A (not used) | Blizzard 2013 research terms | No | Audited and excluded in favor of Kokoro English |
| Meta MMS Urdu (`facebook/mms-tts-urd`) | N/A (not used) | `CC-BY-NC-4.0` | No | Audited and excluded |

Honest Urdu finding: no fully clean commercial-safe offline Urdu TTS voice was
verified during this audit. User-recorded Urdu audio works with full 48 kHz
mixing, music auto-ducking, loudness normalization, and MP4 sync.

## 3D Models, HDRIs, Textures, and Audio Assets

Five public-domain (`CC0-1.0`) assets from Poly Haven are fetched locally into
`.ezshot_cache/assets/` (git-ignored) by `ezshot fetch-assets` for the tea shot:

- `comfy_cafe` (HDRI, Sergej Majboroda, `CC0-1.0`)
- `brown_planks_09` (2K PBR texture set, Rob Tuytel, `CC0-1.0`)
- `clay_plaster` (1K PBR texture set, Amal Kumar, `CC0-1.0`)
- `ceramic_vase_02` (1K glTF model, James Ray Cock, `CC0-1.0`)
- `potted_plant_02` (1K glTF model, Rico Cilliers, `CC0-1.0`)

Full provenance and source URLs live in [`CREDITS.md`](./CREDITS.md).
