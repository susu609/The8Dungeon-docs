"""Render an offline CharacterScreen preview from Java draw calls and a local client JAR."""
import argparse
import hashlib
import io
import json
import math
import subprocess
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageChops

from primitives import Primitives

from trace import CLASSES, SCREEN, trace

CLIENT_SHA1 = "0c3ec587af28e5a785c0b4a7b8a30f9a8f78f838"


class Vanilla:
    def __init__(self, jar):
        self.jar = jar
        self.sources = {}

    def read(self, name):
        path = "assets/minecraft/" + name
        data = self.jar.read(path)
        self.sources[path] = hashlib.sha256(data).hexdigest()
        return data

    def image(self, name):
        return Image.open(io.BytesIO(self.read("textures/" + name))).convert("RGBA")


class Font:
    def __init__(self, assets):
        self.glyphs = {}
        self.advance = {}
        self.load(assets, "default")

    def load(self, assets, name):
        for provider in json.loads(assets.read("font/" + name + ".json"))["providers"]:
            kind = provider["type"]
            if kind == "reference":
                self.load(assets, provider["id"].split(":", 1)[-1])
            elif kind == "space":
                self.advance.update(provider["advances"])
            elif kind == "bitmap":
                sheet = assets.image(provider["file"].split(":", 1)[-1])
                rows = provider["chars"]
                w, h = sheet.width // len(rows[0]), sheet.height // len(rows)
                height = provider.get("height", 8)
                for y, row in enumerate(rows):
                    for x, key in enumerate(row):
                        if key == "\0" or key in self.glyphs:
                            continue
                        glyph = sheet.crop((x*w, y*h, (x+1)*w, (y+1)*h))
                        right = glyph.getchannel("A").getbbox()
                        if not right:
                            continue
                        advance = int(right[2] * height / h + .5) + 1
                        glyph = glyph.resize((max(1, w*height//h), height), Image.Resampling.NEAREST)
                        self.glyphs[key] = glyph, 7-provider["ascent"]
                        self.advance[key] = advance

    def width(self, text):
        missing = set(text) - self.advance.keys()
        if missing:
            raise ValueError(f"Unsupported glyphs in bitmap providers: {sorted(missing)}")
        return math.ceil(sum(self.advance[c] for c in text))

    def draw(self, image, text, x, y, rgb, centered=False):
        width = self.width(text)
        if centered:
            x -= width // 2
        for key in text:
            if key in self.glyphs:
                glyph, offset = self.glyphs[key]
                mask = glyph.getchannel("A")
                for color, shadow in [(tuple(c//4 for c in rgb), 1), (rgb, 0)]:
                    layer = Image.new("RGBA", glyph.size, (*color, 255))
                    layer.putalpha(mask)
                    image.alpha_composite(layer, (x+shadow, y+offset+shadow))
            x += int(self.advance[key])


def sliced_axis(target, source, border):
    """Yield (destination offset, texture offset, length)."""
    if target == source:
        yield 0, 0, source
        return
    border = min(border, target // 2)
    yield 0, 0, border
    span = target - border * 2
    tile = source - border * 2
    count = (span + tile - 1) // tile
    offset = border
    for index in range(count):
        length = (index + 1) * span // count - index * span // count
        yield offset, border + (tile - length) // 2, length
        offset += length
    yield target - border, source - border, border


def button_texture(canvas, sheet, x, y, width, height, active, highlighted):
    start = 46 if not active else (86 if highlighted else 66)
    for dx, sx, w in sliced_axis(width, 200, 20):
        for dy, sy, h in sliced_axis(height, 20, 4):
            if w and h:
                piece = sheet.crop((sx, start + sy, sx+w, start+sy+h))
                canvas.alpha_composite(piece, (x+dx, y+dy))


def button_label(canvas, font, label, x, y, width, height, active, seconds):
    left, right = x + 2, x + width - 2
    baseline = (2*y + height - 9) // 2 + 1
    color = (255, 255, 255) if active else (160, 160, 160)
    overflow = font.width(label) - (right-left)
    if overflow <= 0:
        font.draw(canvas, label, (left+right)//2, baseline, color, centered=True)
    elif right > left:
        period = max(overflow * 0.5, 3)
        phase = math.sin(math.pi / 2 * math.cos(math.tau * seconds / period)) / 2 + 0.5
        clip = Image.new("RGBA", (right-left, height))
        font.draw(clip, label, -int(phase * overflow), baseline-y, color)
        canvas.alpha_composite(clip, (left, y))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mod", type=Path, required=True, help="Trusted The8Dungeon checkout")
    parser.add_argument("--client", type=Path, required=True)
    parser.add_argument("--jdk-bin", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--width", type=int, default=480, help="Logical GUI width")
    parser.add_argument("--height", type=int, default=270, help="Logical GUI height")
    parser.add_argument("--scale", type=int, choices=(1, 2, 3, 4), default=2)
    parser.add_argument("--mouse", nargs=2, type=int, default=(-1, -1), metavar=("X", "Y"))
    parser.add_argument("--time-ms", type=int, default=0, help="Clock for scrolling labels")
    parser.add_argument("--screen", choices=("character", "character-v2"), default="character")
    parser.add_argument("--tab", choices=("class", "equipment", "traits", "review"), default="class")
    parser.add_argument("--class", dest="character_class", choices=("classless", "rogue"), default="classless")
    parser.add_argument("--select", default="", help="Comma-separated equipment and trait ids")
    parser.add_argument("--scroll", type=int, default=0)
    args = parser.parse_args()
    preview = Path(__file__).resolve().parent / "CharacterCreationV2.java" if args.screen == "character-v2" else None
    if preview and (args.width < 480 or args.height < 270):
        parser.error("V2 requires a logical GUI of at least 480x270")
    if args.scroll < 0:
        parser.error("Scroll must be nonnegative")
    if not 320 <= args.width <= 1920 or not 240 <= args.height <= 1080:
        parser.error("Logical GUI dimensions must be within 320×240 and 1920×1080")
    repo = args.mod.resolve()
    lang = Path("src/main/resources/assets/susu609/lang/en_us.json")
    source_hashes = {str(path): hashlib.sha256((repo/path).read_bytes()).hexdigest()
                     for path in (SCREEN, CLASSES, lang)}
    with args.client.open("rb") as stream:
        if hashlib.file_digest(stream, "sha1").hexdigest() != CLIENT_SHA1:
            parser.error("Expected the official Minecraft Java 1.20.1 client JAR")
    state = (args.tab, args.character_class, args.select, str(args.scroll)) if preview else ()
    calls = trace(repo, args.jdk_bin.resolve(), args.width, args.height, *args.mouse, preview=preview, state=state)
    canvas = Image.new("RGBA", (args.width, args.height))
    missing = set()
    with ZipFile(args.client) as jar:
        assets = Vanilla(jar)
        strings = json.loads(assets.read("lang/en_us.json"))
        strings.update(json.loads((repo/lang).read_text(encoding="utf-8")))
        font = Font(assets)
        widgets = assets.image("gui/widgets.png")
        background = assets.image("gui/options_background.png")
        background = ImageChops.multiply(background, Image.new("RGBA", background.size, (64, 64, 64, 255)))
        primitives = Primitives(assets, repo / "src/main/resources/assets")
        for kind, *values in calls:
            if kind in {"scissor", "unscissor"}:
                primitives.clip_command(kind, values)
                continue
            layer = Image.new("RGBA", canvas.size) if primitives.clips else canvas
            if primitives.draw(layer, kind, values):
                primitives.composite(canvas, layer)
                continue
            if kind == "background":
                for y in range(0, args.height, background.height):
                    for x in range(0, args.width, background.width):
                        layer.alpha_composite(background, (x, y))
                primitives.composite(canvas, layer)
                continue
            if kind == "item_count":
                label, x, y = values
                font.draw(layer, label, int(x)+17-font.width(label), int(y)+9, (255,255,255))
                primitives.composite(canvas, layer)
                continue
            key, *coords = values
            if key.startswith("$literal:"):
                label = key[len("$literal:"):]
            else:
                if key not in strings:
                    missing.add(key)
                label = strings.get(key, key)
            if kind == "button":
                x, y, w, h = map(int, coords[:4])
                hovered, active, focused = (value == "true" for value in coords[4:])
                button_texture(layer, widgets, x, y, w, h, active, hovered or focused)
                button_label(layer, font, label, x, y, w, h, active, args.time_ms / 1000)
            elif kind in {"text", "center"}:
                x, y, color = map(int, coords)
                rgb = tuple((color >> shift) & 255 for shift in (16, 8, 0))
                font.draw(layer, label, x, y, rgb, centered=kind == "center")
            else:
                raise ValueError(f"Unsupported recorded draw call: {kind}")
            primitives.composite(canvas, layer)
        if primitives.clips:
            raise ValueError("Unclosed scissor region")
    target = args.output
    target.mkdir(parents=True, exist_ok=True)
    png = target / ("character-creation-v2.png" if preview else "character-screen.png")
    canvas.resize((args.width*args.scale, args.height*args.scale), Image.Resampling.NEAREST).save(png)
    manifest = {
        "kind": "offline design preview" if preview else "offline preview", "locale": "en_us",
        "screen": "CharacterCreationV2" if preview else "CharacterScreen",
        "logical_size": list(canvas.size), "scale": args.scale, "mouse": args.mouse,
        "time_ms": args.time_ms,
        "commit": subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"], text=True).strip(),
        "tool_commit": subprocess.check_output(["git", "-C", str(Path(__file__).resolve().parent), "rev-parse", "HEAD"], text=True).strip(),
        "mod_dirty": bool(subprocess.check_output(["git", "-C", repo, "status", "--porcelain"], text=True).strip()),
        "tool_dirty": bool(subprocess.check_output(["git", "-C", str(Path(__file__).resolve().parent), "status", "--porcelain"], text=True).strip()),
        "png": {"file": png.name, "sha256": hashlib.sha256(png.read_bytes()).hexdigest()},
        "source_sha256": source_hashes, "client_sha1": CLIENT_SHA1,
        "vanilla_asset_sha256": assets.sources, "missing_translations": sorted(missing),
        "draw_calls": calls,
        "mod_asset_sha256": primitives.sources,
        "preview_state": dict(zip(("tab", "class", "select", "scroll"), state)) if preview else None,
        "preview_java_sha256": hashlib.sha256(preview.read_bytes()).hexdigest() if preview else None,
        "tool_source_sha256": {name: hashlib.sha256((Path(__file__).parent / name).read_bytes()).hexdigest() for name in ("render.py", "trace.py", "primitives.py")},
        "limitations": ["2D skin and flat generated item sprites; no Forge runtime, baked 3D models, enchantment glint or arbitrary item tints"] if preview else [],
    }
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
