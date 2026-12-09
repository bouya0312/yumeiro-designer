"""Build a preview package only from reviewed candidates and successful live browser checks."""
import argparse
import hashlib
import json
import re
import os
import shutil
import tempfile
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
from batch_register import prepare,digest
from review import serve,validate,SIZE
from compare_render import run as compare_existing

def verify(stage,registered):
    with serve(stage) as url,sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        page=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(url);page.wait_for_function("!document.querySelector('#gate').disabled",timeout=30000)
        config=page.evaluate("""()=>({size:[canvas.width,canvas.height],positions,allLayers,tintLayers:[...tintLayers],thumbnails:Object.entries(closetLabels).flatMap(([k,v])=>v.map((_,i)=>k+i+'.png'))})""")
        issues=validate(stage,config)
        if issues: raise ValueError(str(issues))
        stage_before = page.locator("#stage").bounding_box()
        scroll = page.locator("#controls").evaluate("""el=>{
            el.scrollTop=el.scrollHeight;return [el.scrollTop,window.scrollY];
        }""")
        assert scroll[0] > 0 and scroll[1] == 0
        assert page.locator("#stage").bounding_box() == stage_before
        page.locator("#controls").evaluate("el=>{el.scrollTop=0}")
        for item in registered:
            k,index=item["category"],item["index"]
            page.evaluate("()=>{localStorage.clear();state=fresh();draw();update()}")
            page.locator("#parts button").nth(page.evaluate("k=>Object.keys(groups).indexOf(k)",k)).click()
            page.locator("#designs button").nth(index).click()
            assert page.evaluate("({k,i})=>state[k].visible&&state[k].design===i",{"k":k,"i":index})
            if k=="dress": assert page.evaluate("!state.top.visible&&!state.bottom.visible")
            if k!="hair":
                page.locator("#colors button").nth(1).click()
                for p in range(1,6): page.locator("#patterns button").nth(p).click()
                assert page.evaluate("k=>state[k].pattern===5",k)
                assert page.evaluate("""({k,i})=>{
                    for(const layer of clothingCatalog.categories[k][i].layers){
                        const a=assets[layer.art];if(!a.mask)continue;
                        const raw=scratch(a.w,a.h);raw.drawImage(a.im,0,0);
                        const styled=scratch(a.w,a.h);styled.drawImage(renderLayer(layer.art,state[k]),0,0);
                        const p=raw.getImageData(0,0,a.w,a.h).data,q=styled.getImageData(0,0,a.w,a.h).data;
                        let changed=0;
                        for(let j=0;j<a.mask.length;j++){let n=j*4;if(p[n+3]!==q[n+3])return false;
                            if(p[n]!==q[n]||p[n+1]!==q[n+1]||p[n+2]!==q[n+2]){if(!a.mask[j])return false;changed++;}}
                        if(!changed)return false;
                    }return true;
                }""",{"k":k,"i":index})
            page.locator("#save").click();saved=page.evaluate("state")
            page.reload();page.wait_for_function("!document.querySelector('#gate').disabled",timeout=30000)
            assert page.evaluate("state")==saved
            page.locator("#export").click()
            with page.expect_download() as info:
                page.locator("#exportDownload").click()
            with Image.open(info.value.path()) as im:
                assert im.format=="PNG" and im.size==SIZE and im.mode=="RGBA"
                assert im.getchannel("A").getextrema()==(0,255)
            page.locator("#exportClose").click()
            page.locator("#parts button").nth(page.evaluate("k=>Object.keys(groups).indexOf(k)",k)).click()
            page.locator("#designs button").last.click()
            assert page.evaluate("k=>!state[k].visible",k)
            if k=="dress": assert page.evaluate("state.top.visible&&state.bottom.visible")
        for preset in page.evaluate("clothingCatalog.coordinates || []"):
            page.locator("#coordinateSets").get_by_role("button", name=preset["label"], exact=True).click()
            assert page.evaluate("""items=>Object.entries(items).every(([k,id])=>
                state[k].visible && clothingCatalog.categories[k][state[k].design].id===id)
                && (!items.dress || (!state.top.visible && !state.bottom.visible))""", preset["items"])
        if errors: raise ValueError(str(errors))
        print("All registered candidate browser checks passed.")

