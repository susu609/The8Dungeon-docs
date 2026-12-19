---
name: the8dungeon-image-to-pixel-art
description: Convert original or authorized concept art to Minecraft-style pixel textures for The8Dungeon, including Relics and item icons; resize images, limit palettes, preview, and export transparent PNG.
---

# The8Dungeon Image to Pixel Art

1. If designing a Relic, settle the gameplay effect first. Design an original concept with visible light and shadow planes before converting it.
2. Use `tools/image-to-pixel-art/index.html` offline, or run the CLI from the docs repository root with Python 3 and Pillow:

```bash
python3 tools/image-to-pixel-art/convert.py input.png output.png --size 16 --colors 16 --preview output-preview.png
```

3. Default to 16×16 RGBA, at most 16 visible RGB colors, nearest-neighbor sampling, centered aspect-ratio-preserving fit, no dithering, and alpha values 0/255. The palette uses weighted median cut and deterministic centroid refinement; it is an independent implementation.
4. Inspect the native-size result and integer-scaled preview. Preserve recognizable shape, directional lighting, material contrast, and sharp edges. Avoid copying specific existing assets.
5. Deliver the verified native PNG and optional preview. Do not overwrite the source. Only change the mod repository when explicitly requested, following its `AGENTS.md` and `docs/agents/repo-reading.md`.

Open the browser tool locally, drag/paste an image, and download the generated PNG. All processing runs offline.
