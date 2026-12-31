# Camera and Motion

Practical framing, lens choices, and slow cinematic movement rules.

## 1. Lens Selection

- **Hero close-medium portrait:** `65mm` to `85mm`, `f/2.8` to `f/3.5`. Compresses background mist, keeps scales sharp, and avoids wide-angle distortion.
- **Full-body showcase / establishing shot:** `42mm` to `50mm`, `f/4.0`. Shows the entire silhouette and floor reflection with comfortable breathing room.

## 2. Always Favor 3/4 Angles

Head-on framing hides jaw depth, snout silhouette, and neck curvature. Rotate the camera 35 to 55 degrees off-center so you see roaring jaws, carved spine crests, raised limbs, and focal props together in one clean outline.

## 3. Slow, Confident Motion

- Keep 5-second showcase moves subtle (for example a `0.3m` to `0.5m` smoothstep push-in or gentle arc).
- Enable fixed sampling seed (`seed = 42`, `use_animated_seed = False`) and `use_persistent_data = True` inside chunk renders to cut denoising flicker and avoid rebuilding 1M-face BVHs every frame.
- Focus depth of field directly on the subject's eyes/head (or pearl) and check sharpness with `ezshot inspect`.

## 4. Always Preview Stills First

Render and visually inspect stills at `1280x720` (`standard` default) before committing to multi-frame video renders. Keep final videos at or under the 15-minute (900 seconds) cap.
