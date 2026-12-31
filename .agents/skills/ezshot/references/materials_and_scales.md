# Materials and Carved Scales

How to turn untextured 3D scans and geometry into rich, photorealistic surfaces in Blender Cycles.

## 1. Ambient Occlusion for Crevice Depth

Connect `ShaderNodeAmbientOcclusion` (`samples = 12`, tuned `Distance = 0.18` to `0.25` at ~3m subject scale) into a Color Ramp:

- Low AO (`0.12`): pure obsidian black (`#000000` feel) inside scale grooves, jaws, and folds.
- Mid AO (`0.50`): deep saturated blood crimson.
- High AO (`0.90`): rich lacquered red catching key lights.

Also invert/remap AO into `Roughness` so recessed crevices look satin-matte (`0.42`) while raised peaks catch glossy reflections (`0.14` to `0.18`).

## 2. Geometry Pointiness for Edge Highlights

On high-poly sculpted meshes (100k+ faces), `ShaderNodeNewGeometry.Pointiness` cleanly finds ridges, teeth, claws, and scale rims. Mix a brighter crimson edge tint across `[0.49, 0.60]` to make fine carving pop even in compressed 720p video.

## 3. Lacquered Clearcoat and Micro-Grain

- Layer `Coat Weight = 0.72` and `Coat Roughness = 0.09` over a deep base material for realistic carved cinnabar lacquer sheen.
- Add subtle high-frequency 3D noise (`Scale = 95`, `Bump Strength = 0.16`) so extreme close-ups never look plastic or digitally smooth.
- Keep `Subsurface Weight = 0.0` for deep crimson showcase lacquer; even small subsurface scattering (`0.06`) washes deep red out toward salmon pink under strong lights.

## 4. Spatial Shader Masking

When a key feature (such as a pearl clasped in a claw) shares the same mesh as the hero, blend its color, roughness, and subtle emission using a tight `VectorMath (DISTANCE)` sphere mask:

- Use a monotonic `MapRange` (`0.0` to `1.0`) followed by explicit clamped `SUBTRACT` from `1.0` instead of reversed `To Min`/`To Max` ranges.
- Gate recessed contact crevices with `AmbientOcclusion` (`0.22` to `0.52`) so clasping crimson claws and carved flame tongues stay dark red and obsidian instead of turning white.
- Keep any lower `z_gate` strictly below the orb belly (only cutting off the wrist) so no straight horizontal cutoff line appears across the pearl.
- Tune pearl emission around `1.85` and `Roughness = 0.08` so the white orb stays shaded and sculpted rather than clipping flat.
