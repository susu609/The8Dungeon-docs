import io
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from primitives import Primitives


class FakeVanilla:
    def __init__(self):
        buffer = io.BytesIO()
        texture = Image.new("RGBA", (2, 2), (255, 0, 0, 255))
        texture.putpixel((1, 0), (0, 255, 0, 255))
        texture.save(buffer, format="PNG")
        self.data = buffer.getvalue()

    def read(self, path):
        if path == "models/item/torch.json":
            return json.dumps({"parent": "item/generated", "textures": {"layer0": "block/torch"}}).encode()
        if path == "models/item/shield.json":
            return json.dumps({"parent": "builtin/entity"}).encode()
        if path in {"textures/test.png", "textures/block/torch.png"}:
            return self.data
        raise FileNotFoundError(path)


class PrimitivesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.assets = FakeVanilla()
        self.p = Primitives(self.assets, Path(self.tmp.name))

    def test_nested_clip(self):
        canvas = Image.new("RGBA", (8, 8))
        layer = Image.new("RGBA", canvas.size)
        self.p.clip_command("scissor", [1,1,7,7])
        self.p.clip_command("scissor", [3,0,8,5])
        self.p.draw(layer, "fill", [0,0,8,8,0xFFFF0000])
        self.p.composite(canvas, layer)
        self.assertEqual(canvas.getbbox(), (3,1,7,5))
        self.p.clip_command("unscissor", [])
        self.p.clip_command("unscissor", [])
        with self.assertRaises(ValueError):
            self.p.clip_command("unscissor", [])

    def test_scaled_uv(self):
        canvas = Image.new("RGBA", (8,8))
        self.p.draw(canvas, "blit", ["minecraft:textures/test.png", 2,3,4,3,1,0,1,1,2,2])
        self.assertEqual(canvas.getbbox(), (2,3,6,6))
        self.assertEqual(canvas.getpixel((5,5)), (0,255,0,255))

    def test_model_layer_and_unsupported_model(self):
        item = self.p.item("minecraft:torch")
        self.assertEqual(item.size, (16,16))
        self.assertEqual(item.getpixel((15,0)), (0,255,0,255))
        with self.assertRaises(ValueError):
            self.p.item("minecraft:shield")

    def test_mod_asset_and_traversal(self):
        path = Path(self.tmp.name) / "susu609/textures/test.png"
        path.parent.mkdir(parents=True)
        path.write_bytes(self.assets.data)
        self.p.texture("susu609:textures/test.png")
        self.assertIn("assets/susu609/textures/test.png", self.p.sources)
        with self.assertRaises(ValueError):
            self.p.texture("susu609:textures/../test.png")

    def test_alpha_fill(self):
        canvas = Image.new("RGBA", (2,2), (0,0,0,255))
        self.p.draw(canvas, "fill", [0,0,2,2,0x80FFFFFF])
        self.assertEqual(canvas.getpixel((0,0)), (128,128,128,255))


if __name__ == "__main__":
    unittest.main()
