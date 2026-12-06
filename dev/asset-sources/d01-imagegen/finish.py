"""Produce neutral chiffon and register the painted S02 asset to the avatar."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates, maximum_filter, minimum_filter


def load(path):
    with Image.open(path) as image:
        return image.convert('RGBA')


def ramp(value, lower, upper):
    t=np.clip((value-lower)/(upper-lower),0,1)
    return t*t*(3-2*t)


def neutral_chiffon(art, mask=None):
    data=np.asarray(art)
    red,green,blue,alpha=data.astype(np.float32).transpose(2,0,1)
    lum=.2126*red+.7152*green+.0722*blue
    cool=ramp(blue-red,1,18)*ramp(blue-green,2,13)
    gold=maximum_filter((red-blue>5)&(red-green>1),size=3)
    safe=(alpha>0)&~gold
    if mask is None:
        material=ramp(lum,95,151)
    else:
        y,x=np.indices(red.shape)
        distance=abs(x-401)
        cape=(y>87)&(y<259)
        sleeve=(y>=178)&(y<=612)&(distance>112)
        lower=(1-ramp(y,882,987))*ramp(y,558,735)
        material=np.maximum(cape|sleeve,lower)*ramp(lum,112,163)
        safe&=mask==0
    strength=.81*gaussian_filter((material*cool).astype(np.float32),.8)*safe
    # Lift shadows a little while holding the original fine value variation and alpha.
    base=lum+.18*(255-lum)
    white=np.stack((base+2,base+1,base+3),axis=-1)
    result=data.copy()
    result[:,:,:3]=np.rint(data[:,:,:3]*(1-strength[:,:,None])+white*strength[:,:,None]).clip(0,255)
    return Image.fromarray(result)


# Left-facing guide coordinates for the buckle, straps, charm, gem and sole.
# Each tuple maps a point on the fixed shoe alpha to the painted source.
SHOE_LANDMARKS = [
    (0,0,0,0),(125,0,125,0),(0,224,0,224),(125,224,125,224),
    (22,3,22,3),(101,2,103,1),(104,26,111,24),
    (23,31,22,33),(38,33,37,32),(62,34,62,34),(90,33,90,31),
    (16,63,16,63),(11,82,11,80),(0,82,0,80),
    (37,53,36,52),(87,52,89,51),(64,83,64,83),(63,102,64,102),
    (17,138,20,138),(24,149,25,149),(85,141,86,140),(102,120,103,120),
    (24,156,25,156),(40,167,40,168),(92,155,91,153),
    (64,152,65,152),(64,175,65,176),(63,195,65,194),
    (10,187,9,189),(115,191,120,190),(6,199,6,199),
    (23,214,23,211),(64,218,64,218),(110,210,115,208),(121,198,124,198),
]


def register_shoe(original, source):
    # Use the fixed footprint, including the openings and chain cutouts.
    old=np.asarray(original)
    prepared=np.asarray(source.resize(original.size,Image.Resampling.LANCZOS),dtype=np.float32)
    h,w=old.shape[:2]
    y,x=np.indices((h,w),dtype=np.float32)
    points=np.asarray(SHOE_LANDMARKS)
    sx,sy=LinearNDInterpolator(points[:,:2],points[:,2:])(x,y).transpose(2,0,1)
    sampled=np.stack([map_coordinates(prepared[:,:,i],(sy,sx),order=1) for i in range(4)],axis=-1)
    coverage=sampled[:,:,3]>165
    distance,nn=distance_transform_edt(~coverage,return_indices=True)
    painted=np.where(coverage[:,:,None],sampled[:,:,:3],sampled[nn[0],nn[1],:3])
    strength=1-ramp(distance,1,5)
    result=old.copy()
    result[:,:,:3]=np.rint(old[:,:,:3]*(1-strength[:,:,None])+painted*strength[:,:,None]).clip(0,255)
    result[old[:,:,3]==0,:3]=0
    return Image.fromarray(result)


def shoe_mask(art):
    r,g,b,a=np.asarray(art).astype(np.float32).transpose(2,0,1)
    x,y=np.meshgrid(np.arange(art.width),np.arange(art.height))
    blue=ramp(b-r,10,25)*ramp(b-g,6,16)*ramp(r,12,30)
    gold=(r-b>7)&(r-g>2)
    gem=((x-64)/11)**2+((y-175)/14)**2<1
    protect=maximum_filter(gold|gem|(g-r>17),size=3)
    interior=minimum_filter(a,size=3)>=232
    selected=interior&~protect
    amount=gaussian_filter((selected*blue).astype(np.float32),.35)
    return Image.fromarray(np.rint(255*amount*selected).astype(np.uint8))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('layers',type=Path)
    parser.add_argument('source',type=Path,help='pair of shoes from ImageGen')
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    for name in ('dress_01_art','dress_01_rear'):
        mask=None
        if name=='dress_01_art':
            with Image.open(args.layers/f'{name}_tintmask.png') as im:
                mask=np.array(im.convert('L'))
        neutral_chiffon(load(args.layers/f'{name}.png'),mask).save(args.output/f'{name}.png')
    raw=load(args.source)
    for side,bounds in [('left',(0,0,raw.width//2,raw.height)),('right',(raw.width//2,0,raw.width,raw.height))]:
        name=f'shoes_02_{side}'
        original=load(args.layers/f'{name}.png')
        half=raw.crop(bounds)
        tight=half.getchannel('A').point(lambda a:255 if a>=140 else 0).getbbox()
        if not tight:
            raise ValueError(f'Missing {side} shoe')
        source=half.crop(tight)
        mirrored=side=='right'
        if mirrored:
            original=original.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            source=source.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        fitted=register_shoe(original,source)
        mask=shoe_mask(fitted)
        if mirrored:
            fitted=fitted.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            mask=mask.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        fitted.save(args.output/f'{name}.png')
        mask.save(args.output/f'{name}_tintmask.png')



if __name__=='__main__':
    main()
