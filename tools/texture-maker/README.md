# Texture Maker

AI-first offline pixel renderer for Minecraft Java Edition 1.20.1.
Requires Python 3.11+ and Pillow. Run from the docs repository root.
Install Pillow in a virtual environment with `python -m pip install Pillow`.

## Local assets

Pass the official client JAR with `--client` (SHA-1 verified), Forge's
local client-extra JAR with `--extra`, a trusted mod checkout with
`--mod`, and optional resource packs with `--pack`.
Extra and pack arguments accept ZIP/JAR files or directories containing
`assets/`. Repeat them as needed. Later sources override earlier sources:
client, extra, mod main resources, mod generated resources, packs.
This is the tool's explicit precedence, not an emulation of Forge's
runtime resource manager. Extra archives are not version-verified.
Use local assets only; never commit or redistribute imported vanilla archives.

Locate the actual client-extra archive in your Forge/Gradle cache;
its path depends on the development environment. The official client
is optional when an extra archive provides the required textures.

```bash
python tools/texture-maker/render.py --extra /path/to/client-extra.jar list --filter minecraft:block/
python tools/texture-maker/render.py --extra /path/to/client-extra.jar inspect minecraft:block/oak_planks.png
python tools/texture-maker/render.py --extra /path/to/client-extra.jar --mod ../The8Dungeon render tools/texture-maker/examples/wood.json --output /tmp/the8-texture
```

## Recipe v1

Coordinates are integers in native texels. Rectangles use [x,y,width,height].
Define named regions manually from verified model UVs. Operations are clipped
by validation, not silently truncated. Layers execute in array order.
Supported operations: fill, erase, line (one pixel wide), pixel, asset.
Asset layers accept crop, at, flipX, flipY and rotate (0/90/180/270 degrees
counterclockwise). Asset layers alpha-composite without resizing.
Output is RGBA PNG, nearest-neighbor preview, and manifest with recipe,
source asset, and raw pixel SHA-256 hashes.

## Agent workflow

1. List and inspect real assets; verify asset IDs, dimensions and palette.
2. Obtain model UVs from the actual model. Do not guess.
3. Write a versioned recipe with explicit regions and local coordinates.
4. Render to a temporary directory, review preview and original PNG.
5. Adjust only relevant layers and rerender; compare pixel hashes.
6. Copy only the approved output into the mod resource directory.

Missing assets, unsupported operations and out-of-bounds coordinates fail.
This initial CLI does not parse Blockbench automatically, generate procedural
materials, preview a 3D model, or validate full UV coverage. Animated texture
metadata and Minecraft resource pack runtime behavior are not interpreted.
