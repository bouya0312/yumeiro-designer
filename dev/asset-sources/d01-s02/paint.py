"""Paint the D01 / S02 fitting master in the fixed 600×1200 guide coordinates.

Inkscape rasterizes the master at 2×. Only the front blue cloth is tintable.
Run with a new output directory to keep the original export intact.
"""
from html import escape
from math import cos, pi, sin
from pathlib import Path
from random import Random
from subprocess import run
from sys import argv
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops

SIZE = (1200, 2400)
NAVY = '#332d61'
EDGE = '#443662'
GOLD = '#c19a69'
LIGHT = '#fce8b3'
GRADIENTS = {
    'bodice': ('x', '#242946 #3b4787 #6678b4 #374782 #272849'),
    'skirt': ('y', '#252b57 #465899 #5368b0 #7d8ac4 #afb1e5'),
    'fold': ('x', '#2f3266 #697fca #afbbf1 #5e71b8 #444a8a'),
    'shade': ('x', '#1c204e #323670 #5b63a3'),
    'ribbon': ('y', '#7889c9 #3f4e8e #252950 #45568e'),
    'glass': ('y', '#eef0ff #c2c8f5 #9b9bd9 #d4cef6 #e4dcf9'),
    'ruffle': ('x', '#8e94d0 #d6d5f7 #eee8ff #abb5ea #8f95cc'),
    'trail': ('y', '#555386 #8788c8 #c2c5f4 #d5cdf4'),
    'gold': ('y', '#fff5ce #c79854 #fbe4a1 #ac773e'),
    'gem': ('y', '#e8faff #7eb4ee #4265ac #303475'),
    'shoe': ('y', '#4a4f8f #748aca #334275 #202541'),
}


def gradient(name, axis, stops):
    x, y = ('100%', '0%') if axis == 'x' else ('0%', '100%')
    colors = stops.split()
    values = ''.join(f'<stop offset="{i/(len(colors)-1)}" stop-color="{c}"/>' for i,c in enumerate(colors))
    return f'<linearGradient id="{name}" x2="{x}" y2="{y}">{values}</linearGradient>'

CHIFFON_TIER = """
<linearGradient id="tier" x2="0" y2="1">
  <stop offset="0" stop-color="#acb7f4" stop-opacity="0"/>
  <stop offset=".34" stop-color="#bbc7fc" stop-opacity="0"/>
  <stop offset=".52" stop-color="#b1baf1" stop-opacity=".33"/>
  <stop offset=".84" stop-color="#e3ddfc" stop-opacity=".8"/>
  <stop offset="1" stop-color="#d5cbf2" stop-opacity=".91"/>
</linearGradient>
<linearGradient id="tier-protection" x2="0" y2="1">
  <stop offset="0" stop-color="black" stop-opacity="0"/>
  <stop offset=".32" stop-color="black" stop-opacity="0"/>
  <stop offset=".55" stop-color="black"/>
  <stop offset="1" stop-color="black"/>
</linearGradient>
"""


class Painting:
    def __init__(self):
        self.art = []
        self.mask = []
        self.clips = []

    def add(self, tag, fill, *, tint=False, stroke=None, width=1, opacity=1, mask_fill=None, **attrs):
        def element(f, s, strength):
            values = dict(attrs, fill=f, opacity=strength)
            if s:
                values.update(stroke=s, **{'stroke-width': width, 'stroke-linejoin': 'round',
                                          'stroke-linecap': 'round'})
            return '<'+tag+' '+ ' '.join(f'{k}="{escape(str(v), quote=True)}"' for k,v in values.items())+'/>'
        self.art.append(element(fill, stroke, opacity))
        target = mask_fill or ('white' if tint else 'none' if fill == 'none' else 'black')
        self.mask.append(element(target, 'black' if stroke else None, opacity if tint else 1))

    def path(self, d, fill='none', **style):
        self.add('path', fill, d=d, **style)

    def ellipse(self, x, y, rx, ry, fill, **style):
        self.add('ellipse', fill, cx=x, cy=y, rx=rx, ry=ry, **style)

    def begin(self, **attrs):
        opening = '<g '+ ' '.join(f'{k}="{escape(str(v), quote=True)}"' for k,v in attrs.items())+'>'
        self.art.append(opening)
        self.mask.append(opening)

    def end(self):
        self.art.append('</g>')
        self.mask.append('</g>')

    def clip(self, name, d):
        self.clips.append(f'<clipPath id="{name}"><path d="{d}"/></clipPath>')
        self.begin(**{'clip-path': f'url(#{name})'})

    def svg(self, mask=False):
        defs = ''.join(gradient(name, *config) for name,config in GRADIENTS.items())+CHIFFON_TIER+''.join(self.clips)
        shapes = ''.join(self.mask if mask else self.art)
        background = '<rect width="600" height="1200" fill="black"/>' if mask else ''
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="2400" viewBox="0 0 600 1200"><defs>{defs}</defs>{background}{shapes}</svg>'


