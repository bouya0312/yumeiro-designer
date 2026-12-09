import json
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from batch_register import prepare,read_catalog,fingerprint,metadata_hash,digest,CHECKS

class RegisterTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.dev=self.root/"checkout"/"dev"
        for d in ("assets/layers","assets/thumbnails","js","css"): (self.dev/d).mkdir(parents=True)
        source=Path(__file__).resolve().parents[1]/"js/game.js"
        (self.dev/"js/game.js").write_bytes(source.read_bytes())
        (self.dev/"index.html").write_text("fixture")
        self.candidate=self.root/"candidate";self.candidate.mkdir()
        art=Image.new("RGBA",(4,4));art.putpixel((1,1),(70,80,90,255));art.save(self.candidate/"art.png")
        mask=Image.new("L",(4,4));mask.putpixel((1,1),255);mask.save(self.candidate/"mask.png")
        self.items=[{"id":f"T{i:02}","category":"top","label":str(i),"sources":["art.png"],"thumbnail":"art.png","layers":[{"role":"front","art":"art.png","mask":"mask.png","origin":[0,0]}]} for i in (4,5,6)]
        self.manifest=self.candidate/"batch.json"
    def write(self): self.manifest.write_text(json.dumps({"items":self.items}))
    def test_append_only_and_quarantine(self):
        self.items[1]["layers"][0]["origin"]=[1200,0];self.write()
        old=(self.dev/"js/game.js").read_bytes()
        out=self.root/"stage"
        r=prepare(self.dev,self.manifest,out)
        self.assertEqual([i["index"] for i in r],[3,4])
        self.assertEqual((self.dev/"js/game.js").read_bytes(),old)
        c=read_catalog((out/"js/game.js").read_text())[1]
        self.assertEqual([i["id"] for i in c["categories"]["top"]],["T01","T02","T03","T04","T06"])
        self.assertFalse((out/"assets/layers/t05_front.png").exists())
    def test_duplicate_existing(self):
        self.items[0]["id"]="T01";self.write()
        with self.assertRaises(ValueError): prepare(self.dev,self.manifest,self.root/"stage")
    def test_review_bound_to_bytes(self):
        self.write();reviews=self.candidate/"review.json"
        directory=self.candidate/"review"/"T04";directory.mkdir(parents=True)
        names=["original.png","light.png","dark.png",*[f"pattern-{i}.png" for i in range(1,6)],*["sheet-"+bg+".png" for bg in ("ffffff","382c45","c9e9f4")],*["detail-"+r+".png" for r in ("neck-shoulders","sleeves","waist","hem","feet","hair")]]
        evidence={}
        for name in names:
            p=directory/name;p.write_bytes((self.candidate/"art.png").read_bytes());evidence[str(p.relative_to(self.candidate))]=digest(p)
        verdict={"verdict":"pass","files":fingerprint(self.candidate,self.items[0]),"metadata":metadata_hash(self.items[0]),"engine":digest(self.dev/"js/game.js"),"checks":dict.fromkeys(CHECKS,"pass"),"reviewer":"test fixture only","notes":"synthetic test","attempt":1,"evidence":evidence}
        reviews.write_text(json.dumps({"T04":verdict}))
        self.assertEqual(len(prepare(self.dev,self.manifest,self.root/"stage",reviews)),1)
        verdict["attempt"]=4
        reviews.write_text(json.dumps({"T04":verdict}))
        with self.assertRaises(ValueError):
            prepare(self.dev,self.manifest,self.root/"extra-unrecorded",reviews)
        history=[{"revision":i,"verdict":"fail"} for i in range(3)]
        history.append({"revision":3,"verdict":"pass","extra_revision_reason":"fixture"})
        (self.candidate/"history.json").write_text(json.dumps({"T04":history}))
        self.assertEqual(len(prepare(self.dev,self.manifest,self.root/"extra-recorded",reviews)),1)
        verdict["attempt"]=1
        reviews.write_text(json.dumps({"T04":verdict}))
        self.items[0]["layers"][0]["origin"]=[1,0];self.write()
        with self.assertRaises(ValueError):prepare(self.dev,self.manifest,self.root/"changed",reviews)
        self.items[0]["layers"][0]["origin"]=[0,0];self.write()
        verdict["checks"]["fit"]="pending";reviews.write_text(json.dumps({"T04":verdict}))
        with self.assertRaises(ValueError):prepare(self.dev,self.manifest,self.root/"pending",reviews)
        reviews.write_text(json.dumps({"T04":{"verdict":"pass","files":{},"evidence":{}}}))
        with self.assertRaises(ValueError):prepare(self.dev,self.manifest,self.root/"stage2",reviews)

if __name__=="__main__": unittest.main()
