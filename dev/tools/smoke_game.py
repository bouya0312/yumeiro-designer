"""Exercise the game controls and the PNG export on a staged preview."""
import argparse
import os
from pathlib import Path

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from review import SIZE, serve


def test_preview(page, url):
    page.goto(url)
    page.wait_for_function("!document.querySelector('#gate').disabled", timeout=20_000)
    expect(page.locator('header')).to_contain_text('開発検証版')
    art = page.locator('#art')

    def pixels():
        return art.evaluate('canvas => canvas.toDataURL("image/png")')

    page.locator('#coordinateSets button').nth(1).click()
    original = pixels()
    page.locator('#colors button[aria-label="色 #7184dd"]').click()
    colored = pixels()
    assert colored != original, 'changing the top color should change the composite'
    page.get_by_role('button', name='チェック', exact=True).click()
    patterned = pixels()
    assert patterned != colored, 'changing the top pattern should change the composite'

    page.locator('#parts button').nth(1).click()
    page.locator('#colors button[aria-label="色 #f7f7f7"]').click()
    assert pixels() != patterned, 'changing the skirt color should change the composite'
    page.get_by_role('button', name='しま', exact=True).click()
    saved = pixels()
    saved_state = page.evaluate('state')
    page.locator('#save').click()
    assert page.evaluate("localStorage.getItem('mira-v120')") is None
    page.locator('#reset').click()
    assert pixels() != saved, 'reset should restore the default outfit'
    page.locator('#restore').click()
    assert pixels() == saved, 'restore should reproduce the saved outfit and styling'
    page.reload()
    page.wait_for_function("!document.querySelector('#gate').disabled", timeout=20_000)
    reloaded_state = page.evaluate('state')
    assert reloaded_state == saved_state, (saved_state, reloaded_state)
    assert pixels() == saved, 'the saved outfit should survive a reload'

    page.locator('#export').click()
    expect(page.locator('#exportImage')).to_be_visible(timeout=25_000)
    with page.expect_download() as info:
        page.locator('#exportDownload').click()
    with Image.open(info.value.path()) as image:
        assert image.format == 'PNG' and image.size == SIZE and image.mode == 'RGBA'
        assert image.getchannel('A').getextrema() == (0, 255)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('preview', type=Path, help='staged preview directory')
    args = parser.parse_args()
    with serve(args.preview.parent) as url, sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'))
        page = browser.new_page(viewport={'width': 1280, 'height': 900})
        test_preview(page, f'{url}/{args.preview.name}/')
    print('Preview path, palette and pattern changes, save/restore, and transparent PNG export passed.')


if __name__ == '__main__':
    main()
