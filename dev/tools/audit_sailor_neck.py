"""Compare the recorded A2 prototype against the current game artwork."""
import argparse
from base64 import b64decode
from io import BytesIO
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

from bake_sailor_neck import ART, MASK, NECK_END, NECK_X, TOP_ORIGIN
from review import DEV, SIZE, load_png, serve

BASE = 'assets/layers/base.png'
ART_PATH = f'assets/layers/{ART}'
MASK_PATH = f'assets/layers/{MASK}'
NECK_CROP = (475, 420, 725, 620)
MODES = (('original', None, 0), ('check', '#7184dd', 5))


def approved_prototype(browser, url):
    page = browser.new_page()
    try:
        page.goto(f'{url}/tests/sailor-neck-candidate.html')
        page.wait_for_function('typeof candidate !== "undefined" && candidate !== undefined')
        return page.evaluate('''() => ({
            processed: changed,
            sameArtwork: original.pixels.every((v, i) => v === candidate.pixels[i]),
            sameMask: original.mask.every((v, i) => v === candidate.mask[i])
        })''')
    finally:
        page.close()


def capture_game(browser, url):
    page = browser.new_page()
    frames = {}
    try:
        page.goto(url)
        page.wait_for_function("!document.querySelector('#gate').disabled")
        for bottom in (0, 1):
            for mode, color, pattern in MODES:
                data = page.evaluate('''({bottom, color, pattern}) => {
                    state = fresh();
                    applyWear(state, 'top', {design: 1, color, pattern});
                    applyWear(state, 'bottom', {design: bottom});
                    draw();
                    return canvas.toDataURL('image/png').split(',')[1];
                }''', dict(bottom=bottom, color=color, pattern=pattern))
                with Image.open(BytesIO(b64decode(data))) as image:
                    if image.size != SIZE or image.mode != 'RGBA':
                        raise ValueError('expected a native 1200×2400 RGBA game frame')
                    frames[bottom + 1, mode] = image.copy()
        return frames
    finally:
        page.close()


def check_delta(before, after, bounds):
    a, b = np.asarray(before), np.asarray(after)
    if a.shape != b.shape or not np.array_equal(a[:, :, 3], b[:, :, 3]):
        raise ValueError('dimensions or alpha changed')
    difference = np.any(a[:, :, :3] != b[:, :, :3], axis=2)
    rows, columns = np.nonzero(difference)
    x0, y0, x1, y1 = bounds
    if not rows.size or not (
        x0 <= columns.min() <= columns.max() < x1 and y0 <= rows.min() <= rows.max() < y1
    ):
        raise ValueError('expected a visible change confined to the neck region')
    return difference


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path, help='dev directory from the unchanged release')
    parser.add_argument('output', type=Path, help='new directory for PNGs and the comparison page')
    parser.add_argument('--candidate', type=Path, default=DEV, help='dev directory to compare')
    args = parser.parse_args()
    for name in (BASE, MASK_PATH):
        if (args.baseline / name).read_bytes() != (args.candidate / name).read_bytes():
            raise ValueError(f'{name} changed')
    art_bounds = (NECK_X.start, 0, NECK_X.stop, NECK_END)
    art_delta = check_delta(
        load_png(args.baseline / ART_PATH), load_png(args.candidate / ART_PATH), art_bounds,
    )
    mask = np.asarray(load_png(args.candidate / MASK_PATH))
    if np.any(mask[:, :, 0][art_delta] != 0):
        raise ValueError('changed artwork pixels overlap the tint mask')

    with serve(args.baseline) as old_url, serve(args.candidate) as new_url, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'))
        prototype = approved_prototype(browser, old_url)
        if prototype != {'processed': 0, 'sameArtwork': True, 'sameMask': True}:
            raise ValueError(f'prototype differs from the recorded reproduction: {prototype}')
        original = capture_game(browser, old_url)
        current = capture_game(browser, new_url)

    args.output.mkdir(parents=True, exist_ok=False)
    x, y = TOP_ORIGIN
    game_bounds = (art_bounds[0] + x, y, art_bounds[2] + x, NECK_END + y)
    counts = {}
    rows = []
    for (bottom, mode), before in original.items():
        after = current[bottom, mode]
        name = f'bottom-{bottom}-{mode}'
        if bottom == 2:
            # The second skirt also changes in recovery. Compare A2 above either skirt's origin.
            upper = (0, 0, SIZE[0], 800)
            comparison = (before.crop(upper), after.crop(upper))
        else:
            comparison = (before, after)
        counts[name] = int(check_delta(*comparison, game_bounds).sum())
        sheet = Image.new('RGB', (500, 200), '#382c45')
        links = []
        for index, (version, frame) in enumerate((('before', before), ('after', after))):
            filename = f'{name}-{version}.png'
            frame.save(args.output / filename)
            crop = frame.crop(NECK_CROP)
            sheet.paste(crop, (index * 250, 0), crop)
            label = ('復元時の Ver.0.14.0', '現行の補正 PNG')[index]
            links.append(f'<a href="{filename}">{label}の原寸全身</a>')
        sheet.save(args.output / f'{name}.png')
        pattern = '元色' if mode == 'original' else '青・チェック'
        rows.append(f'<section><h2>スカート {bottom}・{pattern}</h2>'
                    f'<p>左は Ver.0.14.0／右は現行の検証版</p>'
                    f'<img src="{name}.png" alt="首元の原寸比較" width="500" height="200">'
                    f'<p>{"　".join(links)}</p></section>')
    (args.output / 'index.html').write_text(
        '<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" '
        'content="width=device-width,initial-scale=1"><title>セーラー首元の比較</title>'
        '<style>body{font:1rem system-ui;margin:1rem auto;padding:0 1rem;max-width:42rem}'
        'img{max-width:100%;height:auto}section{margin:1.5rem 0}</style>'
        '<h1>セーラー首元の比較</h1><p>当時の A2 比較ページを保存済み素材で再実行すると補正は 0 px。'
        '以下は今回再現できた公開時の素材と、現在の検証素材の比較です。</p>'
        '<p><a href="../">ゲームを開く</a></p>' + ''.join(rows) + '</html>',
        encoding='utf-8',
    )
    report = {'prototype': prototype, 'artwork_changed_pixels': int(art_delta.sum()),
              'game_changed_pixels': counts, 'mask_unchanged': True, 'base_unchanged': True}
    (args.output / 'audit.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
