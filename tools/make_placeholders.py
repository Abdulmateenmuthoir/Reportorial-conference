"""Generate stand-in Logo.png and venue.jpg so the site runs before the real
artwork arrives.

The templates reference these files through {% static %}, and collectstatic
fails loudly on a missing reference, which is correct, but it also means the
site cannot boot at all until something is there. This writes obvious
placeholders so development can start.

    python tools/make_placeholders.py

Replace both files with the real artwork when you have it, then run:

    python manage.py build_logo
    python manage.py collectstatic --noinput
"""

import pathlib

from PIL import Image, ImageDraw

IMG_DIR = pathlib.Path(__file__).resolve().parent.parent / 'static' / 'img'

GREEN_12 = (25, 59, 45)
GREEN_9 = (48, 164, 108)
CREAM = (251, 254, 252)


def logo():
    """A plain green roundel with COHIC across it. Unmistakably a placeholder."""
    size = 480
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([8, 8, size - 8, size - 8], fill=GREEN_12)
    d.ellipse([34, 34, size - 34, size - 34], outline=GREEN_9, width=8)

    # Default bitmap font only, so this has no font-file dependency.
    for text, y, scale in (('COHIC', 196, 6), ('MSSN OYO', 268, 3)):
        layer = Image.new('RGBA', (200, 30), (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((0, 0), text, fill=CREAM)
        bbox = layer.getbbox()
        if not bbox:
            continue
        crop = layer.crop(bbox)
        crop = crop.resize((crop.width * scale, crop.height * scale), Image.NEAREST)
        img.paste(crop, ((size - crop.width) // 2, y), crop)

    img.save(IMG_DIR / 'Logo.png', optimize=True)
    return img


def favicons(square):
    square.resize((32, 32), Image.LANCZOS).save(IMG_DIR / 'favicon-32.png', optimize=True)
    square.resize((64, 64), Image.LANCZOS).save(
        IMG_DIR / 'favicon.ico', sizes=[(16, 16), (32, 32), (48, 48)])
    scaled = square.resize((180, 180), Image.LANCZOS)
    touch = Image.new('RGBA', (180, 180), GREEN_12 + (255,))
    touch.paste(scaled, (0, 0), scaled)
    touch.convert('RGB').save(IMG_DIR / 'apple-touch-icon.png', optimize=True)


def venue():
    """A dark green gradient. The home-page banner sits behind a dark overlay
    anyway, so a flat stand-in reads as intentional rather than broken."""
    w, h = 1600, 900
    img = Image.new('RGB', (w, h), GREEN_12)
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        d.line(
            [(0, y), (w, y)],
            fill=(
                int(GREEN_12[0] + (GREEN_9[0] - GREEN_12[0]) * t * 0.55),
                int(GREEN_12[1] + (GREEN_9[1] - GREEN_12[1]) * t * 0.55),
                int(GREEN_12[2] + (GREEN_9[2] - GREEN_12[2]) * t * 0.55),
            ),
        )
    img.save(IMG_DIR / 'venue.jpg', quality=82, optimize=True)


if __name__ == '__main__':
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    mark = logo()
    favicons(mark)
    venue()
    for path in sorted(IMG_DIR.iterdir()):
        print(f'  {path.name:<24} {path.stat().st_size / 1024:>7.1f} KB')
    print('\nPlaceholders written. Replace Logo.png and venue.jpg with the real '
          'artwork, then run: python manage.py build_logo')
