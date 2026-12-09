"""Fit archived PNGs to the fixed canvas and generate coincident tint masks."""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, gaussian_filter, label, map_coordinates

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parents[1] / 'assets/layers/base.png'
ITEMS = {
    'T04': ('top', 'マジカルアイドルトップス', (315, 470), (570, 476)),
    'B04': ('bottom', 'スターティアードスカート', (270, 834), (660, 474)),
    'D03': ('dress', 'フラワーサンシャインワンピース', (250, 463), (700, 1010)),
}


def ramp(values, low, high):
    v = np.clip((values-low)/(high-low), 0, 1)
    return v*v*(3-2*v)


def clean(path):
    rgba = np.array(Image.open(path).convert('RGBA'))
    regions, _ = label(rgba[:, :, 3] > 120)
    primary = regions == (np.bincount(regions.ravel())[1:].argmax()+1)
    rgba[~binary_dilation(primary, iterations=3)] = 0
    image = Image.fromarray(rgba)
    return image.crop(image.getbbox())


def sample(art, sx, sy):
    rgba = np.asarray(art, dtype=np.float32)
    alpha = rgba[:, :, 3:4]
    fields = np.concatenate((rgba[:, :, :3]*alpha/255, alpha), axis=-1)
    output = np.stack([map_coordinates(field, (sy,sx), order=1)
                       for field in fields.transpose(2,0,1)], axis=-1)
    np.divide(output[:, :, :3]*255, output[:, :, 3:4], out=output[:, :, :3],
              where=output[:, :, 3:4]>0)
    return Image.fromarray(np.rint(output).clip(0,255).astype(np.uint8))


def fit(art, size, ident):
    width, height = size
    y, x = np.indices((height,width), dtype=np.float32)
    sy = y
    if ident == 'D03':
        sy = np.interp(y, [0, 284, 380, height-1], [0, .263*(height-1), .37*(height-1), height-1])
    center = x-width/2
    if ident == 'T04':
        amount = np.interp(y+470,[640,675,720,753,777,804],[0,0.08,0.15,0.17,0.08,0])
        x -= center*amount*(1-ramp(abs(center),160,235))
    if ident == 'D03':
        amount = np.interp(y+463,[665,699,733,770,818,852,883],
                           [0,0.16,0.23,0.34,0.27,0.14,0])
        x -= center*amount*(1-ramp(abs(center),160,235))
    if ident == 'B04':
        # Align the waistband at the same width as B03 before keeping the full tier flare.
        gain = np.interp(y, [0,72,200,height-1], [1.03,1.03,1,1])
        x = (x-width/2)*gain+width/2
    return sample(art, x*(art.width-1)/(width-1), sy*(art.height-1)/(height-1))


def tint_mask(art, ident):
    r,g,b,a = np.asarray(art,dtype=np.float32).transpose(2,0,1)
    if ident == 'D03':
        # Peach is warmer in red than the butter-yellow and neutral flower trim.
        weight = ramp((r-g)-0.8*(g-b), 4, 23)*ramp(r-g, 10, 23)
        fixed = (g-b>36)&((r-g)<0.82*(g-b))
        y,x = np.indices(r.shape)
        y,x = y+463,x+250
        # Hand-traced fabric highlight channels stop at the gold hem and avoid
        # the daisies. Keep the source luminance while recoloring the warm shine.
        landmarks = [1025, 1125, 1175, 1235, 1285, 1330, 1370]
        left = np.interp(y,landmarks,[535,516,498,481,457,416,390])
        right = np.interp(y,landmarks,[677,677,698,718,727,746,765])
        corridor = np.maximum(1-ramp(abs(x-left),11,25),1-ramp(abs(x-right),8,20))
        hem = np.interp(x,[250,285,334,388,416,470,504,554,600,654,705,758,823,880,934],
                        [1340,1323,1362,1373,1370,1404,1390,1402,1415,1406,1396,1363,1401,1378,1337])
        folds = corridor*ramp(y,1025,1080)*(1-ramp(y-hem,-6,0))
        # Keep near-white flower petals and olive leaves outside the mask.
        fold_fabric = (r-g>10)&(r-b>13)
        weight = np.maximum(weight,folds*fold_fabric)
        fixed &= (folds<0.12)|~fold_fabric
    else:
        # Mint remains distinguishable from gilt and ivory across saturated folds.
        weight = ramp(g-r,5,18)*ramp(b-r,-4,12)
        fixed = (g-r<4)
    fixed |= (a<175) | (np.maximum.reduce([r,g,b])<79)
    blurred = gaussian_filter(weight*(~fixed),0.45)
    return Image.fromarray(np.rint(255*blurred*(~fixed)).astype(np.uint8))


