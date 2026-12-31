# EzShot Blender Worker (`GPL-3.0-or-later`)

All files in this directory (`renderers/blender_worker/`) are licensed under the
**GNU General Public License v3.0 or later** (`GPL-3.0-or-later`). See
[`LICENSE`](./LICENSE) in this folder for the full license text.

## Why This Folder Uses GPL-3.0-or-later

Scripts in this directory import Blender's Python API (`bpy`). Because Blender
is licensed under the GPL, published scripts that call `bpy` must be released
under a GPL-compatible license.

## Isolation Boundary

- This is the **only** directory in EzShot allowed to import `bpy`, `bmesh`,
  `mathutils`, or any other Blender module.
- It is executed only as an independent external subprocess:
  `blender --background --factory-startup --python renderers/blender_worker/worker.py -- ...`
- It communicates with the Apache-2.0 EzShot core (`src/ezshot/`) solely via
  plain JSON files and output image files on disk.
- `tests/test_license_boundary.py` verifies on every CI run that no file outside
  this directory imports Blender modules.
