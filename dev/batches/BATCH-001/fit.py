"""Prepare the batch PNGs and manifest from the archived ImageGen originals."""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, gaussian_filter, label, map_coordinates, maximum_filter

ROOT = Path(__file__).resolve().parent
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
        art.save(directory/'art.png')
        make_mask(art,ident).save(directory/'mask.png')
        thumb=art.copy()
        thumb.thumbnail((200,160),Image.Resampling.LANCZOS)
        thumb.save(directory/'thumb.png')
        records.append({'id':ident,'category':category,'label':label,'sources':[f'{ident}/source.png'],
                        'thumbnail':f'{ident}/thumb.png','layers':[{'role':'front',
                        'art':f'{ident}/art.png','mask':f'{ident}/mask.png','origin':origin}]})
    (ROOT/'manifest.json').write_text(json.dumps({'items':records},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