def cache_bust(stage, script, html):
    # Pages may serve previously cached images at the same catalog URLs.
    versions = {
        path.relative_to(stage / "assets").as_posix(): digest(path)[:12]
        for directory in ("layers", "thumbnails")
        for path in sorted((stage / "assets" / directory).glob("*.png"))
    }
    previous = r"^const batchAssetVersions=.*;\n"
    if re.search(previous, script, re.MULTILINE):
        script = re.sub(previous, 'const batchAssetVersions=' + json.dumps(versions, separators=(",", ":")) + ';\n',
                        script, count=1, flags=re.MULTILINE)
        version = hashlib.sha256(script.encode("utf-8")).hexdigest()[:12]
        return script, re.sub(r'js/game\.js\?v=[^"]+', f'js/game.js?v={version}', html)
    layer = "'assets/layers/'+n+'?v='"
    thumbnail = "'assets/thumbnails/'+k+'.png?v='"
    for prefix, lookup in (
        (layer, 'batchAssetVersions["layers/"+n]'),
        (thumbnail, 'batchAssetVersions["thumbnails/"+k+".png"]'),
    ):
        if script.count(prefix) != 1:
            raise ValueError("expected a single asset URL builder")
        script = script.replace(prefix + '+((', prefix + '+(' + lookup + ' ?? ((')
        # The fallback already has balanced parentheses; finish the coalescing expression.
        end = "'0.14.1')}" if prefix == layer else "'0.15.0')}"
        if script.count(end) != 1:
            raise ValueError("expected a single asset URL fallback")
        script = script.replace(end, end[:-1] + ')}')
    marker = "const colors="
    if script.count(marker) != 1:
        raise ValueError("expected one marker before the asset initialization")
    declaration = 'const batchAssetVersions=' + json.dumps(versions, separators=(",", ":")) + ';\n'
    script = script.replace(marker, declaration + marker, 1)
    version = hashlib.sha256(script.encode("utf-8")).hexdigest()[:12]
    html, count = re.subn(r'js/game\.js\?v=[^"]+', f'js/game.js?v={version}', html)
    if count != 1:
        raise ValueError("expected a single script URL")
    return script, html


def build(dev,manifest,review,output,compare=True):
    output=output.resolve()
    if output.exists() or output.is_relative_to(dev.resolve().parent): raise ValueError("new external output required")
    with tempfile.TemporaryDirectory() as tmp:
        stage=Path(tmp)/"reviewed"
        registered=prepare(dev,manifest,stage,review)
        verify(stage,registered)
        if compare:
            compare_existing(dev,stage)
        script=(stage/"js/game.js").read_text(encoding="utf-8")
        if script.count("const key='mira-batch-local';")!=1: raise ValueError("unexpected key")
        script=script.replace("const key='mira-batch-local';","const key='mira-dev-v120';")
        html=(stage/"index.html").read_text(encoding="utf-8")
        html=html.replace("<header>✦ ゆめいろデザイナー ✦</header>","<header>✦ ゆめいろデザイナー 開発検証版 ✦</header>")
        script, html = cache_bust(stage, script, html)
        (stage/"js/game.js").write_text(script, encoding="utf-8")
        (stage/"index.html").write_text(html,encoding="utf-8")
        (stage/"batch-registration.json").unlink()
        (stage/".nojekyll").touch()
        verify(stage,registered)
        shutil.copytree(stage,output)
    return registered

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path);p.add_argument("review",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--dev",type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument("--separate-regression", action="store_true")
    a=p.parse_args();print(json.dumps(build(a.dev,a.manifest,a.review,a.output,not a.separate_regression),ensure_ascii=False))
