"""Strict single-atlas Blockbench cube UV reader and deterministic materials."""
import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageColor

FACES = ("north", "east", "south", "west", "up", "down")


def box_faces(element):
    """Expand integer Java-style box UVs into atlas face rectangles."""
    origin, end = element["from"], element["to"]
    offset = element["uv_offset"]
    values = [*origin, *end, *offset]
    if len(origin) != 3 or len(end) != 3 or len(offset) != 2 or any(
        type(v) not in (int, float) or not math.isfinite(v) for v in values
    ):
        raise ValueError("Invalid box UV geometry")
    dimensions = [b-a for a,b in zip(origin,end)]
    if any(v <= 0 or v != int(v) for v in dimensions) or any(v != int(v) for v in offset):
        raise ValueError("Box UV requires positive integer dimensions and integer offsets")
    w,h,d = map(int,dimensions)
    u,v = map(int,offset)
    a,b,c,e,f = u,u+d,u+d+w,u+2*d+w,u+2*d+2*w
    top,mid,bottom = v,v+d,v+d+h
    uv = {
        "west":[a,mid,b,bottom], "north":[b,mid,c,bottom],
        "east":[c,mid,e,bottom], "south":[e,mid,f,bottom],
        "up":[b,top,c,mid], "down":[c,mid,c+w,top],
    }
    if element.get("mirror_uv",False):
        uv["east"],uv["west"] = uv["west"],uv["east"]
        uv = {name:[U,y,x,V] for name,(x,y,U,V) in uv.items()}
    return {name:{"uv":coords,"texture":0} for name,coords in uv.items()}


def read_model(path):
    model = json.loads(Path(path).read_text(encoding="utf-8"))
    size = [model["resolution"][k] for k in ("width", "height")]
    if any(type(v) is not int or v <= 0 for v in size):
        raise ValueError("Invalid model resolution")
    if len(model.get("textures", [])) > 1:
        raise ValueError("Multiple texture atlases are unsupported")
    regions, faces, occupied = {}, {}, {}
    overlaps = set()
    for element in model["elements"]:
        if element.get("type", "cube") != "cube":
            raise ValueError("Only cube elements are supported")
        name = element["name"]
        use_box = element.get("box_uv", model.get("meta", {}).get("box_uv", False))
        face_data = box_faces(element) if use_box else element.get("faces", {})
        for face, data in face_data.items():
            if face not in FACES or data.get("texture") is None:
                continue
            uv = data["uv"]
            if len(uv) != 4 or any(type(v) not in (int, float) or not math.isfinite(v) or v != int(v) for v in uv):
                raise ValueError(f"Non-integer UV: {name}.{face}")
            u,v,U,V = map(int, uv)
            x,y = min(u,U), min(v,V)
            w,h = abs(U-u), abs(V-v)
            if not w or not h or x < 0 or y < 0 or x+w > size[0] or y+h > size[1]:
                raise ValueError(f"Invalid UV: {name}.{face}")
            key = f"{name}.{face}"
            if key in regions:
                raise ValueError(f"Duplicate cube face name: {key}")
            regions[key] = [x,y,w,h]
            faces[key] = {"flipX": u>U, "flipY": v>V, "rotation": data.get("rotation", 0)}
            for j in range(y,y+h):
                for i in range(x,x+w):
                    previous = occupied.setdefault((i,j), [])
                    for other in previous:
                        overlaps.add(tuple(sorted((other,key))))
                    previous.append(key)
    if not regions:
        raise ValueError("No textured cube faces found")
    return {"size":size,"regions":regions,"faces":faces,"overlaps":[list(pair) for pair in sorted(overlaps)]}


def material(size, layer):
    presets = {"wood":("#907047",22), "iron":("#777b76",12), "stone":("#777570",25)}
    kind = layer["material"]
    base, variation = presets[kind]
    rgb = ImageColor.getrgb(layer.get("color",base))
    seed = int(layer.get("seed",0))
    image = Image.new("RGBA",size)
    for y in range(size[1]):
        for x in range(size[0]):
            n = hashlib.sha256(f"{seed}:{kind}:{x//(4 if kind=='wood' else 1)}:{y}".encode()).digest()[0]
            delta = (n*2-255)*variation//255
            if kind == "wood":
                delta += -25 if y%8==7 else 10 if y%8==0 else 0
            if kind == "iron":
                delta += 9 if y%6==0 else 0
            image.putpixel((x,y),tuple(max(0,min(255,c+delta)) for c in rgb[:3])+(255,))
    return image
