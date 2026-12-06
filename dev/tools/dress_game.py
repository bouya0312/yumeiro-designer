"""Exercise the D01 and S02 controls and pixel invariants in the preview."""
import argparse
import os
from pathlib import Path

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from review import SIZE, serve

KEY = 'mira-dev-v120'
DRESS = '星降るシフォンワンピース'
SHOES = 'スタークロスシューズ'


def wait_game(page):
    page.wait_for_function("!document.querySelector('#gate').disabled", timeout=25_000)


def exercise(page, url, output=None):
    page.goto(url)
    page.evaluate('''key => localStorage.setItem(key, JSON.stringify({
        top:{design:1,visible:true,color:'#7184dd',pattern:4},
        bottom:{design:1,visible:false,color:null,pattern:0},
        shoes:{design:0,visible:true,color:null,pattern:0},
        hair:{design:0,visible:false},wrist:{design:0,visible:false}
    }))''', KEY)
    page.reload()
    wait_game(page)
    before = page.evaluate('state')
    assert before['top']['design'] == 1 and before['top']['pattern'] == 4
    assert not before['dress']['visible'] and not before['bottom']['visible']
    assert before['shoes']['design'] == 0

    def choose_part(name):
        page.locator('#parts').get_by_role('button',name=name,exact=True).click()

    def choose_design(name):
        page.locator('#designs').get_by_role('button',name=name).click()

    choose_part('ワンピース')
    choose_design(DRESS)
    assert page.evaluate('state.shoes.design') == 0
    assert page.evaluate('state.dress.visible && !state.top.visible && !state.bottom.visible')
    choose_design('はずす')
    restored = page.evaluate('state')
    assert restored['top'] == before['top'] and restored['bottom'] == before['bottom']
    choose_design(DRESS)
    choose_part('スカート')
    choose_design('プリーツ')
    assert page.evaluate('!state.dress.visible && state.top.visible && state.bottom.visible')

    page.locator('#coordinateSets').get_by_role('button',name=DRESS+'コーデ',exact=True).click()
    assert page.evaluate('state.dress.visible && state.shoes.design===1 && state.shoes.visible')
    assert page.evaluate('!state.hair.visible && !state.wrist.visible')
    choose_part('くつ')
    choose_design('スターブーツ')
    assert page.evaluate('state.dress.visible && state.shoes.design===0')
    choose_design(SHOES)
    choose_part('ワンピース')
    page.locator('#colors button[aria-label="色 #b198f2"]').click()
    page.get_by_role('button',name='チェック',exact=True).click()
    page.locator('#save').click()
    saved = page.evaluate('state')
    page.locator('#reset').click()
    page.locator('#restore').click()
    assert page.evaluate('state') == saved
    page.reload()
    wait_game(page)
    assert page.evaluate('state') == saved
    page.locator('#export').click()
    expect(page.locator('#exportImage')).to_be_visible(timeout=25_000)
    with page.expect_download() as info:
        page.locator('#exportDownload').click()
    with Image.open(info.value.path()) as image:
        assert image.size == SIZE and image.mode == 'RGBA'
        assert image.getchannel('A').getextrema() == (0,255)
    if output:
        info.value.save_as(output / 'style-export.png')
    page.locator('#exportClose').click()

    changed = page.evaluate('''() => {
        const names=['dress_01_art.png','shoes_02_left.png','shoes_02_right.png'];
        function pixels(asset,rendered){
            const ctx=scratch(asset.w,asset.h);
            ctx.drawImage(rendered,0,0);
            return ctx.getImageData(0,0,asset.w,asset.h).data;
        }
        return Object.fromEntries(names.map(name=>{
            const asset=assets[name];
            const raw=pixels(asset,asset.im);
            let changed=0;
            for(const style of [{color:'#b198f2',pattern:0},{color:null,pattern:4},{color:'#dc526a',pattern:5}]){
                const next=pixels(asset,renderLayer(name,style));
                for(let i=0;i<asset.mask.length;i++){
                    const k=i*4;
                    if(raw[k+3]!==next[k+3])throw Error('Alpha changed: '+name);
                    const differs=raw[k]!==next[k]||raw[k+1]!==next[k+1]||raw[k+2]!==next[k+2];
                    if(differs&&!asset.mask[i])throw Error('Protected color or decoration changed: '+name);
                    if(differs)changed++;
                }
            }
            if(!changed)throw Error('No styled pixels: '+name);
            return [name,changed];
        }));
    }''')
    print(f'Color and pattern differ only inside the three tint masks: {changed}')
    fit = page.evaluate('''() => {
        const dress=assets['dress_01_art.png'];
        const weight=([x,y])=>dress.mask[y*dress.w+x];
        const navy=[[300,215],[117,720],[55,831],[135,918]];
        const fixed=[[215,831],[227,168],[398,200],[400,61],[90,560]];
        const base=assets['base.png'];
        const body=scratch(1200,2400);
        body.drawImage(base.im,base.x,base.y);
        let exposed=0, openings=0;
        for(const side of ['left','right']){
            const shoe=assets['shoes_02_'+side+'.png'];
            const stamp=scratch(shoe.w,shoe.h);
            stamp.drawImage(shoe.im,0,0);
            const b=body.getImageData(shoe.x,shoe.y,shoe.w,shoe.h).data;
            const s=stamp.getImageData(0,0,shoe.w,shoe.h).data;
            for(let y=2285-shoe.y;y<shoe.h;y++){
                for(let x=0;x<shoe.w;x++){
                    const alpha=(y*shoe.w+x)*4+3;
                    if(b[alpha]>=128&&s[alpha]<128)exposed++;
                }
            }
            const ankle=((2175-shoe.y)*shoe.w+62)*4+3;
            if(b[ankle]>=128&&s[ankle]===0)openings++;
        }
        return {navy:navy.map(weight),fixed:fixed.map(weight),exposed,openings};
    }''')
    assert min(fit['navy']) >= 240 and max(fit['fixed']) == 0, fit
    assert fit['exposed'] == 0 and fit['openings'] == 2, fit
    print(f'Navy and fixed material samples, toe coverage and ankle openings: {fit}')

    rear = page.evaluate('''() => {
        const rear=assets['dress_01_rear.png'], base=assets['base.png'];
        const support=scratch(1200,2400);
        support.drawImage(base.im,base.x,base.y);
        const body=support.getImageData(0,1480,1200,620).data;
        const before=ctx.getImageData(0,1480,1200,620).data;
        const original=rear.im;
        rear.im=scratch(1,1).canvas;
        draw();
        const after=ctx.getImageData(0,1480,1200,620).data;
        rear.im=original;
        draw();
        let visible=0, crossed=0;
        for(let i=0;i<body.length;i+=4){
            if(before[i]===after[i]&&before[i+1]===after[i+1]&&before[i+2]===after[i+2]&&before[i+3]===after[i+3])continue;
            if(body[i+3]===255)crossed++;
            else if(body[i+3]===0)visible++;
        }
        return {visible,crossed};
    }''')
    assert rear['visible'] > 10_000 and rear['crossed'] == 0,rear
    print(f'Rear hem appears beside and behind the opaque legs: {rear}')

    if output:
        import base64
        shots = {
            'dress-and-shoes': {'dress':{'design':0,'visible':True},'shoes':{'design':1}},
            'dress-old-shoes': {'dress':{'design':0,'visible':True}},
            'separates-new-shoes': {'top':{'design':1},'bottom':{'design':1},'shoes':{'design':1}},
            'dress-purple-check': {'dress':{'design':0,'visible':True,'color':'#b198f2','pattern':5},'shoes':{'design':1}},
            'dress-red-dot': {'dress':{'design':0,'visible':True,'color':'#dc526a','pattern':1},'shoes':{'design':1}},
        }
        for name,patches in shots.items():
            data = page.evaluate('''patches=>{
                state=fresh();
                for(const [k,patch] of Object.entries(patches))applyWear(state,k,patch);
                draw();
                return canvas.toDataURL('image/png').split(',')[1];
            }''', patches)
            (output / f'{name}.png').write_bytes(base64.b64decode(data))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('preview', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True,exist_ok=True)
    with serve(args.preview.parent) as url,sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'))
        page=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        exercise(page,f'{url}/{args.preview.name}/',args.output)
    print('D01/S02 outfit, independent shoes, exclusivity, legacy restore and PNG export passed.')


if __name__=='__main__':
    main()
