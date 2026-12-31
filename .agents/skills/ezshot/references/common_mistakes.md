# Common Mistakes and Fixes

Real mistakes encountered while building EzShot, and how to avoid repeating them.

1. **Skipping visual inspection of stills:** Automated QA (`ezshot inspect`) checks brightness, clipping, and sharpness, but cannot catch awkward camera framing, washed-out mood, or blobby anatomy. Always open every still image directly.
2. **Oversized scatter particles in fog:** In the neon alley test, `scatter_scale_range: [0.5, 1.2]` turned rain streaks into giant white slabs that blew out the frame (`mean=0.918`). Keep rain/dust tiny (`0.015` to `0.045`).
3. **Unintended HDRI backgrounds:** Outdoor HDRIs (like coastal cliffs or towns) leak into the background of dramatic studio shots. Switch to `sky_preset: none` with a near-black void when building dark showcase lighting.
4. **Hard-edged volumetric boxes:** Always apply a radial falloff mask in `Generated` coordinates so mist and cloud volumes fade seamlessly to zero before reaching the bounding box edges.
5. **Head-on camera angles:** Front-on angles flatten silhouettes and hide jawlines, whiskers, and coils. Use a 3/4 view every time.
6. **Procedural anatomy vs real scans:** Simple procedural curves look stylized for complex creatures (dragons, faces, animals). Use verified `CC0` or `CC-BY-4.0` high-poly scans whenever photorealism is the goal, and record exact credits in `CREDITS.md`.
7. **Saving outputs inside the repo:** Always ask the user where to save rendered videos and stills, and enforce `ensure_external_export_dir`.
8. **Wrong YAML field names:** Keyframes use `t:` (not `time_s:`), `scatter_bounds` requires `[[xmin, ymin, zmin], [xmax, ymax, zmax]]`, and `grade.glare_mix` is `0.0` to `0.5`.
9. **Forgetting to test `video` with `ffprobe`:** Always verify frame count, resolution, and audio sync (`48 kHz`) before deleting temporary chunk frames.
10. **Ignoring glTF parent Empty transforms:** glTF imports often leave a rotated parent Empty above the mesh. Querying `v.co` before unparenting and baking `matrix_world` misplaces shader masks, point lights, and attached curves in world space.
11. **Horizontal `z_gate` cutting across spherical masks:** Placing a hard `z_gate` inside a pearl orb leaves a flat horizontal color seam. Place the `z_gate` below the sphere belly and use `AmbientOcclusion` gating to keep clasping claws dark.
12. **Anchoring whiskers on broad head bounds:** Searching the full head box lets whiskers snap onto an eye socket or inside an open roaring mouth. Restrict candidate vertices strictly to the upper snout dome above the mouth.
