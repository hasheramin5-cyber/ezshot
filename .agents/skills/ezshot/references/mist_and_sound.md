# Mist, Overlays, and Sound

How to add atmosphere, razor-sharp typography, and synced English audio.

## 1. Soft-Edged Volumetric Mist

Never leave a plain cube around a volumetric cloud shader; visible flat box corners break realism immediately. Always multiply 3D noise density by an ellipsoidal radial falloff driven from `Generated` texture coordinates (`distance` from `[0.5, 0.5, 0.5]` mapped from `0.16..0.49` down to `1.0..0.0`).

- Place one cool/white backlit halo behind the silhouette (`density = 0.20` to `0.26`).
- Place one darker low-lying curl near the floor (`density = 0.18` to `0.30`).

## 2. Crisp 2D Titles and Logos

Use `scene.overlays` (Pillow + FFmpeg alpha compositing) instead of low-sample 3D text whenever you want razor-sharp typography or clean brand logos. Keep fade-in and fade-out short (`0.2s` to `0.4s`) and check contrast against the underlying frame.

## 3. English Narration and 48 kHz Audio Mix

- EzShot supports one natural Apache-2.0 English voice (`en_af_heart`, Kokoro-82M Grade A via optional `uv sync --dev --extra voice`).
- Attach user-recorded voice clips (`.wav`, `.mp3`, `.m4a`, `.flac`, `.ogg`) using `kind: recording`.
- Mark background music `duck_under_voice: true` and `loop_to_duration: true` so EzShot applies a smooth `-10 dB` ducking envelope whenever narration speaks.
- EzShot normalizes loudness (BS.1770 `loudnorm`), muxes AAC at `48 kHz`, and verifies audio/video duration delta (`< 0.15s`) via `ffprobe`.
