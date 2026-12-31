# EzShot Progress

## Done

- Audited local machine: Windows (build 26300, 64-bit), Intel Core i7-1355U (12 logical threads), Intel UHD integrated graphics, ~7.5 GB usable RAM, ~105 GB free disk space.
- Verified `winget` package metadata and installed exact versions with verified hashes:
  - `BlenderFoundation.Blender` `--exact --version 5.2.3` (`Blender 5.2.3 LTS`, `blender-v5.2-release`, built 2026-10-22; no separate `BlenderFoundation.Blender.LTS.5.2` ID exists in winget).
  - `Gyan.FFmpeg` version `9.1` (`9.1-full_build-www.gyan.dev`, `--enable-gpl --enable-version3`, GPL-3.0).
- Verified live `uv run ezshot doctor --probe-blender`: `Result: PASS` (`Python 3.12.10`, `uv 0.11.3`, `git 2.54.0.windows.1`, `103.3 GB` free disk, dual-license files present, headless Blender subprocess returned `Cycles ready`, `Devices: CPU:13th Gen Intel Core i7-1355U`, `Worker license: GPL-3.0-or-later`).
- Fixed Blender 5.2 probe attribute lookup in `renderers/blender_worker/worker.py` (`bl_idname` instead of `identifier` on `RenderEngine.__subclasses__()`).
- Passed `ruff check .`, `ruff format --check .`, and `pytest -v` (16 passed).
- Bootstrapped default branch `ezshot` on private repository `hasheramin5-cyber/ezshot` with Apache 2.0 `LICENSE` and `.gitignore`.
- Created real dual-license separation:
  - Root/core (`src/ezshot/`, `tests/`, docs): `Apache-2.0` (`LICENSE`).
  - Blender worker (`renderers/blender_worker/`): `GPL-3.0-or-later` (`renderers/blender_worker/LICENSE`).
  - Automated AST import-boundary test in `tests/test_license_boundary.py`.
- Implemented Milestone 0 CLI (`ezshot version`, `ezshot doctor [--json] [--probe-blender]`), JSON worker protocol, pinned versions (`ezshot.versions.json`), and GitHub Actions CI targeting `ezshot` on Ubuntu and Windows.

## Next

- Wait for user approval before starting **Milestone 1**: 5-second photorealistic shot of a glass cup of tea on a wooden table, warm window light, camera slowly moving closer.
- Milestone 1 checkpoints:
  1. Show still frames for look approval.
  2. Benchmark 1 draft frame and 1 cinema frame on this laptop and share real time estimates.
  3. Render the 5-second shot for visual approval.

## Problems

- None blocking. Noted for awareness:
  - `BlenderFoundation.Blender.LTS.5.2` is not a winget package ID, so setup pins `BlenderFoundation.Blender --exact --version 5.2.3`.
  - Laptop has ~7.5 GB usable RAM and integrated Intel UHD graphics, so high-quality Cycles renders run on CPU and must isolate each shot in its own Blender process.
  - `gnu.org` timed out during GPL-3.0 download; fetched the verbatim GPL-3.0 text from the official SPDX license-list-data repository instead.
  - Voice model licenses (EN/UR/HI) and CC0 asset credits are intentionally deferred to Milestones 3 and 2 respectively, where each candidate will be audited before adoption.
