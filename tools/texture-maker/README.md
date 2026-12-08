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
The CLI supports explicit face UVs and integer Java-style box UVs in Blockbench models,
procedural materials and opaque UV coverage validation. It does not yet
preview a 3D model or support meshes or multiple atlases. Animated texture
metadata and Minecraft resource pack runtime behavior are not interpreted.

## Model-aware rendering

```bash
python tools/texture-maker/render.py uv model.bbmodel
python tools/texture-maker/render.py --extra /path/to/client-extra.jar render recipe.json --model model.bbmodel --output /tmp/the8-texture
python -m unittest discover -s tools/texture-maker -p 'test_*.py' -v
```

Use explicit integer face UVs or box UVs with integer dimensions and offsets. Face targets use cube names and Minecraft face names, e.g. body.north. Omit recipe regions when supplying --model. UV overlap is rejected unless --allow-overlap is specified. Painting defaults to atlas-local coordinates. Set a layer's coordinates to face to paint in oriented face-local coordinates. Material layers support wood, iron and stone, optional color and seed. Model-aware mode requires all declared face texels to be opaque with respect to zero alpha; intentionally transparent models are not supported in this mode.

### Box UV support

Box UV mode is selected by cube `box_uv` or, when absent, model `meta.box_uv`. The parser expands `from`, `to` and `uv_offset` into six Java-style face rectangles. `mirror_uv` swaps east/west regions and reverses U endpoints. Fractional dimensions and zero-thickness cubes are rejected. All overlapping face pairs are reported, including three-way overlaps. Face orientation is available through the opt-in face coordinate mode. The layout has synthetic regression fixtures; comparison against actual Blockbench exports and visual orientation verification remain outstanding.

### Face-local painting

Set `"coordinates": "face"` on a layer with a named model face target. The renderer flips atlas endpoints first, then rotates clockwise by the face rotation; 90/270 degree rotations swap local width and height. Existing atlas pixels are transformed into face space before painting and transformed back afterward. The default `atlas` mode is unchanged. The convention is covered by synthetic asymmetric fixtures; actual Blockbench visual parity still needs verification.
