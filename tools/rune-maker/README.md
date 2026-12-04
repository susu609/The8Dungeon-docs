# Rune Maker v1.1

Rune Forge v0.4 is the canonical renderer for The8Dungeon rune textures. Use actual generated PNGs, not ImageGen or SVG substitutes.

## Installation
Place the Rune Maker v1.1 package in this directory (including SKILL.md, requirements.txt, scripts/render.py, scripts/batch.py, and references/rune-generator-v4.html). The package itself must be uploaded separately; this README is an integration guide.

Install Python dependencies with `pip install -r requirements.txt` and provide Chromium (default /usr/bin/chromium).

## Usage
- Single rune: `python scripts/render.py config.json output_dir`
- Starter set: `python scripts/batch.py output_dir`

Read SKILL.md before rendering. Inspect variants, verify transparent 64x64 textures and keep reproducible configs. Core uses 4x4 blocks, halo uses 1x1 pixels. Prefer quality >=80 and inspect visually.

Manual edits use `edits.core` and `edits.aura` arrays of [index, boolean] pairs; true adds, false removes. Core index=y*16+x; aura index=y*64+x. Quality is scored before manual edits.

Do not substitute a different renderer if the package is missing.
