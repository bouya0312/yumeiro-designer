"""Compare decoded RGBA output against the approved v0.15.0 renderer."""
import argparse
import os
import base64
from pathlib import Path
from io import BytesIO
from itertools import product
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright
from review import serve, SIZE

def cases():
    for top,bottom,shoes in product(range(2),repeat=3):
        yield {"top":{"design":top},"bottom":{"design":bottom},"shoes":{"design":shoes}}
    for shoes,color,pattern in product(range(2),(None,"#f7f7f7","#7184dd"),range(6)):
        yield {"dress":{"visible":True,"design":0,"color":color,"pattern":pattern},"shoes":{"design":shoes}}
    for top,bottom,color,pattern in product(range(2),range(2),(None,"#f7f7f7","#7184dd"),range(6)):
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
        for index,patches in enumerate(cases(),1):
            frames=[]
            for page in pages:
                data=page.evaluate("""patches=>{state=fresh();for(const [k,p] of Object.entries(patches))applyWear(state,k,p);draw();return canvas.toDataURL('image/png').split(',')[1]}""",patches)
                frames.append(Image.open(BytesIO(base64.b64decode(data))).convert("RGBA"))
            assert all(im.size==SIZE for im in frames)
            diff=ImageChops.difference(*frames)
            if any(channel.getbbox() for channel in diff.split()):
                raise AssertionError(f"RGBA difference case {index}: {patches}")
        print(f"{index} existing outfit render cases are pixel-identical.")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("old",type=Path);p.add_argument("new",type=Path)
    a=p.parse_args();run(a.old,a.new)
