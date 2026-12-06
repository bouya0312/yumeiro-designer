"""Build an independent GitHub Pages site from the development checkout."""
import argparse
from pathlib import Path
from shutil import copytree

DEV = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='new staging directory outside the source repository')
    args = parser.parse_args()
    output = args.output.resolve()
    if output.is_relative_to(DEV.parent):
        parser.error('stage outside the source repository')
    source = (DEV / 'index.html').read_text(encoding='utf-8')
    header = '<header>✦ ゆめいろデザイナー ✦</header>'
    if source.count(header) != 1:
        parser.error('game header changed; update the preview label')
    script = (DEV / 'js/game.js').read_text(encoding='utf-8')
    release_key = "const key='mira-v120';"
    if script.count(release_key) != 1:
        parser.error('game save key changed; update the preview save key')
    output.mkdir(parents=True, exist_ok=False)
    for directory in ('assets', 'css', 'js'):
        copytree(DEV / directory, output / directory)
    (output / 'index.html').write_text(
        source.replace(header, '<header>✦ ゆめいろデザイナー 開発検証版 ✦</header>'),
        encoding='utf-8',
    )
    (output / 'js/game.js').write_text(
        script.replace(release_key, "const key='mira-dev-v120';"),
        encoding='utf-8',
    )
    (output / '.nojekyll').touch()


if __name__ == '__main__':
    main()
