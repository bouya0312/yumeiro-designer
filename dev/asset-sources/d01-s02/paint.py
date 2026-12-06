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

FINISH_FILTERS = """
<filter id="silk-soft" x="-.5" y="-.3" width="2" height="1.6" color-interpolation-filters="sRGB">
  <feGaussianBlur stdDeviation="2.1"/>
</filter>
<filter id="silk-glow" x="-.5" y="-.3" width="2" height="1.6" color-interpolation-filters="sRGB">
  <feGaussianBlur stdDeviation="5"/>
</filter>
"""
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
    def __init__(self, finished=False):
        self.finished = finished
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

    def brush(self, d, color, opacity, *, width=None, soft=None):
        """Add painted light or shadow without redefining garment materials."""
        if not self.finished:
            return
        attrs = {'d': d, 'opacity': opacity, 'fill': 'none' if width else color}
        if width:
            attrs.update(stroke=color, **{'stroke-width': width, 'stroke-linecap': 'round'})
        if soft:
            attrs['filter'] = f'url(#silk-{soft})'
        self.art.append('<path '+ ' '.join(f'{k}="{escape(str(v), quote=True)}"' for k,v in attrs.items())+'/>')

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
        defs = ''.join(gradient(name, *config) for name,config in GRADIENTS.items())+CHIFFON_TIER+FINISH_FILTERS+''.join(self.clips)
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
    p.brush('M-39 -9 Q-31 -16 -11 -8 Q-25 -9 -14 -4 Q-32 -6 -39 -9 Z',
            '#b4c6f0',.76,soft='soft')
    p.brush('M13 -7 Q27 -16 39 -9 Q25 -8 17 -3 Z','#b3c8f6',.72,soft='soft')
    p.brush('M-12 21 Q-14 34 -26 48 M14 25 Q17 34 25 44','#b1c3ee',.64,width=2,soft='soft')
    p.brush('M-6 2 L0 -10 6 2 0 9 Z','#8dc9ff',.69)
    p.brush('M-5 1 L0 8 6 1 3 7 -1 9 Z','#ddf2ff',.91)
    p.brush('M-7 -6 Q-4 -11 0 -11 M3 10 Q6 8 7 4','#fff3ce',.97,width=.7)
    p.brush('M-3 -5 L-1 -7','#fff',.95,width=.9)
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


def rear(finished=False):
    p=Painting(finished)
    hem='M241 427 Q198 505 174 577 C150 645 108 727 93 783 Q80 807 128 814 Q165 810 147 848 Q137 867 181 879 Q206 878 188 907 Q188 937 237 944 Q247 965 249 997 Q265 1021 288 1029 Q315 1024 340 1011 Q351 1000 359 944 Q383 948 407 930 Q431 910 412 882 Q456 879 450 855 Q434 817 479 812 Q515 798 501 773 C467 680 426 605 400 531 Q378 465 355 427 Z'
    p.path(hem,'url(#trail)',opacity=.85,stroke='#74639a',width=1.7)
    p.clip('trailing-folds',hem)
    for i in range(9):
        top=248+13*i
        low=103+i*48
        d=f'M{top} 450 Q{low+65} 659 {low} 1002 Q{low+22} 1020 {low+39} 995 Q{low+58} 783 {top+7} 468 Z'
        p.path(d,'url(#glass)' if i%2 else '#686bb8',opacity=.22+.16*(i%2))
    for d, color, strength in (
        ('M226 518 C194 660 146 747 128 803 Q157 803 168 819 C164 773 210 714 237 600 Z','#fff0ff',.42),
        ('M269 522 C233 704 248 875 272 992 Q283 1006 292 1016 C272 913 279 713 283 603 Z','#f8eaff',.48),
        ('M313 552 C347 689 327 856 314 1011 L330 1003 C374 861 369 712 324 553 Z','#6256a3',.41),
        ('M358 548 C392 704 443 790 453 845 Q433 824 418 835 C388 743 364 670 347 552 Z','#f8ebff',.51),
    ):
        p.brush(d,color,strength,soft='glow')
    p.brush('M94 788 Q121 766 162 792 T214 808 M403 795 Q444 776 485 792',
            '#eff0ff',.64,width=3,soft='soft')
    p.path('M111 798 C191 772 155 881 239 864 Q269 882 279 930 Q307 965 329 921 Q350 860 388 868 Q462 847 479 786',
           stroke='#f7def8',width=2,opacity=.73)
    p.end()
    sparkles(p,hem,'rear-stars',(90,510),(638,1022),125,98,.8)
    p.path(hem,stroke=GOLD,width=1.05,opacity=.76)
    return p