def star(p, x,y,r, fill=LIGHT, outline=None):
    points=[]
    for i in range(8):
        angle=i*pi/4-pi/2
        d=r if i%2==0 else r*.24
        points.append(f'{x+cos(angle)*d:.2f},{y+sin(angle)*d:.2f}')
    p.add('polygon',fill,points=' '.join(points),stroke=outline,width=.6)


def beads(p, d, opacity=1):
    p.path(d,stroke=GOLD,width=2,opacity=opacity,**{'stroke-dasharray':'1 4'})
    p.path(d,stroke=LIGHT,width=.75,opacity=opacity,**{'stroke-dasharray':'1 4'})


def bow(p, x,y, scale):
    p.begin(transform=f'translate({x} {y}) scale({scale})')
    for path in (
        'M-5 4 Q-15 33 -34 58 L-13 52 -6 64 5 11 Z',
        'M5 4 Q15 31 24 55 L38 60 30 45 13 0 Z',
        'M-3 -4 Q-22 -23 -44 -17 Q-53 -8 -39 14 Q-23 20 -1 6 Z',
        'M3 -4 Q24 -25 45 -14 Q50 -3 40 17 Q24 16 2 5 Z',
    ):
        p.path(path,'url(#ribbon)',stroke=EDGE,width=1.8,tint=True)
        p.path(path,stroke=GOLD,width=.85)
    p.path('M-39 -10 Q-19 -10 -4 -3 M-35 9 Q-15 0 -3 1 M5 1 Q18 -11 39 -10 M5 5 Q22 6 38 12',
           stroke='#b1b9e5',width=1.4,opacity=.68)
    p.ellipse(0,0,9.5,13,'url(#gold)',stroke=EDGE,width=1)
    p.ellipse(0,0,6.7,9.5,'url(#gem)',stroke=LIGHT,width=.8)
    p.ellipse(-2.1,-3.8,1.8,3.4,'#ebfcff',opacity=.84)
    p.end()


def chiffon_flare(p, d, opacity=.65):
    p.path(d,'url(#glass)',stroke='#a597c7',width=1.15,opacity=opacity)


def sparkles(p, path, name, x_range, y_range, density, seed, opacity=1):
    p.clip(name,path)
    rng=Random(seed)
    for _ in range(density):
        x=rng.uniform(*x_range)
        y=rng.uniform(*y_range)
        r=rng.uniform(.6,2.5)
        if rng.random() < .24:
            star(p,x,y,r*1.7)
        else:
            p.ellipse(x,y,r*.52,r*.52,LIGHT,opacity=opacity*rng.uniform(.35,.85))
    p.end()


