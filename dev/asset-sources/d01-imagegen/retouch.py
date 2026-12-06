"""Expand the dye to navy folds and fit the S02 vamp over the foot silhouette."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates, maximum_filter, minimum_filter

SHOES = {'left': (459, 2120), 'right': (615, 2120)}


def load(path):
    with Image.open(path) as image:
        return np.array(image.convert('RGBA'))


def luminance_mask(path):
    with Image.open(path) as image:
        return np.array(image.convert('L'))


def ramp(value, low, high):
    t=np.clip((value-low)/(high-low),0,1)
    return t*t*(3-2*t)


def dress_mask(art, previous):
    r,g,b,a=art.astype(np.float32).transpose(2,0,1)
    y,x=np.indices(r.shape)
    # The navy starts underneath the scalloped lace hem. Its edge has to
    # follow the painted scallops instead of ending at one horizontal row.
    edge_x=[0,258,274,286,300,312,333,350,374,396,417,435,451,471,491,520,540,554,802]
    edge_y=[224,221,209,210,214,223,227,223,220,232,231,225,229,227,214,202,192,193,224]
    lace_edge=np.interp(x,edge_x,edge_y)
    seam_rows=[0,194,210,239,268,294,335,370,400,435,480,530,580,615]
    left=np.interp(y,seam_rows,[289,295,288,273,264,267,276,281,266,245,221,194,166,143])
    right=np.interp(y,seam_rows,[511,509,510,516,524,535,525,548,547,561,587,611,639,658])
    bodice=(y>=lace_edge)&(x>=left)&(x<=right)&(a>=215)
    lower=(y>=615)&(a>=20)
    trim=Image.new('L',(art.shape[1],art.shape[0]))
    draw=ImageDraw.Draw(trim)
    # Blue collar, shoulder bindings and the bow with its pointed tails.
    for panel in (
        [(345,0),(453,0),(453,43),(345,43)],
        [(286,42),(320,41),(320,64),(289,81),(285,77)],
        [(485,43),(516,45),(515,80),(485,63)],
        [(313,39),(328,29),(359,34),(400,49),(447,33),(473,36),(478,57),
         (470,83),(450,93),(422,87),(402,76),(376,87),(346,94),(323,88)],
        [(389,78),(406,78),(395,129),(391,160),(381,164),(369,148),(350,154),(364,129)],
        [(405,75),(420,77),(439,93),(463,160),(439,150),(429,160),(418,120)],
    ):
        draw.polygon(panel,fill=255)
    fabric=bodice|lower|(np.asarray(trim)>0)

    gold=(r-b>5)&(r-g>1)&(r>71)
    upper_gem=(((x-400)/16)**2+((y-62)/23)**2)<1
    waist_gem=(((x-481)/15)**2+((y-384)/24)**2)<1
    gems=upper_gem|waist_gem|((g-r>25)&(b-r>27)&(y<430))
    unsafe=maximum_filter(gold|gems,size=3)
    # Take strong navy all the way to full dye. A narrow chroma ramp protects
    # the white highlight bands, but does not leave the old blue in dark folds.
    color=ramp(b-r,12,24)*ramp(b-g,11,22)*(1-ramp(r,151,184))
    weight=gaussian_filter((color*fabric).astype(np.float32),.55)
    # Blend the painted gauze transitions just over the lower navy rather
    # than tinting tiny isolated flecks in the airy highlights.
    soft=gaussian_filter(weight,1.45)
    weight=np.where((y>=605)&(color<.98),soft,weight)
    return np.rint(255*weight*fabric*(~unsafe)*(color>0)).astype(np.uint8)


def fit_foot(shoe, mask, foot, y0):
    alpha=shoe[:,:,3].astype(np.float32)/255
    h,w=alpha.shape
    y,x=np.indices((h,w),dtype=np.float32)
    mapping=x.copy()
    shifts=np.zeros((h,2),dtype=np.float32)
    for row in range(h):
        body=np.flatnonzero(foot[row]>=35)
        fabric=np.flatnonzero(shoe[row,:,3]>=128)
        if body.size<2 or fabric.size<2:
            continue
        lo,hi=fabric[[0,-1]]
        shifts[row]=(min(0,max(1,body[0]-3)-lo),max(0,min(w-2,body[-1]+3)-hi))
    shifts=gaussian_filter1d(shifts,2.5,axis=0)
    for row in range(h):
        amount=float(ramp(y0+row,2249,2268))
        fabric=np.flatnonzero(shoe[row,:,3]>=128)
        if not amount or fabric.size<2:
            continue
        lo,hi=fabric[[0,-1]]
        midpoint=(lo+hi)/2
        left=max(0,lo+shifts[row,0]*amount)
        right=min(w-1,hi+shifts[row,1]*amount)
        mapping[row]=np.interp(x[row],(0,left,midpoint,right,w-1),(0,lo,midpoint,hi,w-1))
    coords=(y,mapping)
    coverage=map_coordinates(alpha,coords,order=1)
    premult=shoe[:,:,:3].astype(np.float32)*alpha[:,:,None]
    rgb=np.stack([map_coordinates(premult[:,:,i],coords,order=1) for i in range(3)],axis=-1)
    rgb=np.divide(rgb,coverage[:,:,None],out=np.zeros_like(rgb),where=coverage[:,:,None]>0)
    retouched=np.rint(np.concatenate((rgb,coverage[:,:,None]*255),axis=-1)).clip(0,255).astype(np.uint8)
    dye=map_coordinates(mask.astype(np.float32),coords,order=1)
    r,g,b,a=retouched.astype(np.float32).transpose(2,0,1)
    metal=(r-b>7)&(r-g>2)
    safe=(minimum_filter(a,size=3)>=232)&~maximum_filter(metal,size=3)
    return retouched,np.rint(dye*safe).astype(np.uint8)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('layers',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    layers=args.layers
    dress=load(layers/'dress_01_art.png')
    old_dress_mask=luminance_mask(layers/'dress_01_art_tintmask.png')
    Image.fromarray(dress_mask(dress,old_dress_mask)).save(args.output/'dress_01_art_tintmask.png')

    base=Image.new('RGBA',(1200,2400))
    base.alpha_composite(Image.fromarray(load(layers/'base.png')),(109,61))
    foot_alpha=np.asarray(base.getchannel('A'))
    for side,(x,y) in SHOES.items():
        name=f'shoes_02_{side}'
        shoe=load(layers/f'{name}.png')
        mask=luminance_mask(layers/f'{name}_tintmask.png')
        height,width=mask.shape
        foot=foot_alpha[y:y+height,x:x+width]
        image,new_mask=fit_foot(shoe,mask,foot,y)
        Image.fromarray(image).save(args.output/f'{name}.png')
        Image.fromarray(new_mask).save(args.output/f'{name}_tintmask.png')


if __name__=='__main__':
    main()
