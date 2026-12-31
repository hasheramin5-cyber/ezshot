# Lighting and Color Palette

How to make renders look shot on a film set while matching a clear brand palette.

## 1. Brand Showcase Palette (Deep Red, Black, and White)

- Let **deep red** dominate the subject (imperial crimson, oxblood lacquer, rich subsurface depth).
- Use **obsidian black** for negative space, shadows, and deep scale crevices.
- Use **pure white** for sharp rim lights, specular highlights, and key focal objects (such as a glowing white pearl).
- Allow tiny hints of other colors only where they add physical realism.

## 2. Avoid Flat HDRI Washout

- Bright outdoor HDRIs often add unwanted coastal horizons, buildings, or muddy colors behind studio hero subjects.
- For showcase hero shots, set `sky_preset: none` with a near-black background (`[0.004, 0.004, 0.005]`) and carve the subject with directional `area` lights.
- Keep `spread_deg` narrow (`45` to `72` degrees) on rim lights so light wraps sharply around edges without flooding the background.

## 3. Three-Point Cinematic Ratio

- **Key light:** Crisp white from a 3/4 front-high angle to reveal texture and carved relief.
- **Back rim light:** Strong white or deep crimson from behind to separate the silhouette cleanly from dark mist.
- **Subtle fill / under bounce:** Gentle deep red fill so shadows stay rich crimson-black instead of flat muddy grey.
- Use `AgX` with `AgX - High Contrast` for natural filmic highlight roll-off.
