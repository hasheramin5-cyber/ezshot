# EzShot Progress

## Done

- **Milestone 0 (PR #1, merged into `ezshot`):**
  - Installed and verified Blender `5.2.3 LTS` and FFmpeg/ffprobe `9.1` (`GPL-3.0`).
  - Dual-license boundary enforced in CI (`Apache-2.0` core vs `GPL-3.0-or-later` `renderers/blender_worker/`).
  - `ezshot doctor --probe-blender` passed on Windows 11 laptop.
- **Task 1: Brand and README (PR #3, merged into `ezshot`):**
  - Saved original logo at `assets/ezshot-logo-original.png`.
  - Traced light and dark pure three-color SVG logos (`#000000`, `#FFFFFF`, `#FF0000`) plus 4 flat square badges.
  - Rewrote short clean `README.md` and added `AGENTS.md` requiring README and website updates on every new feature PR.
- **Task 2: Website Preview (PR #4, merged into `ezshot`):**
  - Built static minimal three-color interactive website in `docs/` with film slate header, theme invert toggle, scroll timeline, before/after slider, preset switcher, copy buttons, and LIVE vs PLANNED cards.
  - Added `tests/test_website_hygiene.py` blocking grey colors, gradients, secrets, personal paths, and em/en dashes.
  - Kept repository private and GitHub Pages unpublished.
- **Task 3: Option A CC0 Realism Upgrade (branch `feat/option-a-realism`):**
  - Brought forward Milestone 1 core pipeline (`quality`, `project`, `inspect_frame`, `renderer`, `chunk_pipeline`, `cli`) and `cycles`/`cycles_fast`/`eevee` comparison modes.
  - Added `src/ezshot/assets_manager.py` and `ezshot fetch-assets` to download verified `CC0-1.0` assets from Poly Haven and write `CREDITS.md`.
  - Upgraded `renderers/blender_worker/tea_scene.py` with `brown_planks_09` 2K photo wood and faint cup-ring wear, `comfy_cafe` 2K interior HDRI, `clay_plaster` wall, `ceramic_vase_02` and `potted_plant_02` background props, sculpted concave stainless-steel teaspoon, and organically curling steam wisps.
  - Rendered and inspected `exports/m1_stills/option_a_cc0_real.png` (`1280x720`, 48 samples, `195.97s`, QA PASS, `clipped_white=2.01%`, `crushed_black=0.01%`, 0 warnings).
  - Synced `README.md` sample image and `docs/` before/after slider, preset card, and LIVE status in the same pull request.

## Next

- Wait for user review of the new Option A still beside the old one.
- After approval: render a small low-quality motion test to check camera push-in, steam motion, and flicker, then share a real time estimate before the full 5-second video.
- Wait for user approval before making the repository public or publishing GitHub Pages.

## Problems

- CPU rendering on this laptop (Intel i7-1355U, integrated UHD graphics, 8 GB RAM) takes ~3.3 minutes per 1280x720 `cycles_fast` 48-sample frame.
- Minor visual notes on new Option A still: left ceramic vase is bright near the frame edge, tea color leans copper-orange in strong HDRI backlight (can raise absorption density), and potted plant foliage sits mostly above the frame while the terracotta pot fills the bokeh.
- I have only read about the Blood and Bloodshot launch videos and have not watched them.
