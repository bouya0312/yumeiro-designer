"""Bake the A2 neck blend into the original sailor artwork and its mask."""
import argparse
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

SOURCE_HASHES = {
    'base.png': '484e7b388a23e296de24a4294b191d206ba5cfe7b1435a15549febb3a1f64e27',
    'top_02_art.png': '166a8407b1ceb8c590a710ac4de9dee012f6de75a0b45b682542a504ab7ec4f8',
    'top_02_art_tintmask.png': '297cea7e9da1958c116976dca0dab249f34e90b67a239e5536df0c9e709966ea',
}
ART = 'top_02_art.png'
MASK = 'top_02_art_tintmask.png'
BASE_ORIGIN = (109, 61)
TOP_ORIGIN = (315, 451)
NECK_X = range(243, 329)
NECK_END = 76
FADE_LENGTH = 24


def bake(source, output):
    for name, digest in SOURCE_HASHES.items():
        if sha256((source / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f'{name}: expected the original Ver.0.14.0 input')
    with Image.open(source / ART) as image:
        art = np.array(image.convert('RGBA'))
    with Image.open(source / MASK) as image:
        mask = np.array(image.convert('L'))
    height, width = mask.shape
    x, y = (top - base for top, base in zip(TOP_ORIGIN, BASE_ORIGIN))
    with Image.open(source / 'base.png') as image:
        base = np.asarray(image.convert('RGBA').crop((x, y, x + width, y + height)))

    red, green, blue, alpha = art[:NECK_END].astype(np.int16).transpose(2, 0, 1)
    # Include the original patch's translucent edge while staying within the bounded neck ROI.
    skin = (alpha > 24) & (red > 135) & (red >= green - 5) & (green >= blue - 8)
    eligible = skin & (base[:NECK_END, :, 3] > 220)
    changed = 0
    for column in NECK_X:
        rows = np.flatnonzero(eligible[:, column])
        if not rows.size:
            continue
        start = rows[0]
        for row in range(start, min(start + FADE_LENGTH, NECK_END)):
            if not eligible[row, column]:
                break
            fade = 1 - (row - start) / FADE_LENGTH
            blend = fade * fade * (3 - 2 * fade)
            rgb = art[row, column, :3]
            rgb[:] = np.floor(rgb * (1 - blend) + base[row, column, :3] * blend + 0.5)
            mask[row, column] = 0
            changed += 1
    if not changed:
        raise ValueError('no neck pixels eligible for the A2 blend')
    output.mkdir(parents=True, exist_ok=False)
    Image.fromarray(art).save(output / ART)
    Image.fromarray(mask).save(output / MASK)
    return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='original Ver.0.14.0 layer directory')
    parser.add_argument('output', type=Path, help='new directory for the new PNG files')
    args = parser.parse_args()
    print(f'Baked {bake(args.source, args.output)} neck pixels')


if __name__ == '__main__':
    main()
