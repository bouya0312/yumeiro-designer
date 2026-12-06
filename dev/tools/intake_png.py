"""Copy a generated PNG into a review location without re-encoding it."""
import argparse
from hashlib import sha256
from pathlib import Path

from PIL import Image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    if args.destination.suffix.lower() != '.png':
        parser.error('destination must have a .png extension')
    with Image.open(args.source) as image:
        if image.format != 'PNG' or getattr(image, 'n_frames', 1) != 1:
            parser.error('expected a single-frame PNG')
        size, mode = image.size, image.mode
        image.verify()
    payload = args.source.read_bytes()
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    with args.destination.open('xb') as output:
        output.write(payload)
    print(f'{args.destination}: {size[0]}×{size[1]} {mode}, SHA-256 {sha256(payload).hexdigest()}')


if __name__ == '__main__':
    main()
