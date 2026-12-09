"""Fit archived PNGs to the fixed canvas and generate coincident tint masks."""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator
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


def fit_shoulders(art, origin, ident):
    """Lower the sleeve caps to the fixed shoulders and blend into the puffs."""
    bx, by = origin
    last = 663-by
    crop = art.crop((0, 0, art.width, last))
    y, x = np.indices((crop.height, crop.width), dtype=np.float32)
    across = np.minimum(x+bx, 1200-x-bx)
    landmarks = [315, 355, 390, 425, 455, 480, 500, 520, 546]
    if ident == 'T04':
        drops = [2, 12, 26, 36, 41, 40, 34, 20, 0]
    else:
        drops = [0, 5, 13, 31, 49, 52, 43, 17, 0]
    shift = PchipInterpolator(landmarks, drops)(np.clip(across, landmarks[0], landmarks[-1]))
    # Use the inverse map so the upper fabric moves down and the cuff stays fixed.
    source_y = y-shift*(1-ramp(y+by, 493, 662))
    art.paste(sample(crop, x, source_y), (0, 0))


def fit_cuffs(art, origin, ident):
    """Spread each cuff over both arm edges while retaining the puff above it."""
    bx, by = origin
    if ident == 'T04':
        levels, strength = [625, 648, 665, 704, 724, 734], [0, .5, 1, 1, .9, 0]
        landmarks = [315, 350, 365, 431, 477, 540]
        shifts = [0, 4, 15, 31, 0, 0]
    else:
        levels, strength = [650, 675, 695, 725, 746, 760], [0, .4, 1, 1, .95, 0]
        landmarks = [250, 340, 387, 445, 482, 540]
        shifts = [0, -3, -13, 24, 2, 0]
    last = levels[-1] - by
    first = levels[0] - by
    box = (0, first, art.width, last)
    strip = art.crop(box)
    x = np.arange(art.width) + bx
    anchors = np.array([*landmarks, *(1200-v for v in reversed(landmarks))])
    shift = np.array([*shifts, *(-v for v in reversed(shifts))])
    blend = PchipInterpolator(levels, strength)(np.arange(levels[0], levels[-1]))
    source_x = np.stack([np.interp(x, anchors + t*shift, anchors) - bx for t in blend])
    # Pixels beyond the rightmost landmark are outside the left/right warp.
    source_x[:, x>anchors[-1]] = x[x>anchors[-1]] - bx
    y = np.broadcast_to(np.arange(strip.height)[:, None], source_x.shape)
    cuff = sample(strip, source_x, y)
    # Keep the bodice behind the widened cuffs. Fit its outer side independently
    # so the base underlayer cannot peek through the cuff/bodice junction.
    center = 600-bx
    local_x = x-bx
    torso_x = center+(local_x-center)*(1-.095*blend[:,None])
    torso = np.array(sample(strip, torso_x, y))
    base = Image.open(BASE).convert('RGBA')
    base_strip = np.asarray(base.crop((bx-109, levels[0]-61, bx+art.width-109, levels[-1]-61)))
    r,g,b,a = base_strip.astype(np.int16).transpose(2,0,1)
    backing = (b>r+6)&(b>g+15)&(a>127)
    backing = binary_dilation(backing, iterations=2)
    inside = ramp(x, 435, 454)*(1-ramp(x, 746, 765))
    torso[:,:,3] = np.rint(torso[:,:,3]*inside*backing)
    merged = Image.fromarray(torso)
    merged.alpha_composite(cuff)
    art.paste(merged, box[:2])


def finish_neck(art, mask, origin, ident):
    """Fit the open neckline with skin from the unchanged fixed base."""
    bx, by = origin
    left, right, top = 490, 711, 445
    if ident == 'T04':
        trace_y = [445, 473, 483, 495, 505, 514, 523, 529, 534]
        trace_x = [506, 506, 510, 517, 527, 540, 558, 579, 600]
    else:
        trace_y = [445, 468, 490, 515, 536, 550, 558, 562, 564]
        trace_x = [497, 499, 505, 510, 516, 520, 528, 545, 600]
    bottom = trace_y[-1]+1
    y = np.arange(top,bottom)[:,None]
    x = np.arange(left,right)
    opening_left = PchipInterpolator(trace_y, trace_x)(np.clip(y, top, trace_y[-1]))
    coverage = ramp(x-opening_left, -1, 1.2)*ramp(1200-opening_left-x, -1, 1.2)
    base = Image.open(BASE).convert('RGBA')
    skin = np.array(base.crop((left-109,top-61,right-109,bottom-61)))
    r,g,b = skin[:,:,:3].astype(np.int16).transpose(2,0,1)
    chin = np.interp(x,[554,565,580,597,604,620,633,642],[447,451,457,463,462,457,451,448])
    skin[(y<chin)|(r<=b)|(r<=g)] = 0

    output = Image.new('RGBA',(art.width,art.height+by-top))
    output.paste(art,(0,by-top))
    tint = Image.new('L',output.size)
    tint.paste(mask,(0,by-top))
    box = (left-bx,0,right-bx,bottom-top)
    collar = np.array(output.crop(box))
    # Cut away the visible interior panel, then occlude the rear rim with the
    # neck and upper chest. The front trim remains outside this cutout.
    if ident == 'T04':
        # Remove the gray backing exposed between the shifted trim and skin.
        across = np.minimum(x, 1200-x)
        trim = np.interp(across, [508, 515, 529, 545, 560, 580, 600],
                         [505, 514, 518, 524, 529, 533, 534])
        c_r,c_g,c_b = collar[:,:,:3].astype(np.int16).transpose(2,0,1)
        gray = (1-ramp(c_r-c_b, 12, 27))*(1-ramp(c_g-c_b, 2, 9))
        backing = gray*ramp(across, 509, 515)*(1-ramp(y-trim, -.3, 1.2))
        round_ends = ramp(across, 501, 510)*(1-ramp(across, 520, 528))*(1-ramp(y, 503, 510))
        coverage = np.maximum.reduce([coverage, backing, np.broadcast_to(round_ends, coverage.shape)])
    collar[:,:,3] = np.rint(collar[:,:,3]*(1-coverage))
    skin[:,:,3] = np.rint(skin[:,:,3]*coverage)
    interior = Image.fromarray(skin)
    interior.alpha_composite(Image.fromarray(collar))
    output.paste(interior,box[:2])
    weights = np.array(tint.crop(box))
    weights[(coverage>0)&((skin[:,:,3]>0)|(collar[:,:,3]<175))] = 0
    tint.paste(Image.fromarray(weights),box[:2])
    return output,tint,[bx,top]


def main():
    records=[]
    for ident,(category,name,origin,size) in ITEMS.items():
        folder=ROOT/ident
        art=fit(clean(folder/'source.png'),size,ident)
        if category!='bottom':
            fit_shoulders(art,origin,ident)
            fit_cuffs(art,origin,ident)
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
