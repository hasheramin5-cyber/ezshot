# Models and 3D Scans

How to source, verify, orient, and shade 3D models cleanly in EzShot.

## 1. Check Licenses Before Downloading

- Prefer `CC0-1.0` (public domain) or `CC-BY-4.0` (commercial OK with author credit).
- Never commit large third-party `.glb`, `.gltf`, `.obj`, or `.fbx` files into Git. Store them under `.ezshot_cache/assets/<name>/` (git-ignored).
- Read embedded GLB JSON extras (`asset.extras`) and the source page API to confirm title, author, source URL, and license before rendering.
- Always record exact credits in `CREDITS.md` and `THIRD_PARTY_LICENSES.md`.

## 2. Always Probe Orientation First

Never guess camera angles on a downloaded 3D model. Render a fast 4-view probe (`front`, `right`, `back`, `left` at `480x270`, 8 samples) in Blender first:

- Normalize the mesh height (for example `3.2m`) and ground the bottom cleanly at `z = 0.0`.
- Apply location, rotation, and scale transforms so shader distances match real world meters.
- Inspect the 4 images directly to pick the strongest 3/4 silhouette angle.

## 3. Finding Sub-Part Coordinates on Joined Scans

Many high-poly scans merge separate parts (such as a dragon and a pearl) into one untextured mesh. Watch out for hidden parent Empties created by the glTF importer:

- Always preserve the visual pose, unparent the joined mesh with `matrix_world` baked into vertices, remove the empty parent, and re-ground `z_min = 0.0`. Only then do `v.co`, Cycles `Geometry -> Position`, lights, and attached curves share the exact same world coordinates.
- Use a quick vertex slice query on the baked mesh to locate exact `(x, y, z)` centers and radii. For a sphere clasped by claws, detect its center from the claw-free upper crown (`z > 3.11`) so fingers do not skew the center.
- Anchor added curves (such as whiskers) directly onto the nearest real vertex on the intended dome (for example upper snout above the open mouth), then lerp slightly inward so no cut cap floats free.

## 4. Keep Core Code License-Clean

Apache 2.0 code outside `renderers/blender_worker/` only passes JSON specs and file paths. Mesh imports and `bpy` operations stay strictly inside `renderers/blender_worker/`.
