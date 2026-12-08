"""Prepare the batch PNGs and manifest from the archived ImageGen originals."""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, gaussian_filter, label, map_coordinates, maximum_filter

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parents[1] / "assets/layers/base.png"
NECK_Y = 443
LABELS = {
    'T03': ('top', 'リボンパフスリーブブラウス'),
    'B03': ('bottom', 'レースフレアスカート'),
    'D02': ('dress', 'クラシカルプリンセスワンピース'),
}


def clean(path):
    with Image.open(path) as image:
        rgba = np.array(image.convert('RGBA'))
    labels, count = label(rgba[:, :, 3] >= 130)
    if not count:
        raise ValueError(f'No garment silhouette in {path}')
    areas = np.bincount(labels.ravel())
    main = labels == (areas[1:].argmax() + 1)
    keep = binary_dilation(main, iterations=2)
    rgba[~keep] = 0
    return Image.fromarray(rgba)


def fit_dress(im):
    src = np.asarray(im, dtype=np.float32)
    output = (824, 1135)
    y,x = np.indices((output[1],output[0]),dtype=np.float32)
    sy = np.interp(y+465,[465,474,533,650,686,762,858,932,958,1070,1200,1380,1594,1599],
                   [40,48,103,200,230,310,395,478,520,650,745,950,1254,1260])
    source_rows=[40,95,130,230,330,415,485,540,650,745,950,1254,1260]
    inner=np.interp(sy,source_rows,[95,176,162,130,120,125,170,198,260,355,450,558,560])
    inner_fit=np.interp(sy,source_rows,[82,167,160,149,129,113,149,173,212,252,318,377,377])
    outer=np.interp(sy,source_rows,[380,380,355,322,320,350,360,410,480,510,550,570,574])
    outer_fit=np.interp(sy,source_rows,[390,390,360,225,242,310,325,344,368,384,394,394,396])
    dx=abs(x-412)
    sx=600+np.sign(x-412)*np.where(dx<=inner_fit,dx*inner/inner_fit,
        inner+(dx-inner_fit)*(outer-inner)/(outer_fit-inner_fit))
    alpha=src[:,:,3]/255
    fields=np.concatenate((src[:,:,:3]*alpha[:,:,None],src[:,:,3:4]),axis=2)
    data=np.stack([map_coordinates(fields[:,:,i],(sy,sx),order=1) for i in range(4)],axis=-1)
    np.divide(data[:,:,:3]*255,data[:,:,3:4],out=data[:,:,:3],where=data[:,:,3:4]>0)
    return Image.fromarray(np.rint(data).clip(0,255).astype(np.uint8))


def ramp(data,low,high):
    x=np.clip((data-low)/(high-low),0,1)
    return x*x*(3-2*x)


def remap_rows(art, origin, rows):
    """Refit the fabric at each landmark, keeping premultiplied edges clean."""
    rgba = np.asarray(art, dtype=np.float32)
    height, width = rgba.shape[:2]
    y, x = np.indices((height, width), dtype=np.float32)
    x += origin[0]
    y_canvas = y + origin[1]
    edges = np.asarray(rows)
    source_x = edges[0, 1::2]
    offsets = np.stack([
        np.interp(y_canvas[:, 0], edges[:, 0], edges[:, j])
        for j in range(2, len(edges[0]), 2)
    ], axis=1)
    sx = np.stack([
        np.interp(row, source_x + shift, source_x, left=np.nan, right=np.nan) - origin[0]
        for row, shift in zip(x, offsets)
    ])
    sx = np.where(np.isnan(sx), x - origin[0], sx)
    alpha = rgba[:, :, 3:4]
    fields = np.concatenate((rgba[:, :, :3] * alpha / 255, alpha), axis=-1)
    result = np.stack([
        map_coordinates(field, (y, sx), order=1) for field in fields.transpose(2, 0, 1)
    ], axis=-1)
    np.divide(result[:, :, :3] * 255, result[:, :, 3:4],
              out=result[:, :, :3], where=result[:, :, 3:4] > 0)
    return Image.fromarray(np.rint(result).clip(0, 255).astype(np.uint8))


