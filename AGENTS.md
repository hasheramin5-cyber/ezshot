# EzShot Agent and Contributor Rules

These rules apply to every human and AI agent working in this repository.

## Documentation and Website Sync (Required)

Every new feature must update `README.md` and the website (`docs/`) in the same pull request.
Do not mark a planned feature as live until it is implemented and tested on branch `ezshot`.
After every finished video, record what worked (models, lighting, materials, camera, mist, sound, and mistakes) in `.agents/skills/ezshot/references/` and presets.

## Brand and Media Rules

- Use the user's original logo image (`assets/ezshot-logo-original.png`) as the hero in both `README.md` and `docs/index.html`.
- Logo SVGs, README badges, and website UI files must use only three colors: pure black `#000000`, pure white `#FFFFFF`, and pure red `#FF0000`.
- No grey, no gradients, no opacity tints in CSS/HTML/SVG, and square corners (`border-radius: 0`).
- This rule applies to branding and web UI only. Rendered 3D images and videos can use full natural color.
- Show only real final approved results as video in `README.md` (animated WebP linked to the MP4) and on the website (native video player). No tea images, no before/after comparisons, no draft or example images.
- Keep zero sample media in `README.md` and `docs/` until the user approves the final Chinese dragon benchmark video.

## Writing Style

- Use clear, natural, short English in README, website, docs, commits, pull requests, and reviews.
- Do not use double dashes or em dashes in written text. Command flags inside code (such as `--at`) are fine.
- No hype and no filler.
- Be truthful. Never claim a test you did not run, and label self-reviews clearly as self-reviews.

## Licensing Boundary

- Code outside `renderers/blender_worker/` is Apache 2.0 and must never import `bpy`, `bmesh`, `mathutils`, or any Blender module.
- Code inside `renderers/blender_worker/` is GPL-3.0-or-later and runs only in a separate Blender subprocess.
- Record the exact license of every third-party model, texture, HDRI, voice model, and package.

## User Privacy and Safety

- Always ask the user where to save rendered videos. Never save user videos inside the EzShot installation folder.
- Never commit secrets, tokens, passwords, or personal local file paths.
- Ask before spending money, installing system software, deleting important user files, publishing the website, or making the repository public.

## Repository Automation

- `.github/dependabot.yml` checks `uv` and `github-actions` monthly against branch `ezshot`.
- Merge patch and minor Dependabot updates only after local and GitHub Actions CI checks pass. Review major updates carefully and inform the user before merging.
- `.coderabbit.yaml` configures automated PR reviews against branch `ezshot`. Fix valid review comments before merging.

## Releases

- Use semantic version tags with clear release notes (no double dashes or em dashes).
- Publish a GitHub pre-release after each merged feature.
- Publish `v1.0.0` or a full Latest release only after asking the user first.

## Git Workflow

- Default branch is `ezshot` (not `main`).
- Create one branch per task from `ezshot`, make small clear commits, and open a pull request back into `ezshot`.
- Merge only after local tests and GitHub Actions CI pass.
- Never force-push or delete git history.
