"""Render candidate-specific evidence using the actual game renderer, locally only."""
import argparse
import base64
import json
import os
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
from review import serve, contact_sheet, SIZE
from batch_register import digest

# Fixed canvas crop regions cover garment junctions; full-size originals are retained.
REGIONS={"neck-shoulders":(260,400,940,740),"sleeves":(100,440,1100,1100),
         "waist":(260,740,940,1100),"hem":(100,1050,1100,2100),
         "feet":(350,1750,850,2400),"hair":(150,0,1050,650)}
STYLES=[("original",None,0),("light","#f7f7f7",0),("dark","#7184dd",0),
        *[(f"pattern-{p}", "#b198f2",p) for p in range(1,6)]]
BACKGROUNDS=("#ffffff","#382c45","#c9e9f4")

def candidate_cases(category,index,counts):
    for label,color,pattern in STYLES:
        yield label,{category:{"visible":True,"design":index,"color":color,"pattern":pattern}}
    # Each existing complementary design, rather than the Cartesian product.
    complements={"top":["bottom","shoes"],"bottom":["top","shoes"],
                 "dress":["shoes","hair","wrist"],"shoes":["top","bottom","dress"],
                 "hair":["top","dress"],"wrist":["top","dress"]}[category]
    for other in complements:
        for i in range(counts[other]):
            yield f"with-{other}-{i}",{category:{"visible":True,"design":index},other:{"visible":True,"design":i}}

def render(stage,output,root,compact=False):
    root=root.resolve();output=output.resolve()
    if not output.is_relative_to(root) or output==root: raise ValueError("evidence must be inside candidate root")
    manifest=json.loads((stage/"batch-registration.json").read_text(encoding="utf-8"))
    output.mkdir(parents=True,exist_ok=False)
    records={}
    with serve(stage) as url,sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        page=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
        page.goto(url)
        page.wait_for_function("!document.querySelector('#gate').disabled",timeout=30000)
        counts=page.evaluate("Object.fromEntries(Object.entries(clothingCatalog.categories).map(([k,v])=>[k,v.length]))")
        for entry in manifest["registered"]:
            ident,category,index=(entry[k] for k in ("id","category","index"))
            directory=output/ident
            directory.mkdir()
            frames=[]
            for label,patches in candidate_cases(category,index,counts):
                data=page.evaluate("""({patches,category,index})=>{
                    state=fresh();
                    for(const [k,p] of Object.entries(patches))applyWear(state,k,p);
                    if(!state[category].visible||state[category].design!==index)throw Error('candidate not visible');
                    draw();return canvas.toDataURL('image/png').split(',')[1];
                }""",{"patches":patches,"category":category,"index":index})
                path=directory/(label+".png")
                path.write_bytes(base64.b64decode(data))
                with Image.open(path) as im:
                    if im.size!=SIZE or im.mode!="RGBA": raise ValueError("invalid render")
                    if compact:
                        im.load()
                        im.save(path, optimize=True)
                frames.append((path,label))
            for bg in BACKGROUNDS:
                contact_sheet([(p,bg,label) for p,label in frames],directory/("sheet-"+bg[1:]+".png"))
            if compact:
                # Combination renders are retained in the lossless contact sheets.
                # Their full-size SHA-256s allow rerendered files to be checked.
                combinations = {p.name:digest(p) for p,label in frames if label.startswith("with-")}
                (directory/"combination-hashes.json").write_text(json.dumps(combinations,indent=2)+"\n")
                for path,label in frames:
                    if label.startswith("with-"):
                        path.unlink()
            with Image.open(directory/"original.png") as im:
                for name,box in REGIONS.items():
                    im.crop(box).save(directory/("detail-"+name+".png"))
            records[ident]={"verdict":"pending","files":entry["files"],"metadata":entry["metadata"],"engine":entry["engine"],"attempt":1,"reviewer":"","notes":"",
                "evidence":{str(p.relative_to(root)):digest(p) for p in sorted(directory.glob("*.png"))},
                "checks":{"style":"pending","fit":"pending","layering":"pending","fixed_colors":"pending","thumbnail":"pending"}}
    (output/"review-pending.json").write_text(json.dumps(records,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Generated evidence for {len(records)} candidates. Visual review is pending.")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--compact", action="store_true")
    a=p.parse_args();render(a.stage,a.output,a.root,a.compact)
