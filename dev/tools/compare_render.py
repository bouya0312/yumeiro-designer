"""Compare decoded RGBA output against the approved renderer."""
import argparse
import os
from pathlib import Path
from itertools import product
from playwright.sync_api import sync_playwright
from review import serve, SIZE

def cases(counts):
    tops, bottoms, dresses, footwear = (range(counts[k]) for k in ("top", "bottom", "dress", "shoes"))
    for top,bottom,shoes in product(tops,bottoms,footwear):
        yield {"top":{"design":top},"bottom":{"design":bottom},"shoes":{"design":shoes}}
    for dress,shoes,color,pattern in product(dresses,footwear,(None,"#f7f7f7","#7184dd"),range(6)):
        yield {"dress":{"visible":True,"design":dress,"color":color,"pattern":pattern},"shoes":{"design":shoes}}
    for top,bottom,color,pattern in product(tops,bottoms,(None,"#f7f7f7","#7184dd"),range(6)):
        yield {k:{"design":v,"color":color,"pattern":pattern} for k,v in (("top",top),("bottom",bottom))}
    for key in ("top","bottom","shoes","hair","wrist"):
        yield {key:{"visible":False}}
    yield {"shoes":{"design":1,"color":"#dc526a","pattern":5},"wrist":{"color":"#7184dd","pattern":4}}

def run(old,new):
    with serve(old) as old_url,serve(new) as new_url,sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        pages=[browser.new_page(),browser.new_page()]
        for page,url in zip(pages,(old_url,new_url)):
            page.goto(url);page.wait_for_function("!document.querySelector('#gate').disabled",timeout=30000)
        snapshot = """()=>({catalog:clothingCatalog.categories, layers:allLayers,
                            presets:coordinateSets, tint:[...tintLayers], order, saveKey:key})"""
        baseline, candidate = [page.evaluate(snapshot) for page in pages]
        counts = {category: len(items) for category, items in baseline["catalog"].items()}
        for category, items in baseline["catalog"].items():
            assert candidate["catalog"][category][:len(items)] == items, category
        if baseline["saveKey"] == "mira-v120":
            assert candidate["saveKey"] in {"mira-v120","mira-dev-v120"}
        assert candidate["order"] == baseline["order"]
        retained = set(baseline["layers"])
        assert [layer for layer in candidate["layers"] if layer in retained] == baseline["layers"]
        for layer in retained:
            assert (old/"assets/layers"/layer).read_bytes() == (new/"assets/layers"/layer).read_bytes(), layer
        for layer in baseline["tint"]:
            mask = layer.removesuffix(".png")+"_tintmask.png"
            assert (old/"assets/layers"/mask).read_bytes() == (new/"assets/layers"/mask).read_bytes(), mask
        for category,count in counts.items():
            for index in range(count):
                thumb = f"{category}{index}.png"
                assert (old/"assets/thumbnails"/thumb).read_bytes() == (new/"assets/thumbnails"/thumb).read_bytes(), thumb
        assert candidate["presets"][:len(baseline["presets"])] == baseline["presets"]
        previous = pages[0].evaluate("""()=>{applyCoordinate(state,coordinateSets.at(-1));
            document.querySelector('#save').click();return {raw:localStorage.getItem(key),state};}""")
        pages[1].evaluate("raw=>localStorage.setItem(key,raw)",previous["raw"])
        pages[1].reload()
        pages[1].wait_for_function("!document.querySelector('#gate').disabled",timeout=30000)
        assert pages[1].evaluate("state") == previous["state"]
        for index,patches in enumerate(cases(counts),1):
            fingerprints=[]
            for page in pages:
                size, digest=page.evaluate("""async patches=>{
                    state=fresh();
                    for(const [key,patch] of Object.entries(patches))applyWear(state,key,patch);
                    draw();
                    const {width,height}=canvas;
                    const rgba=ctx.getImageData(0,0,width,height).data;
                    const hash=await crypto.subtle.digest('SHA-256',rgba);
                    return [[width,height],Array.from(new Uint8Array(hash))];
                }""",patches)
                assert tuple(size)==SIZE
                fingerprints.append(digest)
            if fingerprints[0]!=fingerprints[1]:
                raise AssertionError(f"RGBA difference case {index}: {patches}")
        print(f"{index} existing outfit render cases are pixel-identical.")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("old",type=Path);p.add_argument("new",type=Path)
    a=p.parse_args();run(a.old,a.new)
