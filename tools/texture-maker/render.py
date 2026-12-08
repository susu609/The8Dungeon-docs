"""Deterministic texture rendering from local Minecraft assets and JSON recipes."""
import argparse
import hashlib
import io
import json
import re
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageColor, ImageDraw
from model import read_model, material

CLIENT_SHA1 = "0c3ec587af28e5a785c0b4a7b8a30f9a8f78f838"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def asset_path(value):
    namespace, sep, name = value.partition(":")
    if not sep:
        namespace, name = "minecraft", namespace
    if not re.fullmatch(r"[a-z0-9_.-]+", namespace) or not re.fullmatch(
        r"[a-z0-9_./-]+\.png", name
    ) or any(part in ("", ".", "..") for part in name.split("/")):
        raise ValueError(f"Invalid texture ID: {value}")
    return f"assets/{namespace}/textures/{name}"


def asset_id(path):
    match = re.fullmatch(r"assets/([^/]+)/textures/(.+\.png)", path)
    return f"{match[1]}:{match[2]}" if match else None


class Assets:
    def __init__(self, paths, stack):
        self.sources = []
        self.used = {}
        for path in paths:
            path = path.resolve()
            if path.is_dir():
                root = path.parent if path.name == "assets" else path
                if not (root / "assets").is_dir():
                    raise ValueError(f"Expected a directory containing assets/: {path}")
                self.sources.append((root, None))
            else:
                self.sources.append((path, stack.enter_context(ZipFile(path))))

    def list(self):
        found = {}
        for path, archive in self.sources:
            entries = archive.namelist() if archive else (
                p.relative_to(path).as_posix() for p in (path / "assets").rglob("*.png")
            )
            for entry in entries:
                key = asset_id(entry)
                if key:
                    found[key] = str(path)
        return found

    def image(self, key):
        entry = asset_path(key)
        for root, archive in reversed(self.sources):
            if archive:
                try:
                    data = archive.read(entry)
                except KeyError:
                    continue
            else:
                path = (root / entry).resolve()
                if not path.is_relative_to(root) or not path.is_file():
                    continue
                data = path.read_bytes()
            self.used[asset_id(entry)] = {
                "source": str(root), "entry": entry, "sha256": digest(data)
            }
            with Image.open(io.BytesIO(data)) as image:
                return image.convert("RGBA")
        raise ValueError(f"Texture not found: {key}")


def integers(values, length):
    if not isinstance(values, list) or len(values) != length or any(type(v) is not int for v in values):
        raise ValueError(f"Expected {length} integer coordinates: {values}")
    return values


def rect(values, size):
    x, y, w, h = integers(values, 4)
    if min(x, y) < 0 or min(w, h) < 1 or x + w > size[0] or y + h > size[1]:
        raise ValueError(f"Rectangle {values} outside {size}")
    return x, y, x + w, y + h


def orient(tile, face, inverse=False):
    """Convert atlas to face coordinates (flip endpoints, then clockwise rotation)."""
    rotation = face.get("rotation", 0)
    if rotation not in (0, 90, 180, 270):
        raise ValueError("Face rotation must be a multiple of 90 degrees")
    if inverse and rotation:
        tile = tile.rotate(rotation, expand=True)
    if face.get("flipX"):
        tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if face.get("flipY"):
        tile = tile.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if not inverse and rotation:
        tile = tile.rotate(-rotation, expand=True)
    return tile


