import sys
import tempfile
import unittest
from pathlib import Path
from copy import deepcopy
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from batch_gate import inspect_batch

class BatchGateTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        art=Image.new("RGBA",(4,4),(0,0,0,0))
        art.putpixel((1,1),(50,70,100,255))
        art.putpixel((2,2),(100,70,50,255))
        art.save(self.root/"art.png")
        mask=Image.new("L",(4,4),0)
        mask.putpixel((1,1),255)
        mask.save(self.root/"mask.png")
        self.manifest={"items":[{"id":f"T{i:02}","category":"top","label":str(i),"sources":["art.png"],"thumbnail":"art.png","layers":[{"role":"front","art":"art.png","mask":"mask.png","origin":[0,0]}]} for i in (3,4,5)]}
    def test_pass_is_not_visual_approval(self):
        r=inspect_batch(self.root,self.manifest)
        self.assertTrue(r["all_preflight_pass"])
        self.assertTrue(all(not i["registration_allowed"] for i in r["items"]))
    def test_batch_size_and_duplicate(self):
        for items in (self.manifest["items"][:2],[self.manifest["items"][0]]*3):
            with self.assertRaises(ValueError): inspect_batch(self.root,{"items":items})
    def test_bad_origin_isolated(self):
        self.manifest["items"][0]["layers"][0]["origin"]=[1199,0]
        r=inspect_batch(self.root,self.manifest)
        self.assertEqual([i["status"] for i in r["items"]],["quarantine","preflight_pass","preflight_pass"])
    def test_mask_outside_alpha(self):
        im=Image.open(self.root/"mask.png")
        im.putpixel((0,0),255)
        im.save(self.root/"mask.png")
        self.assertFalse(inspect_batch(self.root,self.manifest)["all_preflight_pass"])
    def test_missing_original(self):
        self.manifest["items"][0]["sources"]=["missing.png"]
        self.assertFalse(inspect_batch(self.root,self.manifest)["all_preflight_pass"])
    def test_wrong_size(self):
        Image.new("L",(3,4),255).save(self.root/"mask.png")
        self.assertFalse(inspect_batch(self.root,self.manifest)["all_preflight_pass"])
    def test_path_escape(self):
        self.manifest["items"][0]["layers"][0]["art"]="../art.png"
        self.assertFalse(inspect_batch(self.root,self.manifest)["all_preflight_pass"])

if __name__=="__main__":
    unittest.main()
