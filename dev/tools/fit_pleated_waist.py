"""Prepare a B5 waist candidate from the approved native B4 artwork and mask."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

B4_SIZE = (640, 485)


def fit(art, mask, edge_row, scale, center):
    """Narrow the top edge and return smoothly to identity above the pleats."""
    rgba = np.asarray(art, dtype=np.float32)
    alpha = rgba[:edge_row, :, 3:4] / 255
    source = np.concatenate((rgba[:edge_row, :, :3] * alpha, alpha,
                             np.asarray(mask)[:edge_row, :, None]), axis=2)
    y = np.arange(edge_row)[:, None]
    t = y / edge_row
    width = scale + (1 - scale) * (t * t * (3 - 2 * t))
    x = center + (np.arange(art.width) - center) / width
    bounded = (x >= 0) & (x <= art.width - 1)
    lower = np.floor(x).astype(int)
    fraction = (x - lower)[..., None]
    values = source[y, lower.clip(0, art.width - 1)] * (1 - fraction)
    values += source[y, (lower + 1).clip(0, art.width - 1)] * fraction
    values[~bounded] = 0
    opacity = values[:, :, 3:4]
    rgb = np.divide(values[:, :, :3], opacity, out=np.zeros_like(values[:, :, :3]),
                    where=opacity > 0)
    result = np.array(art)
    result[:edge_row] = np.rint(np.concatenate((rgb, opacity * 255), axis=2)).clip(0, 255)
    tint = np.array(mask)
    tint[:edge_row] = np.rint(values[:, :, 4]).clip(0, 255)
    tint[result[:, :, 3] == 0] = 0
    return Image.fromarray(result), Image.fromarray(tint)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original', type=Path)
    parser.add_argument('mask', type=Path)
    parser.add_argument('output', type=Path, help='new directory for the trial artwork and mask')
    parser.add_argument('--taper-end', type=int, required=True, help='first unchanged B4 row, above pleats')
    parser.add_argument('--width-scale', type=float, required=True, help='fractional width at the top edge')
    parser.add_argument('--center-x', type=float, required=True, help='waist center in the original B4')
    args = parser.parse_args()
    if not 1 < args.taper_end < B4_SIZE[1] or not 0.75 <= args.width_scale < 1:
        parser.error('choose a taper end inside B4 and a width scale from 0.75 to below 1')
    if not 0 <= args.center_x < B4_SIZE[0]:
        parser.error('center must be within the original width')
    with Image.open(args.original) as source, Image.open(args.mask) as tint:
        for image in (source, tint):
            if image.format != 'PNG' or image.size != B4_SIZE or image.n_frames != 1:
                parser.error('B4 artwork and mask must be single 640×485 PNGs')
        art = source.convert('RGBA')
        tint_rgb = np.asarray(tint.convert('RGBA'))
        coverage = np.where(tint_rgb[:, :, 3] > 0, tint_rgb[:, :, 0], 0)
        alpha = np.asarray(art.getchannel('A'))
        if not np.any(alpha == 0) or not np.any(alpha) or not np.any(coverage):
            parser.error('expected transparent artwork and a non-empty mask')
        if np.any((coverage > 0) & (alpha == 0)):
            parser.error('B4 mask extends outside the artwork')
        revised_art, revised_mask = fit(
            art, Image.fromarray(coverage),
            args.taper_end, args.width_scale, args.center_x,
        )
    args.output.mkdir(parents=True, exist_ok=False)
    revised_art.save(args.output / 'b5-art.png')
    revised_mask.save(args.output / 'b5-tintmask.png')


if __name__ == '__main__':
    main()
