#!/usr/bin/env python3
"""Convert original artwork to a compact, deterministic RGBA pixel texture."""
import argparse
import json
import math
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps


def nearest(color, palette):
    return min(range(len(palette)), key=lambda i: sum(
        (a - b) ** 2 for a, b in zip(color, palette[i])
    ))


def representative(box):
    total = sum(count for _, count in box)
    return tuple(
        math.floor(sum(c[i] * count for c, count in box) / total + 0.5)
        for i in range(3)
    )


def make_palette(histogram, limit):
    points = sorted(histogram.items())
    if len(points) <= limit:
        return [color for color, _ in points]
    boxes = [points]
    while len(boxes) < limit:
        candidate = None
        best = -1
        for index, box in enumerate(boxes):
            if len(box) < 2:
                continue
            spread = [max(c[i] for c, _ in box) - min(c[i] for c, _ in box)
                      for i in range(3)]
            axis = spread.index(max(spread))
            score = spread[axis] * math.sqrt(sum(n for _, n in box))
            if score > best:
                candidate = index, axis
                best = score
        if candidate is None:
            break
        index, axis = candidate
        box = sorted(boxes[index], key=lambda p: (p[0][axis], p[0]))
        total = sum(count for _, count in box)
        running = 0
        cut = 1
        for i, (_, count) in enumerate(box[:-1], 1):
            running += count
            cut = i
            if running >= total / 2:
                break
        boxes[index:index + 1] = [box[:cut], box[cut:]]
    palette = [representative(box) for box in boxes]
    for _ in range(5):
        groups = [[] for _ in palette]
        for color, count in points:
            groups[nearest(color, palette)].append((color, count))
        palette = [
            representative(group) if group else palette[i]
            for i, group in enumerate(groups)
        ]
    return list(dict.fromkeys(palette))


def convert(source, size, colors):
    source = ImageOps.exif_transpose(source).convert("RGBA")
    ratio = min(size / source.width, size / source.height)
    width = max(1, math.floor(source.width * ratio + 0.5))
    height = max(1, math.floor(source.height * ratio + 0.5))
    scaled = source.resize((width, height), Image.Resampling.NEAREST)
    canvas = Image.new("RGBA", (size, size))
    canvas.paste(scaled, ((size - width) // 2, (size - height) // 2))
    pixels = list(canvas.getdata())
    histogram = Counter((r, g, b) for r, g, b, a in pixels if a >= 128)
    palette = make_palette(histogram, colors) if histogram else []
    mapping = {c: palette[nearest(c, palette)] for c in histogram}
    canvas.putdata([
        (*mapping[(r, g, b)], 255) if a >= 128 else (0, 0, 0, 0)
        for r, g, b, a in pixels
    ])
    return canvas


def preview(texture, path):
    zoom = max(1, 384 // texture.width)
    size = texture.width * zoom
    background = Image.new("RGBA", (size, size))
    draw = ImageDraw.Draw(background)
    for y in range(texture.height):
        for x in range(texture.width):
            fill = "#C7C7C7" if (x + y) % 2 == 0 else "#AAAAAA"
            draw.rectangle((x * zoom, y * zoom, (x + 1) * zoom - 1,
                            (y + 1) * zoom - 1), fill=fill)
    background.alpha_composite(texture.resize((size, size), Image.Resampling.NEAREST))
    background.convert("RGB").save(path, "PNG")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--size", type=int, choices=[8, 16, 24, 32, 48, 64], default=16)
    parser.add_argument("--colors", type=int, choices=range(2, 17), default=16)
    parser.add_argument("--preview", type=Path)
    args = parser.parse_args()
    paths = [p.resolve() for p in (args.input, args.output, args.preview) if p is not None]
    if len(paths) != len(set(paths)):
        parser.error("Input, output, and preview must be different paths.")
    if args.output.suffix.lower() != ".png" or (args.preview and args.preview.suffix.lower() != ".png"):
        parser.error("Output and preview must use the .png extension.")
    with Image.open(args.input) as source:
        texture = convert(source, args.size, args.colors)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    texture.save(args.output, "PNG")
    with Image.open(args.output) as checked:
        if checked.mode != "RGBA" or checked.size != (args.size, args.size):
            raise RuntimeError("Invalid output dimensions or mode.")
        pixels = list(checked.getdata())
        alpha = sorted({p[3] for p in pixels})
        visible = len({p[:3] for p in pixels if p[3]})
        if not set(alpha) <= {0, 255} or visible > args.colors:
            raise RuntimeError("Output alpha or color limit failed.")
        print(json.dumps({"output": str(args.output), "size": checked.size,
                          "mode": checked.mode, "visible_rgb_colors": visible,
                          "alpha": alpha, "bbox": checked.getbbox()}))
    if args.preview:
        args.preview.parent.mkdir(parents=True, exist_ok=True)
        preview(texture, args.preview)
    if not visible:
        print("Warning: no visible pixels remain after alpha thresholding.")


if __name__ == "__main__":
    main()
