"""Derive the site's favicons from the Unit's logo.

The site uses one image everywhere (header, footer, splash, ticket, meal card
and email), and that file is `static/img/Logo.png`. Drop the Unit's logo in at
that path and run this command to cut the favicon set from it:

    python manage.py build_logo

Every icon is the whole crest, just resized. The only liberties taken are
trimming the empty margin and padding to a square: a non-square source would
distort under the equal `h-*`/`w-*` classes the templates use, and an untrimmed
margin would shrink the crest to a smudge inside the 32px frame.

The templates all ask for `Logo.png` with a capital L. macOS and Windows are
case-insensitive, so a file saved as `logo.png` looks fine locally but collects
under the wrong key and leaves the old logo being served, and Linux hosting
would 404 outright. This command renames it for you rather than letting that
bite on deploy.

Note: this deliberately does NOT re-encode Logo.png. Re-quantising the same
file on every run would slowly degrade it. If Logo.png is very large, optimise
it once before dropping it in.
"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from PIL import Image, ImageChops

SOURCE = 'Logo.png'
FAVICON_BG = (4, 40, 26, 255)    # accent-12; iOS discards alpha, so flatten


class Command(BaseCommand):
    help = 'Regenerate the favicons from static/img/Logo.png.'

    def handle(self, *args, **options):
        img_dir = settings.BASE_DIR / 'static' / 'img'
        source = self._source(img_dir)

        crest = self._square(Image.open(source).convert('RGBA'))
        self.stdout.write(f'  source {source.name} → square {crest.size[0]}px')

        crest.resize((32, 32), Image.LANCZOS).save(
            img_dir / 'favicon-32.png', optimize=True)
        crest.resize((64, 64), Image.LANCZOS).save(
            img_dir / 'favicon.ico', sizes=[(16, 16), (32, 32), (48, 48)])

        # iOS ignores transparency and composites on black, which loses a dark
        # logo entirely, so this one is flattened onto the brand green.
        touch_size = (180, 180)
        scaled = crest.resize(touch_size, Image.LANCZOS)
        touch = Image.new('RGBA', touch_size, FAVICON_BG)
        touch.paste(scaled, (0, 0), scaled)
        touch.convert('RGB').save(img_dir / 'apple-touch-icon.png', optimize=True)

        for name in ('favicon-32.png', 'apple-touch-icon.png', 'favicon.ico'):
            kb = (img_dir / name).stat().st_size / 1024
            self.stdout.write(f'  wrote {name:<22} {kb:>6.1f} KB')

        self.stdout.write(self.style.SUCCESS(
            'Favicons rebuilt. Run `collectstatic --clear` before deploying.'
        ))

    def _source(self, img_dir):
        """The logo, renamed to `Logo.png` if it arrived under another case."""
        source = img_dir / SOURCE
        # A case-insensitive filesystem reports the wrong-case file as existing,
        # so compare against the name the directory actually holds.
        actual = next((p for p in img_dir.iterdir()
                       if p.name.lower() == SOURCE.lower()), None)
        if actual is None:
            raise CommandError(
                f'Logo not found: {source}\n'
                f'Save the Unit logo as static/img/{SOURCE} and run this again.'
            )
        if actual.name != SOURCE:
            # Two hops, or the rename is a no-op where case is not significant.
            tmp = img_dir / '.logo-rename.tmp'
            actual.rename(tmp)
            tmp.rename(source)
            self.stdout.write(self.style.WARNING(
                f'  renamed {actual.name} → {SOURCE} (templates expect that case)'
            ))
        return source

    def _square(self, src):
        """Trim to the artwork's real bounds, then centre it on a square canvas."""
        bbox = self._bounds(src)
        crest = src.crop(bbox) if bbox else src
        w, h = crest.size
        side = max(w, h)
        canvas = Image.new('RGBA', (side, side), (0, 0, 0, 0))
        canvas.paste(crest, ((side - w) // 2, (side - h) // 2))
        return canvas

    def _bounds(self, src):
        """The artwork's bounds, ignoring a transparent *or* flat white margin.

        Logos arrive both ways. Alpha bounds alone keep the whole frame on a
        white-backed export, which squeezes the crest into a fraction of the
        32px favicon and leaves it an unreadable smudge.
        """
        # Near-white rather than pure white: JPEG-ish exports leave the margin
        # sitting at 250-254 rather than a clean 255.
        rgb = src.convert('RGB')
        white = Image.new('RGB', rgb.size, (255, 255, 255))
        ink = (ImageChops.difference(rgb, white)
               .convert('L')
               .point(lambda v: 255 if v > 12 else 0))

        # A transparent pixel is background whatever colour it claims to be.
        opaque = src.getchannel('A').point(lambda v: 255 if v > 8 else 0)
        return ImageChops.multiply(ink, opaque).getbbox()