def fit_sleeves(art, origin, ident):
    # Bends and cuff allowances follow the two fixed arms in canvas coordinates.
    if ident == 'T03':
        shifts = [(710,0,0,0,0),(731,0,9,-10,0),(748,0,6,-8,0),(772,0,0,0,0)]
    else:
        shifts = [(645,0,0,0,0),(690,-5,0,0,5),(728,-3,2,-2,3),
                  (770,-6,1,-1,6),(800,-12,3,-3,12),(835,-7,8,-8,7),
                  (856,-5,13,-14,5),(879,-5,31,-31,5),
                  (900,-4,39,-39,4),(917,0,24,-24,0),(928,0,12,-12,0),
                  (950,0,0,0,0)]
    columns = ((200, 372, 438, 510, 690, 762, 828, 1000) if ident == 'T03'
               else (200, 352, 402, 510, 690, 798, 848, 1000))
    rows = []
    for y, left_outer, left_inner, right_inner, right_outer in shifts:
        offsets = (0, left_outer, left_inner, 0, 0, right_inner, right_outer, 0)
        rows.append([y] + [value for pair in zip(columns, offsets) for value in pair])
    return remap_rows(art, origin, rows)


def lower_t03_collar(art, tint, origin):
    """Lower the inner ruffle so exposed neck connects the chin and collar."""
    left, top, right, bottom = 507, 443, 696, 533
    box = (left-origin[0], top-origin[1], right-origin[0], bottom-origin[1])
    rgba = np.asarray(art.crop(box), dtype=np.float32)
    y, x = np.indices(rgba.shape[:2], dtype=np.float32)
    displacement = 25 * ramp(x+left, 508, 551) * (1-ramp(x+left, 646, 695))
    # Keep the lower join fixed. The fit opens a continuous strip of neck.
    source_y = y - displacement * (bottom-top-1-y)/(bottom-top-1-displacement)
    alpha = rgba[:, :, 3:4]
    fields = np.concatenate((rgba[:, :, :3]*alpha/255, alpha), axis=-1)
    fitted = np.stack([
        map_coordinates(field, (source_y, x), order=1) for field in fields.transpose(2, 0, 1)
    ], axis=-1)
    np.divide(fitted[:, :, :3]*255, fitted[:, :, 3:4],
              out=fitted[:, :, :3], where=fitted[:, :, 3:4] > 0)
    mask = map_coordinates(np.asarray(tint.crop(box)), (source_y, x), order=1)
    # At the moved neckline, keep partially covered neck pixels out of tint.
    exposed_neck = (x+left >= 555) & (x+left < 642) & (y+top < 510)
    mask[(fitted[:, :, 3] < 175) | (exposed_neck & (fitted[:, :, 3] < 254.5))] = 0
    art.paste(Image.fromarray(np.rint(fitted).clip(0, 255).astype(np.uint8)), box[:2])
    tint.paste(Image.fromarray(mask), box[:2])


def expose_t03_neck(result, tint, base, x0):
    # Trace the upper edge of the front frill. Neck skin covers the back
    # frill inside this opening, while the front frill stays above the skin.
    left, top, right, bottom = 554, 471, 643, 515
    x = np.arange(left, right)
    y = np.arange(top, bottom)[:, None]
    front_edge = np.interp(x, [554,560,568,577,581,584,590,599,610,618,622,626,634,642],
                           [503,502,501,501,503,508,511,513,512,510,507,502,501,502])
    sides = ramp(x, 554, 557) * (1-ramp(x, 639, 642))
    coverage = sides * ramp(y, 471, 477) * (1-ramp(y-front_edge, -1, 1.2))
    patch = np.array(base.crop((left-109, top-61, right-109, bottom-61)))
    # The front ruffle casts a soft contact shadow inside the opening.
    shadow = np.exp(np.minimum((y-front_edge)/4, 0))[:, :, None]
    patch[:, :, :3] = np.rint(np.clip(patch[:, :, :3] - shadow*[15, 17, 16], 0, 255))
    patch[:, :, 3] = np.rint(patch[:, :, 3] * coverage)
    x1, y1 = left-x0, top-NECK_Y
    result.alpha_composite(Image.fromarray(patch), (x1, y1))
    bounds = (x1, y1, right-x0, bottom-NECK_Y)
    weight = np.array(tint.crop(bounds))
    weight[patch[:, :, 3] > 0] = 0
    tint.paste(Image.fromarray(weight), (x1, y1))


