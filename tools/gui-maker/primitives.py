"""Offline drawing primitives. Unsupported operations fail rather than fabricate assets."""
import hashlib
import io
import json
import re

from PIL import Image, ImageChops

class Primitives:
    def __init__(self, vanilla, mod_assets):
        self.vanilla = vanilla
        self.mod_assets = mod_assets.resolve()
        self.sources = {}
        self.clips = []
        self.textures = {}

    def texture(self, identifier):
        if identifier in self.textures:
            return self.textures[identifier]
        ns, sep, path = identifier.partition(":")
        if not sep or not re.fullmatch(r"[a-z0-9_.-]+", ns) or not re.fullmatch(r"[a-z0-9_./-]+", path):
            raise ValueError(f"Invalid resource location: {identifier}")
        if ns in {".", ".."} or any(part in {"", ".", ".."} for part in path.split("/")) or not path.startswith("textures/"):
            raise ValueError(f"Invalid texture path: {identifier}")
        if ns == "minecraft":
            raw = self.vanilla.read(path)
        else:
            source = (self.mod_assets / ns / path).resolve()
            if not source.is_relative_to(self.mod_assets):
                raise ValueError(f"Texture outside assets: {identifier}")
            raw = source.read_bytes()
            self.sources["assets/" + ns + "/" + path] = hashlib.sha256(raw).hexdigest()
        image = Image.open(io.BytesIO(raw)).convert("RGBA")
        self.textures[identifier] = image
        return image

    def clip_command(self, kind, values):
        if kind == "scissor":
            x1, y1, x2, y2 = map(int, values)
            if self.clips:
                a, b, c, d = self.clips[-1]
                x1, y1, x2, y2 = max(a, x1), max(b, y1), min(c, x2), min(d, y2)
            self.clips.append((x1, y1, x2, y2))
        elif not self.clips:
            raise ValueError("Scissor stack underflow")
        else:
            self.clips.pop()

    def composite(self, canvas, layer):
        if canvas is layer:
            return
        x1, y1, x2, y2 = self.clips[-1]
        x1, y1, x2, y2 = max(0, x1), max(0, y1), min(canvas.width, x2), min(canvas.height, y2)
        if x2 > x1 and y2 > y1:
            canvas.alpha_composite(layer.crop((x1, y1, x2, y2)), (x1, y1))

    def item(self, identifier):
        # This is intentionally limited to generated/handheld vanilla sprites.
        ns, _, name = identifier.partition(":")
        if ns != "minecraft" or not re.fullmatch(r"[a-z0-9_]+", name):
            raise ValueError(f"Unsupported item: {identifier}")
        model = json.loads(self.vanilla.read("models/item/" + name + ".json"))
        parent = model.get("parent", "").removeprefix("minecraft:")
        if parent not in {"item/generated", "item/handheld"} or model.get("overrides") or model.get("elements"):
            raise ValueError(f"Unsupported baked model: {identifier}")
        result = Image.new("RGBA", (16,16))
        textures = model.get("textures", {})
        if "layer0" not in textures:
            raise ValueError(f"Missing flat item layer: {identifier}")
        for i in range(5):
            key = f"layer{i}"
            if key not in textures:
                break
            tex = textures[key]
            if tex.startswith("#"):
                raise ValueError(f"Unsupported texture reference: {tex}")
            tns, sep, path = tex.partition(":")
            if not sep:
                tns, path = "minecraft", tns
            image = self.texture(tns + ":textures/" + path + ".png").resize((16,16), Image.Resampling.NEAREST)
            if name == "leather_chestplate" and i == 0:
                image = ImageChops.multiply(image, Image.new("RGBA", image.size, (160,101,64,255)))
            result.alpha_composite(image)
        return result

    def draw(self, layer, kind, values):
        if kind == "item":
            identifier, x, y = values
            layer.alpha_composite(self.item(identifier), (int(x), int(y)))
            return True
        if kind == "fill":
            x1, y1, x2, y2, color = map(int, values)
            x1, x2 = sorted((x1, x2))
            y1, y2 = sorted((y1, y2))
            if x2 > x1 and y2 > y1:
                rgba = tuple((color >> shift) & 255 for shift in (16, 8, 0, 24))
                layer.alpha_composite(Image.new("RGBA", (x2-x1, y2-y1), rgba), (x1, y1))
            return True
        if kind == "blit":
            identifier, *coords = values
            x, y, w, h = map(int, coords[:4])
            u, v = map(float, coords[4:6])
            uw, vh, tw, th = map(int, coords[6:])
            if min(w, h, uw, vh, tw, th) <= 0:
                raise ValueError("Invalid blit dimensions")
            image = self.texture(identifier)
            if u < 0 or v < 0 or u+uw > tw or v+vh > th:
                raise ValueError(f"Blit UV outside texture: {identifier}")
            sx, sy = image.width / tw, image.height / th
            box = (u*sx, v*sy, (u+uw)*sx, (v+vh)*sy)
            piece = image.transform((w, h), Image.Transform.EXTENT, box, Image.Resampling.NEAREST)
            layer.alpha_composite(piece, (x, y))
            return True
        return False
