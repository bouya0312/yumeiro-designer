"""Validate native PNGs and export review frames with the actual game renderer."""
import argparse
import base64
from contextlib import contextmanager
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from itertools import product
import json
import os
from pathlib import Path
from threading import Thread

import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

DEV = Path(__file__).resolve().parents[1]
SIZE = (1200, 2400)
BASE_SHA256 = "484e7b388a23e296de24a4294b191d206ba5cfe7b1435a15549febb3a1f64e27"
BACKGROUNDS = ('#ffffff', '#382c45', '#c9e9f4')


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


@contextmanager
def serve(directory):
    handler = partial(QuietHandler, directory=str(directory))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}'
        finally:
            server.shutdown()
            thread.join()


def load_png(path):
    with Image.open(path) as source:
        if source.format != 'PNG':
            raise ValueError(f'{path.name}: PNG required')
        source.verify()
    with Image.open(path) as source:
        return source.convert('RGBA')


def validate(dev, config):
    errors = []
    layers = dev / 'assets/layers'
    if tuple(config['size']) != SIZE:
        errors.append(f"unexpected canvas size: {config['size']}")
    if config['positions'].get('base.png') != [109, 61]:
        errors.append('fixed base origin changed')
    tintable = {
        name for key, names in config['groups'].items() if key != 'hair'
        for name in config['variants'].get(key, names)
    }
    for name in config['allLayers']:
        try:
            path = layers / name
            art = load_png(path)
            if name == "base.png" and sha256(path.read_bytes()).hexdigest() != BASE_SHA256:
                errors.append("fixed base PNG changed")
            x, y = config['positions'][name]
            if not all(type(v) is int for v in (x, y)) or not (
                0 <= x <= SIZE[0] - art.width and 0 <= y <= SIZE[1] - art.height
            ):
                errors.append(f'{name}: invalid origin or out of canvas {(x, y, *art.size)}')
            alpha = np.asarray(art.getchannel('A'))
            if not np.any(alpha) or not np.any(alpha == 0):
                errors.append(f'{name}: expected visible and transparent pixels')
            if name not in tintable:
                continue
            mask = load_png(layers / f'{Path(name).stem}_tintmask.png')
            if mask.size != art.size:
                errors.append(f'{name}: mask size {mask.size} differs from art {art.size}')
                continue
            rgba = np.asarray(mask)
            # The game reads red from Canvas ImageData. Fully transparent pixels read as zero.
            coverage = np.where(rgba[:, :, 3] > 0, rgba[:, :, 0], 0)
            if not np.any(coverage) or not np.any(coverage == 0):
                errors.append(f'{name}: mask must have covered and excluded pixels')
            outside = np.count_nonzero((coverage > 0) & (alpha == 0))
            if outside:
                errors.append(f'{name}: mask covers {outside} fully transparent artwork pixels')
        except (KeyError, OSError, ValueError) as error:
            errors.append(f'{name}: {error}')
    for thumbnail in config['thumbnails']:
        try:
            load_png(dev / 'assets/thumbnails' / thumbnail)
        except (OSError, ValueError) as error:
            errors.append(f'{thumbnail}: {error}')
    return errors


def review_cases(config):
    # Each registered design and the "off" state, including accessories.
    options = [
        [None, *range(len(config['variants'].get(key, [None])))]
        for key in config['groups']
    ]
    for choices in product(*options):
        design = dict(zip(config['groups'], choices))
        if design.get('dress') is not None and (design.get('top') is not None or design.get('bottom') is not None):
            continue
        label = 'wear-' + '-'.join('off' if v is None else str(v + 1) for v in choices)
        yield label, {
            key: {'visible': value is not None, 'design': value or 0}
            for key, value in design.items()
        }
    for top, bottom, color, pattern in product(
        range(len(config['variants']['top'])), range(len(config['variants']['bottom'])),
        (None, '#f7f7f7', '#7184dd'), range(len(config['patterns'])),
    ):
        label = f'style-{top + 1}-{bottom + 1}-{color or "original"}-{pattern}'.replace('#', '')
        yield label, {
            key: {'design': design, 'color': color, 'pattern': pattern}
            for key, design in [('top', top), ('bottom', bottom)]
        }

    if 'dress' in config['variants']:
        for dress, color, pattern in product(range(len(config['variants']['dress'])), (None, '#f7f7f7', '#7184dd'), range(len(config['patterns']))):
            label = f'dress-{dress + 1}-{color or "original"}-{pattern}'.replace('#', '')
            yield label, {'dress': {'visible': True, 'design': dress, 'color': color, 'pattern': pattern}}


def contact_sheet(frames, path, cell=(180, 360)):
    width, height = cell
    columns = 6
    sheet = Image.new('RGB', (columns * width, ((len(frames) + columns - 1) // columns) * (height + 22)), '#eee')
    labels = ImageDraw.Draw(sheet)
    for index, (frame, background, label) in enumerate(frames):
        column, row = index % columns, index // columns
        x, y = column * width, row * (height + 22)
        art = load_png(frame)
        canvas = Image.new('RGBA', art.size, background)
        canvas.alpha_composite(art)
        sheet.paste(canvas.convert('RGB').resize(cell, Image.Resampling.LANCZOS), (x, y))
        labels.text((x + 4, y + height + 2), label, fill='#29202d')
    sheet.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dev', type=Path, default=DEV, help='directory containing the game index')
    parser.add_argument('--output', type=Path, help='export full-resolution PNGs and contact sheets')
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
    with serve(args.dev) as url, sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'))
        page = browser.new_page()
        page_errors = []
        page.on('pageerror', lambda error: page_errors.append(str(error)))
        page.goto(url, wait_until='load')
        config = page.evaluate('''() => ({
            size: [canvas.width, canvas.height], positions, groups, variants, allLayers, patterns,
            thumbnails: Object.entries(closetLabels).flatMap(([key, labels]) =>
                labels.map((_, index) => key + index + '.png'))
        })''')
        errors = validate(args.dev, config)
        if errors:
            raise SystemExit('\n'.join(errors))
        page.wait_for_function("!document.querySelector('#gate').disabled || document.querySelector('#status').textContent.includes('読み込み失敗')")
        if page.locator('#gate').is_disabled() or page_errors:
            raise SystemExit(f"Game startup failed: {page.locator('#status').inner_text()} {page_errors}")
        print(f"Validated {len(config['allLayers'])} native PNG artwork layers and game startup.")
        if not args.output:
            return
        sheets = {}
        manifest = {}
        for name, patches in review_cases(config):
            data = page.evaluate('''patches => {
                state = fresh();
                for (const [key, patch] of Object.entries(patches)) applyWear(state, key, patch);
                draw();
                return canvas.toDataURL('image/png').split(',')[1];
            }''', patches)
            path = args.output / f'{name}.png'
            path.write_bytes(base64.b64decode(data))
            manifest[path.name] = patches
            if name.startswith('style-'):
                color = name.split('-')[3]
                for background in BACKGROUNDS:
                    sheets.setdefault((color, background), []).append((path, background, name[6:]))
        for (color, background), frames in sheets.items():
            contact_sheet(frames, args.output / f'sheet-{color}-{background[1:]}.png')
        (args.output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        print(f'Rendered {len(manifest)} native-size transparent PNGs and {len(sheets)} contact sheets.')


if __name__ == '__main__':
    main()