def rear():
    p=Painting()
    hem='M241 427 Q198 505 174 577 C150 645 108 727 93 783 Q80 807 128 814 Q165 810 147 848 Q137 867 181 879 Q206 878 188 907 Q188 937 237 944 Q247 965 249 997 Q265 1021 288 1029 Q315 1024 340 1011 Q351 1000 359 944 Q383 948 407 930 Q431 910 412 882 Q456 879 450 855 Q434 817 479 812 Q515 798 501 773 C467 680 426 605 400 531 Q378 465 355 427 Z'
    p.path(hem,'url(#trail)',opacity=.85,stroke='#74639a',width=1.7)
    p.clip('trailing-folds',hem)
    for i in range(9):
        top=248+13*i
        low=103+i*48
        d=f'M{top} 450 Q{low+65} 659 {low} 1002 Q{low+22} 1020 {low+39} 995 Q{low+58} 783 {top+7} 468 Z'
        p.path(d,'url(#glass)' if i%2 else '#686bb8',opacity=.22+.16*(i%2))
    p.path('M111 798 C191 772 155 881 239 864 Q269 882 279 930 Q307 965 329 921 Q350 860 388 868 Q462 847 479 786',
           stroke='#f7def8',width=2,opacity=.73)
    p.end()
    sparkles(p,hem,'rear-stars',(90,510),(638,1022),125,98,.8)
    p.path(hem,stroke=GOLD,width=1.05,opacity=.76)
    return p


