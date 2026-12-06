from pathlib import Path
from sys import argv

import numpy as np
from PIL import Image
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates, maximum_filter

# Coordinates on the two 803×993 fitting grids after trimming the generated margins.
# Each row maps a landmark on the fixed game layer to its painted counterpart.
FRONT_LANDMARKS = [
    (0,0,0,0),(802,0,802,0),(0,992,0,992),(802,992,802,992),
    (350,1,340,1),(447,1,461,1),(399,13,400,19),
    (322,41,313,50),(475,43,493,49),(400,63,401,74),
    (293,62,279,76),(507,62,522,78),
    (196,169,185,189),(605,177,616,187),(255,204,246,223),(551,204,556,223),
    (400,225,401,244),(272,264,287,265),(529,264,515,266),
    (273,311,295,312),(531,311,507,311),(400,300,400,302),
    (285,360,294,343),(515,360,501,342),(400,368,399,350),
    (289,397,291,378),(502,399,502,378),(481,388,477,381),
    (245,462,245,448),(558,465,550,446),
    (207,533,206,515),(599,533,593,514),
    (177,598,173,593),(625,598,627,596),
    (79,442,83,444),(723,442,719,441),
    (30,514,33,493),(771,514,765,496),
    (60,551,67,537),(106,562,122,556),(80,592,87,589),
    (744,551,738,536),(697,562,678,555),(720,595,711,587),
    (288,512,281,501),(479,533,469,525),(591,652,574,635),
    (126,700,125,693),(678,700,678,698),(400,690,400,690),
    (82,794,76,793),(722,793,729,793),
    (399,784,400,780),(399,824,401,820),
    (349,855,340,847),(454,851,461,848),
    (7,912,7,899),(796,911,796,899),
    (97,929,97,921),(711,929,701,921),
    (177,987,166,979),(652,988,645,979),
]


def ramp(data, low, high):
    fraction=np.clip((data-low)/(high-low),0,1)
    return fraction*fraction*(3-2*fraction)


def load(path):
    with Image.open(path) as im:
        return im.convert('RGBA')


def registered_front(original, generated):
    width,height=original.size
    raw=np.asarray(generated.crop((0,13,1129,1393)).resize(original.size,Image.Resampling.LANCZOS),dtype=np.float32)
    landmarks=np.asarray(FRONT_LANDMARKS)
    y,x=np.indices((height,width))
    remap=LinearNDInterpolator(landmarks[:,:2],landmarks[:,2:])
    coords=remap(x,y)
    sample_x,sample_y=coords.transpose(2,0,1)
    source=[map_coordinates(raw[:,:,i],(sample_y,sample_x),order=1) for i in range(4)]
    rgba=np.stack(source,axis=-1)
    return blend_on_alpha(original, rgba, feather=(0,6)),sample_x,sample_y


def blend_on_alpha(original, sampled, feather=(1,9)):
    old=np.asarray(original)
    sample_alpha=sampled[:,:,3]
    # Extend the painted color by a few pixels at the fitted edge so a
    # near-transparent edge pixel cannot tint the old silhouette.
    valid=sample_alpha>=178
    distance,neighbors=distance_transform_edt(~valid,return_indices=True)
    painted=np.where(valid[:,:,None],sampled[:,:,:3],sampled[neighbors[0],neighbors[1],:3])
    strength=(1-ramp(distance,*feather))[:,:,None]
    detail=old.copy()
    detail[:,:,:3]=np.rint(old[:,:,:3]*(1-strength)+painted*strength).clip(0,255)
    detail[old[:,:,3]==0,:3]=0
    return detail


def build_mask(art,sx,sy):
    r,g,b,alpha=art.astype(np.float32).transpose(2,0,1)
    # Keep the existing sheer pieces, gems, fixed stars, dark outlines
    # and every gold edge outside the tint coverage.
    side=np.abs(sx-400)
    blue=ramp(b-r,6,28)*ramp(b-g,7,22)
    light=ramp(r,19,44)*(1-ramp(r,130,168))
    bodice=(sy>247)&(sy<392)&(side<115)
    sleeve_gap=112+np.clip(sy-392,0,395)*.66
    skirt=(sy>=384)&(sy<735)&(side<sleeve_gap)
    ribbon=((sy<185)&(side<86)) | ((sy>341)&(sy<491)&(sx>434)&(sx<542))
    neck=(sy<45)&(side<67)
    material=(bodice|skirt|ribbon|neck)
    jewel=(np.square((sx-401)/17)+np.square((sy-73)/24)<1.15)|(
        np.square((sx-477)/16)+np.square((sy-380)/23)<1.15)
    gold=(r-b>10)&(r-g>3)&(r>88)
    blocked=maximum_filter(gold|jewel,size=3)
    support=material & ~blocked & (alpha>=235)
    fade=np.where(skirt,1-ramp(sy,656,735),1)
    amount=gaussian_filter((support*blue*light*fade).astype(np.float32),.55)*support
    return np.rint(255*amount).astype(np.uint8)


def main():
    layers, sources, output = map(Path,argv[1:4])
    output.mkdir(parents=True,exist_ok=False)
    original=load(layers/'dress_01_art.png')
    generated=load(sources/'d01-front-imagegen.png')
    front,sx,sy=registered_front(original,generated)
    Image.fromarray(front).save(output/'dress_01_art.png')
    Image.fromarray(build_mask(front,sx,sy)).save(output/'dress_01_art_tintmask.png')
    rear_path=sources/'d01-rear-imagegen.png'
    if rear_path.exists():
        old_rear=load(layers/'dress_01_rear.png')
        rear=load(rear_path)
        # Ignore faint detached background noise when locating the train.
        bbox=rear.getchannel('A').point(lambda p:255 if p>96 else 0).getbbox()
        rear=rear.crop(bbox).resize(old_rear.size,Image.Resampling.LANCZOS)
        Image.fromarray(blend_on_alpha(old_rear,np.asarray(rear,dtype=np.float32))).save(output/'dress_01_rear.png')


if __name__=='__main__':
    main()
