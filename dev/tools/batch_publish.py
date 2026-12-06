"""Build a preview package only from reviewed candidates and successful live browser checks."""
import argparse
import json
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
            with Image.open(info.value.path()) as im: assert im.size==SIZE and im.mode=="RGBA"
            page.locator("#exportClose").click()
            page.locator("#parts button").nth(page.evaluate("k=>Object.keys(groups).indexOf(k)",k)).click()
            page.locator("#designs button").last.click()
            assert page.evaluate("k=>!state[k].visible",k)
            if k=="dress": assert page.evaluate("state.top.visible&&state.bottom.visible")
        accepted={item["id"] for item in registered}
        if {"T03","B03"}.issubset(accepted):
            page.locator("#coordinateSets").get_by_role("button",name="リボン＆レースコーデ",exact=True).click()
            assert page.evaluate("""() => ['top','bottom'].map(k=>clothingCatalog.categories[k][state[k].design].id).join(',')==='T03,B03' && state.top.visible && state.bottom.visible""")
        if "D02" in accepted:
            page.locator("#coordinateSets").get_by_role("button",name="クラシカルプリンセスワンピースコーデ",exact=True).click()
            assert page.evaluate("""() => clothingCatalog.categories.dress[state.dress.design].id==='D02' && state.dress.visible && !state.top.visible && !state.bottom.visible""")
        if errors: raise ValueError(str(errors))
        print("All registered candidate browser checks passed.")

def build(dev,manifest,review,output):
    output=output.resolve()
    if output.exists() or output.is_relative_to(dev.resolve().parent): raise ValueError("new external output required")
    with tempfile.TemporaryDirectory() as tmp:
        stage=Path(tmp)/"reviewed"
        registered=prepare(dev,manifest,stage,review)
        verify(stage,registered)
        compare_existing(dev,stage)
        script=(stage/"js/game.js").read_text(encoding="utf-8")
        if script.count("const key='mira-batch-local';")!=1: raise ValueError("unexpected key")
        script=script.replace("const key='mira-batch-local';","const key='mira-dev-v120';")
        (stage/"js/game.js").write_text(script,encoding="utf-8")
        html=(stage/"index.html").read_text(encoding="utf-8")
        html=html.replace("<header>✦ ゆめいろデザイナー ✦</header>","<header>✦ ゆめいろデザイナー 開発検証版 ✦</header>")
        (stage/"index.html").write_text(html,encoding="utf-8")
        (stage/"batch-registration.json").unlink()
        (stage/".nojekyll").touch()
        shutil.copytree(stage,output)
    return registered

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path);p.add_argument("review",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--dev",type=Path,default=Path(__file__).resolve().parents[1])
    a=p.parse_args();print(json.dumps(build(a.dev,a.manifest,a.review,a.output),ensure_ascii=False))