def front():
    p=Painting()
    skirt='M244 421 Q183 514 144 611 L101 691 Q108 709 141 703 Q156 698 158 720 Q180 741 214 721 Q231 709 235 697 Q250 699 268 678 Q277 647 302 648 Q327 648 338 676 Q363 698 380 695 Q384 721 410 726 Q447 741 453 720 Q460 700 475 705 Q502 710 500 692 Q456 617 426 556 Q393 484 356 421 Z'
    p.path(skirt,'url(#skirt)',tint=True,stroke=EDGE,width=2)
    p.clip('main-folds',skirt)
    for i in range(11):
        pivot=246+i*10.9
        low=102+i*39.1
        d=f'M{pivot} 427 C{pivot-4} 485 {low+23} 621 {low} 732 Q{low+15} 726 {low+30} 736 Q{low+32} 628 {pivot+7} 437 Z'
        p.path(d,'url(#fold)' if i%2==0 else 'url(#shade)',opacity=.58 if i%2==0 else .35,tint=True)
        p.path(f'M{pivot+4} 448 Q{(pivot+low)/2+9} 593 {low+13} 711',stroke='#bec6f3',width=1.4,opacity=.19)
    p.end()
    sparkles(p,skirt,'cloth-stars',(100,500),(447,737),250,31)
    for x,y,r in [(207,565,7),(247,512,6),(173,645,6),(284,629,7),(348,562,7),(421,624,7),(393,674,6),(221,684,5)]:
        star(p,x,y,r,'url(#gold)',LIGHT)

    # Chiffon overlays sit on top of the blue cloth and keep their original color.
    tier='M243 473 Q217 546 179 601 Q136 666 116 687 Q123 704 145 691 Q168 675 174 698 Q194 713 222 687 Q246 664 260 666 Q276 662 274 648 Q272 630 302 628 Q331 630 329 648 Q326 665 350 672 Q369 675 381 690 Q410 714 428 702 Q432 679 455 691 Q472 704 484 689 Q441 631 414 572 Q378 498 355 473 Q378 538 377 569 Q362 581 345 569 Q330 553 308 554 Q279 556 268 575 Q247 583 229 573 Q218 565 216 580 Q226 528 243 473 Z'
    p.path(tier,'url(#tier)',mask_fill='url(#tier-protection)')
    p.path('M116 687 Q123 704 145 691 Q168 675 174 698 Q194 713 222 687 Q246 664 260 666 Q276 662 274 648 Q272 630 302 628 Q331 630 329 648 Q326 665 350 672 Q369 675 381 690 Q410 714 428 702 Q432 679 455 691 Q472 704 484 689',
           stroke=GOLD,width=1.25)
    sparkles(p,tier,'front-chiffon-stars',(115,483),(542,712),85,72)
    p.path(skirt,stroke='url(#gold)',width=1.35,opacity=.88)
    bodice='M254 264 Q240 292 230 321 Q223 344 231 367 L243 423 Q258 439 301 436 Q342 437 358 422 L371 366 Q377 343 367 317 Q356 291 348 264 L338 263 Q330 301 300 306 Q272 300 264 263 Z'
    p.path(bodice,'url(#bodice)',stroke=EDGE,width=2,tint=True)
    for transform in ('translate(0 0)','translate(600 0) scale(-1 1)'):
        p.begin(transform=transform)
        p.path('M246 265 Q249 260 258 261 Q253 279 250 293 L240 295 Q245 283 246 265 Z',
               'url(#bodice)',stroke=EDGE,width=1.4,tint=True)
        p.path('M249 266 Q248 280 244 290',stroke=GOLD,width=.8)
        p.end()
    p.path('M250 313 Q258 357 263 423 M350 309 Q341 357 338 423',stroke=GOLD,width=1.45)
    p.path('M280 317 Q274 354 277 412 M322 317 Q328 354 325 412',stroke='#a2b4e7',width=1.9,opacity=.38)
    for x,y,r in [(301,370,4.6),(278,394,2.8),(324,400,3.2),(269,353,2.3),(329,356,2.3)]:
        star(p,x,y,r)

    for mirror in (False,True):
        if mirror:
            p.begin(transform='translate(600 0) scale(-1 1)')
        sleeve='M221 294 Q207 307 199 327 Q186 370 166 404 Q140 443 120 478 Q105 502 134 519 Q140 528 151 528 Q170 525 184 508 Q212 468 217 429 Q226 401 236 373 Q247 344 236 320 Z'
        chiffon_flare(p,sleeve,.56)
        for d,w,op in (
            ('M214 320 C203 366 195 396 173 436 S138 492 146 513',2.2,.76),
            ('M220 322 Q218 387 192 449 Q172 485 158 506',6,.27),
            ('M233 323 Q242 357 213 430 Q203 458 174 502',1.5,.65),
            ('M199 360 Q193 418 167 454 Q143 491 143 508',3.6,.38),
        ):
            p.path(d,stroke='#f0e9ff',width=w,opacity=op)
        cuff='M127 505 Q143 514 159 519 L161 533 Q153 527 151 537 Q145 532 141 540 Q138 532 130 532 Q133 524 121 520 Q128 516 127 505 Z'
        chiffon_flare(p,cuff,.78)
        p.path('M126 509 Q136 521 159 523',stroke='#926fae',width=2)
        p.path('M130 512 Q141 521 157 525',stroke=LIGHT,width=.7)
        for x,y in [(170,450),(197,390),(211,342),(144,491),(182,476),(194,437)]:
            star(p,x,y,2.4,'#fff4df')
        if mirror:
            p.end()

    cape='M279 253 Q250 270 228 291 Q217 297 197 317 Q196 323 205 326 Q212 326 213 332 Q219 337 228 331 Q233 345 246 341 Q255 347 264 343 Q272 355 288 349 Q297 355 308 350 Q322 354 332 346 Q347 349 358 339 Q369 344 374 334 Q385 340 394 330 Q403 332 404 325 Q391 311 376 299 Q346 278 322 252 Z'
    chiffon_flare(p,cape,.79)
    for x,y in [(205,323),(224,329),(241,339),(261,341),(281,347),(300,350),(324,349),(344,343),(370,335),(392,328)]:
        p.path(f'M300 255 Q{(x+300)/2} 296 {x} {y}',stroke='#fff1fc',width=1.4,opacity=.63)
    p.path('M203 321 Q238 337 268 341 Q304 357 339 341 Q363 339 397 325',
           stroke=LIGHT,width=.8,opacity=.75)
    p.path('M275 240 Q282 236 299 243 Q315 236 324 239 L325 267 Q312 278 300 273 Q284 275 275 265 Z',
           'url(#ribbon)',tint=True,stroke=EDGE,width=1.6)
    p.path('M276 242 Q288 251 299 248 Q311 249 323 242 M277 263 Q292 272 320 263',
           stroke=GOLD,width=1.15)
    bow(p,300,268,.83)

    belt='M244 415 Q293 425 356 413 L361 434 Q301 448 240 434 Z'
    p.path(belt,'url(#ribbon)',tint=True,stroke=EDGE,width=1.45)
    p.path('M244 416 Q296 426 356 413 M241 432 Q287 446 360 432',stroke=GOLD,width=1.15)
    for x,y in [(252,426),(271,429),(290,430),(307,429),(346,426)]:
        star(p,x,y,2.8)
    # Small stars, crescent and bead chains remain fixed in the tint mask.
    beads(p,'M337 428 Q302 489 221 504')
    beads(p,'M338 432 Q335 469 335 492')
    beads(p,'M341 432 Q371 497 385 553')
    star(p,335,502,9,'url(#gold)',GOLD)
    p.path('M387 548 C372 561 380 578 393 578 Q406 578 411 568 Q400 574 392 565 Q384 559 387 548 Z',
           'url(#gold)',stroke='#a17141',width=1)
    p.path('M386 553 Q380 567 390 574',stroke=LIGHT,width=1.15)
    bow(p,340,431,.72)
    return p