def front(finished=False):
    p=Painting(finished)
    skirt='M244 421 Q183 514 144 611 L101 691 Q108 709 141 703 Q156 698 158 720 Q180 741 214 721 Q231 709 235 697 Q250 699 268 678 Q277 647 302 648 Q327 648 338 676 Q363 698 380 695 Q384 721 410 726 Q447 741 453 720 Q460 700 475 705 Q502 710 500 692 Q456 617 426 556 Q393 484 356 421 Z'
    p.path(skirt,'url(#skirt)',tint=True,stroke=EDGE,width=2)
    p.clip('main-folds',skirt)
    for i in range(11):
        pivot=246+i*10.9
        low=102+i*39.1
        d=f'M{pivot} 427 C{pivot-4} 485 {low+23} 621 {low} 732 Q{low+15} 726 {low+30} 736 Q{low+32} 628 {pivot+7} 437 Z'
        p.path(d,'url(#fold)' if i%2==0 else 'url(#shade)',opacity=.58 if i%2==0 else .35,tint=True)
        p.path(f'M{pivot+4} 448 Q{(pivot+low)/2+9} 593 {low+13} 711',stroke='#bec6f3',width=1.4,opacity=.19)
    for d, color, strength in (
        ('M252 442 C239 497 209 553 172 624 Q154 659 136 687 C154 659 184 645 209 607 C233 559 247 515 252 442 Z','#a1bef2',.59),
        ('M271 434 C267 521 210 655 199 720 C226 689 245 621 258 559 Q273 501 271 434 Z','#272853',.72),
        ('M287 438 C279 523 263 601 245 684 Q259 663 270 635 Q288 565 287 438 Z','#a0b8ee',.62),
        ('M301 440 C293 508 296 587 298 642 Q312 642 317 650 C308 566 307 490 301 440 Z','#28305f',.65),
        ('M314 443 C323 538 338 600 372 678 C357 626 347 558 314 443 Z','#b0c1f1',.64),
        ('M334 440 C368 549 401 649 437 714 C426 669 392 593 334 440 Z','#292953',.62),
        ('M350 445 C388 540 430 626 474 683 C448 634 419 565 350 445 Z','#9db3ee',.51),
    ):
        p.brush(d,color,strength,soft='glow')
    for d in (
        'M244 489 Q222 557 188 604 T140 687',
        'M279 489 Q273 555 258 612 T244 673',
        'M321 474 Q333 559 350 610 T367 663',
        'M362 485 Q396 568 430 623 T466 676',
    ):
        p.brush(d,'#e0edff',.31,width=2.3,soft='soft')
    # Creases start at the gathered waist and fade as the fabric opens.
    for d in (
        'M255 432 Q247 450 237 468 Q246 445 246 435 Z',
        'M277 432 Q274 463 263 491 Q268 462 268 432 Z',
        'M295 433 Q298 461 290 488 Q291 459 286 432 Z',
        'M318 433 Q331 458 332 482 Q322 457 310 435 Z',
        'M344 430 Q356 448 363 474 Q351 455 336 433 Z',
    ):
        p.brush(d,'#1b1c44',.62,soft='soft')
    for d in (
        'M248 451 Q243 465 237 477',
        'M272 447 Q269 468 265 478',
        'M304 447 Q308 465 309 484',
        'M327 449 Q334 464 338 479',
        'M354 449 Q361 462 369 480',
    ):
        p.brush(d,'#b0c7f5',.57,width=1.2,soft='soft')
    p.end()
    sparkles(p,skirt,'cloth-stars',(100,500),(447,737),250,31)
    for x,y,r in [(207,565,7),(247,512,6),(173,645,6),(284,629,7),(348,562,7),(421,624,7),(393,674,6),(221,684,5)]:
        star(p,x,y,r,'url(#gold)',LIGHT)

    # Chiffon overlays sit on top of the blue cloth and keep their original color.
    tier='M243 473 Q217 546 179 601 Q136 666 116 687 Q123 704 145 691 Q168 675 174 698 Q194 713 222 687 Q246 664 260 666 Q276 662 274 648 Q272 630 302 628 Q331 630 329 648 Q326 665 350 672 Q369 675 381 690 Q410 714 428 702 Q432 679 455 691 Q472 704 484 689 Q441 631 414 572 Q378 498 355 473 Q378 538 377 569 Q362 581 345 569 Q330 553 308 554 Q279 556 268 575 Q247 583 229 573 Q218 565 216 580 Q226 528 243 473 Z'
    p.path(tier,'url(#tier)',mask_fill='url(#tier-protection)')
    p.path('M116 687 Q123 704 145 691 Q168 675 174 698 Q194 713 222 687 Q246 664 260 666 Q276 662 274 648 Q272 630 302 628 Q331 630 329 648 Q326 665 350 672 Q369 675 381 690 Q410 714 428 702 Q432 679 455 691 Q472 704 484 689',
           stroke=GOLD,width=1.25)
    p.clip('chiffon-luster',tier)
    for d in (
        'M213 546 Q194 606 152 663 L140 683 Q180 657 214 592 Z',
        'M251 566 Q241 624 212 681 Q233 660 253 620 L268 584 Z',
        'M317 571 Q319 626 345 660 Q334 608 329 574 Z',
        'M378 552 Q404 625 430 661 L456 690 Q425 639 406 583 Z',
    ):
        p.brush(d,'#fdf3ff',.66,soft='glow')
    p.brush('M133 688 Q158 675 169 689 M203 690 Q229 675 249 661 M281 640 Q301 627 325 640 M353 669 Q372 679 390 692 M446 687 Q464 693 476 690',
            '#fff4da',.79,width=.9)
    p.end()
    sparkles(p,tier,'front-chiffon-stars',(115,483),(542,712),85,72)
    p.path(skirt,stroke='url(#gold)',width=1.35,opacity=.88)
    p.brush('M107 698 Q119 707 141 703 M164 726 Q184 740 213 721 M241 697 Q258 689 267 678 M282 654 Q306 640 325 653 M342 681 Q360 694 376 696 M386 718 Q411 731 438 730 M457 712 Q467 700 475 705 M480 706 Q492 707 497 699',
            '#fff4cb',.92,width=.85)
    bodice='M254 264 Q240 292 230 321 Q223 344 231 367 L243 423 Q258 439 301 436 Q342 437 358 422 L371 366 Q377 343 367 317 Q356 291 348 264 L338 263 Q330 301 300 306 Q272 300 264 263 Z'
    p.path(bodice,'url(#bodice)',stroke=EDGE,width=2,tint=True)
    p.clip('bodice-luster',bodice)
    for d,color,opacity in (
        ('M225 333 Q245 353 256 399 L266 429 240 432 Q235 388 225 366 Z','#262449',.64),
        ('M252 287 Q276 313 278 342 Q268 384 273 420 Q256 387 257 356 Q259 320 252 287 Z','#9ab1e7',.54),
        ('M278 325 Q303 336 322 323 Q332 339 325 358 Q302 365 278 357 Z','#c0cff3',.36),
        ('M301 370 Q309 395 305 427 L325 428 Q324 393 314 371 Z','#8ba9e4',.50),
        ('M337 300 Q354 322 349 355 L339 416 Q351 398 361 357 L369 338 345 301 Z','#211e44',.57),
    ):
        p.brush(d,color,opacity,soft='glow')
    p.brush('M261 344 Q274 353 284 349 M310 349 Q329 354 343 346','#d5e3ff',.53,width=1.6,soft='soft')
    p.end()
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
        p.clip('sleeve-luster-right' if mirror else 'sleeve-luster-left',sleeve)
        for d,color,op in (
            ('M207 322 C198 383 170 454 129 492 Q127 507 140 509 Q148 476 166 462 Q195 432 213 350 Z','#ffeef8',.67),
            ('M227 324 C240 378 219 426 189 458 Q167 490 159 519 Q174 502 194 483 C223 438 243 394 239 340 Z','#8179b8',.56),
            ('M189 416 Q176 448 148 470 Q155 464 146 501 Q159 490 167 475 Q187 449 191 426 Z','#fff3ed',.45),
        ):
            p.brush(d,color,op,soft='glow')
        p.brush('M211 344 Q205 376 190 405 M174 450 Q157 471 150 488 M164 510 Q173 498 179 486',
                '#fff8f8',.79,width=1.9,soft='soft')
        p.end()
        cuff='M127 505 Q143 514 159 519 L161 533 Q153 527 151 537 Q145 532 141 540 Q138 532 130 532 Q133 524 121 520 Q128 516 127 505 Z'
        chiffon_flare(p,cuff,.78)
        p.path('M126 509 Q136 521 159 523',stroke='#926fae',width=2)
        p.path('M130 512 Q141 521 157 525',stroke=LIGHT,width=.7)
        p.brush('M133 515 Q135 522 133 529 M141 519 Q144 527 141 534 M150 521 Q154 526 152 532',
                '#6f649d',.62,width=1.5,soft='soft')
        p.brush('M130 517 Q130 522 127 524 M139 523 Q139 528 136 530 M148 524 Q148 530 145 532',
                '#fff1fa',.83,width=1.0)
        for x,y in [(170,450),(197,390),(211,342),(144,491),(182,476),(194,437)]:
            star(p,x,y,2.4,'#fff4df')
        if mirror:
            p.end()

    cape='M279 253 Q250 270 228 291 Q217 297 197 317 Q196 323 205 326 Q212 326 213 332 Q219 337 228 331 Q233 345 246 341 Q255 347 264 343 Q272 355 288 349 Q297 355 308 350 Q322 354 332 346 Q347 349 358 339 Q369 344 374 334 Q385 340 394 330 Q403 332 404 325 Q391 311 376 299 Q346 278 322 252 Z'
    chiffon_flare(p,cape,.79)
    p.clip('cape-luster',cape)
    for d,color,opacity in (
        ('M276 258 Q246 303 215 327 Q229 333 243 336 Q250 298 276 258 Z','#fff4fc',.82),
        ('M285 267 Q280 301 260 341 L274 346 Q281 302 285 267 Z','#8070b0',.60),
        ('M299 270 Q291 310 287 345 Q294 351 302 346 Q293 316 299 270 Z','#fbebfd',.80),
        ('M315 267 Q327 307 335 348 L350 341 Q337 309 315 267 Z','#fff6fd',.86),
        ('M328 264 Q367 303 389 327 Q385 333 376 333 Q362 297 328 264 Z','#9182be',.53),
    ):
        p.brush(d,color,opacity,soft='soft')
    p.end()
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
    p.brush('M246 421 Q293 433 353 419 Q303 439 248 427 Z','#b4bce4',.58,soft='soft')
    p.brush('M245 416 Q258 419 270 420 M283 421 Q305 422 318 418 M246 433 Q263 438 274 438',
            '#fff0bb',.82,width=.72)
    p.brush('M244 436 Q284 449 315 441','#1c213d',.56,width=2.1,soft='soft')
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