def finish_neck(art, mask, origin, ident):
    bx, by = origin
    left, right, top, height = (554, 643, 445, 96) if ident=='T04' else (520, 684, 445, 123)
    y = np.arange(top,top+height)[:,None]
    x = np.arange(left,right)
    base = Image.open(BASE).convert('RGBA')
    skin = np.array(base.crop((left-109,top-61,right-109,top+height-61)))
    chin = np.interp(x,[554,565,580,597,604,620,633,642],[447,451,457,463,462,457,451,448])
    skin[y<chin] = 0
    output = Image.new('RGBA',(art.width,art.height+by-top))
    layer = Image.fromarray(skin)
    output.alpha_composite(layer,(left-bx,0))
    output.alpha_composite(art,(0,by-top))
    tint = Image.new('L',output.size)
    tint.paste(mask,(0,by-top))
    if ident=='T04':
        front = np.interp(x,[554,568,584,600,616,631,642],[520,524,528,531,529,525,521])
        sides = ramp(x,554,557)*(1-ramp(x,639,642))
        extended = np.broadcast_to(skin[49:50].copy(),skin[55:].shape).copy()
        shadow = np.maximum(y[55:]-523,0)*0.6
        extended[:,:,:3] = np.clip(extended[:,:,:3]-shadow[:,:,None],0,255)
        skin[55:] = extended
    else:
        front = np.interp(x,[520,528,536,547,653,667,676,683],[521,548,558,561,561,558,548,523])
        sides = ramp(x,520,528)*(1-ramp(x,675,683))
    coverage = sides*ramp(y,466,473)*(1-ramp(y-front,-2,1))
    skin[:,:,3] = np.rint(skin[:,:,3]*coverage)
    output.alpha_composite(Image.fromarray(skin),(left-bx,0))
    box = (left-bx,0,right-bx,height)
    weights = np.array(tint.crop(box))
    weights[skin[:,:,3]>0] = 0
    tint.paste(Image.fromarray(weights),box[:2])
    return output,tint,[bx,top]


def main():
    records=[]
    for ident,(category,name,origin,size) in ITEMS.items():
        folder=ROOT/ident
        art=fit(clean(folder/'source.png'),size,ident)
        mask=tint_mask(art,ident)
        if category!='bottom':
            art,mask,origin=finish_neck(art,mask,origin,ident)
        art.save(folder/'art.png',optimize=True)
        mask.save(folder/'mask.png',optimize=True)
        art.thumbnail((200,160),Image.Resampling.LANCZOS)
        art.save(folder/'thumb.png',optimize=True)
        records.append({'id':ident,'category':category,'label':name,
                        'sources':[f'{ident}/source.png'],'thumbnail':f'{ident}/thumb.png',
                        'layers':[{'role':'front','origin':list(origin),
                                   'art':f'{ident}/art.png','mask':f'{ident}/mask.png'}]})
    coordinates=[
        {'label':'マジカルアイドルコーデ','items':{'top':'T04','bottom':'B04'}},
        {'label':'フラワーサンシャインコーデ','items':{'dress':'D03'}},
    ]
    (ROOT/'manifest.json').write_text(json.dumps({'items':records,'coordinates':coordinates},ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':
    main()
