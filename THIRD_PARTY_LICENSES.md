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

## Voice Models (Milestone 3 Audit Required)

None installed in Milestone 0. Before adopting any offline TTS engine for
English, Urdu, or Hindi, EzShot will audit and record the license of:

- Engine source code (and any GPL speech frontend such as `espeak-ng`, which
  would require separate-process isolation if used)
- Each voice model's trained weight license
- Each underlying training dataset's license (excluding non-commercial defaults)

## 3D Models, HDRIs, Textures, and Audio Assets

Five public-domain (`CC0-1.0`) assets from Poly Haven are fetched locally into
`.ezshot_cache/assets/` (git-ignored) by `ezshot fetch-assets` for the tea shot:

- `comfy_cafe` (HDRI, Sergej Majboroda, `CC0-1.0`)
- `brown_planks_09` (2K PBR texture set, Rob Tuytel, `CC0-1.0`)
- `clay_plaster` (1K PBR texture set, Amal Kumar, `CC0-1.0`)
- `ceramic_vase_02` (1K glTF model, James Ray Cock, `CC0-1.0`)
- `potted_plant_02` (1K glTF model, Rico Cilliers, `CC0-1.0`)

Full provenance and source URLs live in [`CREDITS.md`](./CREDITS.md).