def render(painting, name, output, work, tintable, finished=None):
    path=work/f'{name}.svg'
    png=work/f'{name}.png'

    def raster(svg, mode):
        path.write_text(svg)
        run(['inkscape',str(path),f'--export-filename={png}'],check=True,capture_output=True)
        with Image.open(png) as image:
            return image.convert(mode)

    art=raster(painting.svg(),'RGBA')
    bounds=art.getbbox()
    alpha=art.getchannel('A')
    if finished:
        art=raster(finished.svg(),'RGBA')
        art.putalpha(alpha)
    art.crop(bounds).save(output/f'{name}.png')
    if tintable:
        mask=raster(painting.svg(mask=True),'L').crop(bounds)
        mask=ImageChops.multiply(mask,alpha.crop(bounds).point(lambda a:255 if a else 0))
        mask.save(output/f'{name}_tintmask.png')
    print(name, bounds[:2])


def main():
    output=Path(argv[1]).resolve()
    output.mkdir(parents=True,exist_ok=False)
    with TemporaryDirectory() as temp:
        for factory,name,tintable in ((rear,'dress_01_rear',False),(front,'dress_01_art',True)):
            render(factory(),name,output,Path(temp),tintable,finished=factory(True))
        render(shoe(),'shoes_02_left',output,Path(temp),True)
        render(shoe(True),'shoes_02_right',output,Path(temp),True)


if __name__=='__main__':
    main()
