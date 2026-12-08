"""Synthetic asset archive regression tests; no proprietary assets required."""
import io
import json
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from zipfile import ZipFile

from PIL import Image
from model import read_model, material
from render import Assets, render


class TextureTests(unittest.TestCase):
    def test_archive_and_override(self):
        with tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
            root = Path(temp)
            paths = []
            for i, color in enumerate(("red","blue")):
                path = root / f"client-extra-{i}.jar"
                stream = io.BytesIO()
                Image.new("RGBA",(2,2),color).save(stream,format="PNG")
                with ZipFile(path,"w") as archive:
                    archive.writestr("assets/minecraft/textures/block/test.png",stream.getvalue())
                paths.append(path)
            assets = Assets(paths,stack)
            self.assertIn("minecraft:block/test.png",assets.list())
            image = render({"version":1,"size":[2,2],"layers":[
                {"op":"asset","asset":"minecraft:block/test.png"}]},assets)
            self.assertEqual(image.getpixel((0,0)),(0,0,255,255))
            self.assertEqual(len(assets.used),1)

    def test_uv_and_material(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"test.bbmodel"
            path.write_text(json.dumps({"resolution":{"width":8,"height":8},
                "elements":[{"name":"body","faces":{"north":{"texture":0,"uv":[4,0,0,4]}}}]}))
            uv = read_model(path)
            self.assertEqual(uv["regions"]["body.north"],[0,0,4,4])
            self.assertTrue(uv["faces"]["body.north"]["flipX"])
            spec = {"version":1,"size":uv["size"],"regions":uv["regions"],
                    "layers":[{"op":"material","material":"wood","target":"body.north","seed":42}]}
            a,b = render(spec,None),render(spec,None)
            self.assertEqual(a.tobytes(),b.tobytes())
            self.assertEqual(a.getpixel((7,7)),(0,0,0,0))
            self.assertEqual(a.getpixel((0,0))[3],255)

    def test_box_uv(self):
        cube = {"name":"body","from":[0,0,0],"to":[6,4,3],"uv_offset":[2,1]}
        model = {"resolution":{"width":32,"height":16},"meta":{"box_uv":True},"elements":[cube]}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"box.bbmodel"
            path.write_text(json.dumps(model))
            uv = read_model(path)
            self.assertEqual(uv["regions"], {
                "body.west":[2,4,3,4], "body.north":[5,4,6,4],
                "body.east":[11,4,3,4], "body.south":[14,4,6,4],
                "body.up":[5,1,6,3], "body.down":[11,1,6,3]})
            self.assertFalse(uv["overlaps"])
            self.assertTrue(uv["faces"]["body.down"]["flipY"])
            cube["mirror_uv"] = True
            path.write_text(json.dumps(model))
            mirrored = read_model(path)
            self.assertEqual(mirrored["regions"]["body.east"],uv["regions"]["body.west"])
            self.assertTrue(mirrored["faces"]["body.north"]["flipX"])
            cube["to"][0] = 6.5
            path.write_text(json.dumps(model))
            with self.assertRaises(ValueError):
                read_model(path)

    def test_three_way_overlap(self):
        model = {"resolution":{"width":8,"height":8},"elements":[
            {"name":name,"faces":{"north":{"texture":0,"uv":[0,0,2,2]}}}
            for name in ("a","b","c")]}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"overlap.bbmodel"
            path.write_text(json.dumps(model))
            self.assertEqual(read_model(path)["overlaps"],[
                ["a.north","b.north"],["a.north","c.north"],["b.north","c.north"]])

    def test_bounds(self):
        with self.assertRaises(ValueError):
            render({"version":1,"size":[2,2],"layers":[{"op":"pixel","at":[2,0],"color":"red"}]},None)


if __name__ == "__main__":
    unittest.main()