def fit_neck(art, mask, origin, ident):
    base = Image.open(BASE).convert('RGBA')
    x0, y0 = origin
    width, height = art.size
    neck = np.zeros((height + y0 - NECK_Y, width, 4), dtype=np.uint8)
    cols = np.arange(555, 642)
    rows = np.arange(NECK_Y, 510)
    patch = np.asarray(base.crop((555-109, NECK_Y-61, 642-109, 510-61))).copy()
    # Trace the lower edge of the chin so the clothing contains only neck skin.
    chin = np.interp(cols, [555,565,580,597,604,620,633,641],
                     [447,451,457,463,462,457,451,448])
    patch[rows[:, None] < chin] = 0
    neck[:len(rows), cols-x0] = patch
    result = Image.fromarray(neck)
    tint = Image.new('L', result.size)
    tint.paste(mask, (0, y0-NECK_Y))
    if ident == 'T03':
        padded = Image.new('RGBA', result.size)
        padded.paste(art, (0, y0-NECK_Y))
        lower_t03_collar(padded, tint, [x0, NECK_Y])
        result.alpha_composite(padded)
        expose_t03_neck(result, tint, base, x0)
    else:
        result.alpha_composite(art, (0, y0-NECK_Y))
    if ident == 'D02':
        # The opening exposes the center of the neck. Leave the sides of the
        # rear collar visible and keep the cream front lip over the neck.
        yy, xx = np.indices((56, len(cols)))
        y = yy + 470
        front = np.interp(cols, [555,563,575,588,600,612,625,637,641],
                          [501,508,515,519,523,520,516,508,503])
        coverage = np.minimum.reduce([
            np.broadcast_to(ramp(cols, 555, 558), xx.shape),
            np.broadcast_to(1-ramp(cols, 638, 641), xx.shape),
            ramp(y, 470, 476),
            1-ramp(y-front, -2.8, 0.3),
        ])
        color = np.asarray(base.crop((555-109, 471-61, 642-109, 472-61)))[0, :, :3]
        shadow = np.clip((y-471)/52, 0, 1)[..., None] * np.array([13, 16, 15])
        overlay = np.dstack((np.clip(color-shadow, 0, 255), np.rint(coverage*255))).astype(np.uint8)
        result.alpha_composite(Image.fromarray(overlay), (555-x0, 470-NECK_Y))
        tint_array = np.array(tint)
        tint_array[470-NECK_Y:526-NECK_Y, cols-x0] *= (coverage == 0)
        tint = Image.fromarray(tint_array)
    return result, tint, [x0, NECK_Y]

def make_mask(im, ident):
    r,g,b,a = np.asarray(im).astype(np.float32).transpose(2,0,1)
    if ident=='D02':
        weight=ramp(b-g-.75*(r-g),2,11)*ramp(b-g,5,13)
        protected=maximum_filter((r-b>8)&(r-g>2),size=3)
    else:
        weight=ramp(r-g,16,32)*ramp(r+b-2*g,11,27)
        protected=maximum_filter((g-b>12)|(r-g<10),size=3)
    selected=(a>=175)&~protected&(weight>0)
    blurred=gaussian_filter((weight*selected).astype(np.float32),0.45)
    return Image.fromarray(np.rint(255*blurred*selected).astype(np.uint8))


def main():
    records=[]
    for ident,(category,label) in LABELS.items():
        directory=ROOT/ident
        source=clean(directory/'source.png')
        if ident=='D02':
            art=fit_dress(source)
            origin=[188,465]
        else:
            size,origin=((572,537),[315,455]) if ident=='T03' else ((640,485),[280,835])
            art=source.crop(source.getchannel('A').getbbox()).resize(size,Image.Resampling.LANCZOS)
        if ident == 'B03':
            # Raise only the waist at the center of the skirt; keep the lace hem.
            waist = art.crop((0, 0, art.width, 110))
            padded = Image.new('RGBA', (art.width, art.height+5))
            padded.paste(waist.resize((art.width, 115), Image.Resampling.LANCZOS), (0, 0))
            padded.paste(art.crop((0, 110, art.width, art.height)), (0, 115))
            art = padded
            origin[1] -= 5
            mask = make_mask(art, ident)
        else:
            art = fit_sleeves(art, origin, ident)
            art, mask, origin = fit_neck(art, make_mask(art, ident), origin, ident)
        art.save(directory/'art.png')
        mask.save(directory/'mask.png')
        thumb=art.copy()
        thumb.thumbnail((200,160),Image.Resampling.LANCZOS)
        thumb.save(directory/'thumb.png')
        records.append({'id':ident,'category':category,'label':label,'sources':[f'{ident}/source.png'],
                        'thumbnail':f'{ident}/thumb.png','layers':[{'role':'front',
                        'art':f'{ident}/art.png','mask':f'{ident}/mask.png','origin':origin}]})
    (ROOT/'manifest.json').write_text(json.dumps({'items':records},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