def render(spec, assets, faces=None):
    if spec.get("version") != 1:
        raise ValueError("Expected recipe version 1")
    w, h = integers(spec["size"], 2)
    if not (1 <= w <= 4096 and 1 <= h <= 4096):
        raise ValueError("Texture dimensions must be 1..4096")
    image = Image.new("RGBA", (w, h))
    regions = {name: rect(box, image.size) for name, box in spec.get("regions", {}).items()}
    for layer in spec["layers"]:
        name = layer.get("target")
        region = regions[name] if name is not None else (0, 0, w, h)
        x, y, right, bottom = region
        size = right - x, bottom - y
        tile = image.crop(region)
        coordinates = layer.get("coordinates", "atlas")
        if coordinates not in ("atlas", "face"):
            raise ValueError("Unknown coordinate system")
        face = None
        if coordinates == "face":
            if not faces or name not in faces:
                raise ValueError("Face coordinates require a model face target")
            face = faces[name]
            tile = orient(tile, face)
            size = tile.size
        draw = ImageDraw.Draw(tile)
        op = layer["op"]
        if op in ("fill", "erase"):
            box = rect(layer.get("rect", [0, 0, *size]), size)
            color = (0, 0, 0, 0) if op == "erase" else ImageColor.getcolor(layer["color"], "RGBA")
            draw.rectangle((box[0], box[1], box[2]-1, box[3]-1), fill=color)
        elif op == "line":
            points = [integers(p, 2) for p in layer["points"]]
            if len(points) < 2 or any(not (0 <= a < size[0] and 0 <= b < size[1]) for a,b in points):
                raise ValueError("Line outside target or missing points")
            draw.line([tuple(p) for p in points], fill=ImageColor.getcolor(layer["color"], "RGBA"), width=1)
        elif op == "pixel":
            a,b = integers(layer["at"], 2)
            if not (0 <= a < size[0] and 0 <= b < size[1]):
                raise ValueError("Pixel outside target")
            tile.putpixel((a,b), ImageColor.getcolor(layer["color"], "RGBA"))
        elif op == "material":
            tile = material(size, layer)
        elif op == "asset":
            source = assets.image(layer["asset"])
            if "crop" in layer:
                source = source.crop(rect(layer["crop"], source.size))
            if layer.get("flipX"):
                source = source.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if layer.get("flipY"):
                source = source.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            rotation = layer.get("rotate", 0)
            if rotation not in (0, 90, 180, 270):
                raise ValueError("Rotation must be 0, 90, 180 or 270 degrees")
            if rotation:
                source = source.rotate(rotation, expand=True)
            a,b = integers(layer.get("at", [0,0]), 2)
            rect([a,b,*source.size], size)
            tile.alpha_composite(source, (a,b))
        else:
            raise ValueError(f"Unknown operation: {op}")
        if face is not None:
            tile = orient(tile, face, inverse=True)
        image.paste(tile, (x,y))
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client", type=Path, help="Official Minecraft 1.20.1 client JAR")
    parser.add_argument("--extra", type=Path, action="append", default=[],
                        help="Additional client JAR/ZIP or directory containing assets/; repeatable")
    parser.add_argument("--mod", type=Path, help="The8Dungeon checkout")
    parser.add_argument("--pack", type=Path, action="append", default=[],
                        help="Resource pack ZIP or directory; repeatable, highest priority")
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list")
    listing.add_argument("--filter", default="")
    inspect = commands.add_parser("inspect")
    inspect.add_argument("asset")
    inspect.add_argument("--preview", type=Path)
    uv = commands.add_parser("uv")
    uv.add_argument("model", type=Path)
    output = commands.add_parser("render")
    output.add_argument("--model", type=Path)
    output.add_argument("--allow-overlap", action="store_true")
    output.add_argument("recipe", type=Path)
    output.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "uv":
        print(json.dumps(read_model(args.model), indent=2))
        return
    paths = []
    if args.client:
        with args.client.open("rb") as stream:
            if hashlib.file_digest(stream, "sha1").hexdigest() != CLIENT_SHA1:
                parser.error("Expected official Minecraft 1.20.1 client JAR")
        paths.append(args.client)
    paths.extend(args.extra)
    if args.mod:
        paths.extend(p for p in (
            args.mod / "src/main/resources", args.mod / "src/generated/resources"
        ) if (p / "assets").is_dir())
    paths.extend(args.pack)
    with ExitStack() as stack:
        assets = Assets(paths, stack)
        if args.command == "list":
            print(json.dumps({k:v for k,v in sorted(assets.list().items())
                              if args.filter in k}, indent=2))
        elif args.command == "inspect":
            image = assets.image(args.asset)
            colors = Counter(image.getdata())
            print(json.dumps({"size": image.size, "mode": image.mode,
                              "palette": colors.most_common(32), "sources": assets.used}, indent=2))
            if args.preview:
                image.resize((image.width*4,image.height*4), Image.Resampling.NEAREST).save(args.preview)
        else:
            raw = args.recipe.read_bytes()
            spec = json.loads(raw)
            uv = read_model(args.model) if args.model else None
            if uv:
                if uv["overlaps"] and not args.allow_overlap:
                    raise ValueError("Overlapping UVs; inspect and explicitly allow if intentional")
                if spec.get("size", uv["size"]) != uv["size"] or "regions" in spec:
                    raise ValueError("Recipe size must match model and regions must come from model")
                spec["size"], spec["regions"] = uv["size"], uv["regions"]
            image = render(spec, assets, uv["faces"] if uv else None)
            if uv:
                uncovered = [name for name,(x,y,w,h) in uv["regions"].items()
                             if image.crop((x,y,x+w,y+h)).getchannel("A").getextrema()[0] == 0]
                if uncovered:
                    raise ValueError(f"Transparent pixels in UV regions: {uncovered}")
            args.output.mkdir(parents=True, exist_ok=True)
            image.save(args.output / "texture.png")
            scale = max(1, min(8, 1024 // max(image.size)))
            image.resize((image.width*scale,image.height*scale), Image.Resampling.NEAREST).save(
                args.output / "preview.png")
            report = {"size": image.size, "mode": image.mode,
                      "recipe_sha256": digest(raw), "pixel_sha256": digest(image.tobytes()),
                      "asset_sources": assets.used, "preview_scale": scale,
                      "model_sha256": digest(args.model.read_bytes()) if args.model else None,
                      "uv": uv}
            (args.output / "manifest.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
            print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