def shoe(right=False):
    p=Painting()
    if right:
        p.begin(transform='translate(600 0) scale(-1 1)')
    sole='M241 1129 Q238 1140 233 1147 Q229 1157 238 1164 Q249 1173 272 1171 Q290 1170 291 1160 Q292 1153 284 1140 Q282 1124 279 1120 L270 1125 Q270 1138 261 1142 Q245 1146 242 1139 Z'
    p.path(sole,'url(#shoe)',tint=True,stroke=EDGE,width=1.75)
    p.path('M233 1154 Q240 1170 266 1168 Q283 1169 291 1159',stroke='url(#gold)',width=2.4)
    p.path('M236 1150 Q248 1143 274 1147 Q283 1149 284 1155',stroke='#adbeef',width=2,opacity=.74)
    for strap in (
        'M243 1073 L250 1074 Q258 1099 280 1127 L275 1133 Q252 1111 243 1073 Z',
        'M274 1074 L281 1073 Q265 1111 242 1135 L238 1129 Q261 1101 274 1074 Z',
        'M241 1062 Q255 1068 280 1061 L282 1073 Q263 1081 241 1075 Z',
    ):
        p.path(strap,'url(#ribbon)',tint=True,stroke=EDGE,width=1.2)
    p.path('M243 1065 Q263 1072 279 1065',stroke=LIGHT,width=1.1)
    p.path('M241 1064 L248 1066 248 1077 241 1076 Z',stroke='url(#gold)',width=1.7)
    beads(p,'M242 1077 Q239 1089 236 1096')
    star(p,235,1101,5.2,'url(#gold)',GOLD)
    p.add('polygon','url(#gold)',points='262,1135 266,1143 275,1144 269,1150 270,1158 262,1154 253,1158 255,1149 249,1143 258,1142',stroke=GOLD)
    p.add('polygon','url(#gem)',points='262,1140 268,1146 262,1153 256,1147',stroke=LIGHT,width=.8)
    p.ellipse(260,1145,1.2,1.7,'#eaf6ff')
    if right:
        p.end()
    return p


def render(painting, name, output, work, tintable):
    path=work/f'{name}.svg'
    png=work/f'{name}.png'
    path.write_text(painting.svg())
    run(['inkscape',str(path),f'--export-filename={png}'],check=True,capture_output=True)
    with Image.open(png) as image:
        art=image.convert('RGBA')
    bounds=art.getbbox()
    art.crop(bounds).save(output/f'{name}.png')
    if tintable:
        path.write_text(painting.svg(mask=True))
        run(['inkscape',str(path),f'--export-filename={png}'],check=True,capture_output=True)
        with Image.open(png) as image:
            mask=image.convert('L').crop(bounds)
        mask=ImageChops.multiply(mask,art.crop(bounds).getchannel('A').point(lambda a:255 if a else 0))
        mask.save(output/f'{name}_tintmask.png')
    print(name, bounds[:2])


def main():
    output=Path(argv[1]).resolve()
    output.mkdir(parents=True,exist_ok=False)
    with TemporaryDirectory() as temp:
        for painting,name,tintable in ((rear(),'dress_01_rear',False),(front(),'dress_01_art',True),
                                      (shoe(),'shoes_02_left',True),(shoe(True),'shoes_02_right',True)):
            render(painting,name,output,Path(temp),tintable)


if __name__=='__main__':
    main()
