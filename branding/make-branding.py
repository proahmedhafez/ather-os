#!/usr/bin/env python3
"""Draw the Ather OS boot menu background.

syslinux cannot shape Arabic, so the labels live in this image and the menu
entries are blanked. Everything Arabic is drawn here with HarfBuzz shaping
(Pillow with libraqm), in IBM Plex Sans Arabic, at a size and weight that read
as a menu rather than as a caption.

The script refuses to draw with any other family: a silent fallback to DejaVu
or Noto is exactly the bug this exists to prevent.
"""
import sys

from PIL import Image, ImageDraw, ImageFont, features

HERE = __file__.rsplit("/", 1)[0]
FONTS = f"{HERE}/fonts"
BASE = f"{HERE}/bootmenu.png"
W, H = 1280, 800

ENTRIES = ["التشغيل العادي", "التشغيل الآمن", "أدوات إضافية"]
HINT = "اضغط Enter للتشغيل"
COPYRIGHT = "© Ahmed Abdelhafez"

# the rows syslinux highlights, so the labels sit on them
ENTRY_CENTRES = [524, 584, 648]
HINT_CENTRE = 726
COPYRIGHT_CENTRE = 766

ENTRY_SIZE = 34          # quiet, not shouty: smaller than the first attempt
HINT_SIZE = 17
COPYRIGHT_SIZE = 17
ENTRY_FONT = f"{FONTS}/IBMPlexSansArabic-Medium.ttf"
HINT_FONT = f"{FONTS}/IBMPlexSansArabic-Regular.ttf"
COPYRIGHT_FONT = f"{FONTS}/IBMPlexSansArabic-Light.ttf"

ENTRY_COLOUR = (198, 198, 208)
HINT_COLOUR = (138, 138, 152)
COPYRIGHT_COLOUR = (125, 125, 125)


def check(name, path):
    if not features.check("raqm"):
        sys.exit("no raqm: Arabic would be drawn unshaped, refusing to draw")
    font = ImageFont.truetype(path, 20)
    family, style = font.getname()
    print(f"bootmenu: {name} -> {path} | family='{family}' style='{style}'")
    if "IBM Plex Sans Arabic" not in (family or ""):
        sys.exit(f"bootmenu: {name} resolved to '{family}', not IBM Plex Sans Arabic")
    return font


def clear_band(px, y0, y1, clean_y=300):
    """Put the background back over a band of text.

    The background is a vertical gradient with a faint horizontal vignette.
    The vignette is taken from a clean row and the vertical gradient from the
    clean left margin, so the rebuilt rows match their neighbours instead of
    leaving bands.
    """
    ref = [px[x, clean_y] for x in range(W)]
    ref_left = ref[40]
    for y in range(y0, y1):
        base = px[40, y]
        for x in range(W):
            r = ref[x]
            px[x, y] = tuple(
                max(0, min(255, base[i] + r[i] - ref_left[i])) for i in range(3))


def word_gaps(draw, text, font):
    """Space between words, in pixels, so uneven spacing is visible in the log."""
    gaps = []
    words = text.split()
    x = 0
    boxes = []
    for w in words:
        b = draw.textbbox((x, 0), w, font=font)
        boxes.append(b)
        x = b[2] + 20
    for a, b in zip(boxes, boxes[1:]):
        gaps.append(b[0] - a[2])
    return gaps


def render_footer():
    """The plymouth footer, from the same font, so the splash and the menu carry
    the same lockup and both are checked against the family."""
    path = f"{HERE}/plymouth/ather/footer.png"
    font = ImageFont.truetype(COPYRIGHT_FONT, 24)
    family, style = font.getname()
    print(f"footer: {COPYRIGHT_FONT} | family='{family}' style='{style}'")
    if "IBM Plex Sans Arabic" not in (family or ""):
        sys.exit(f"footer: resolved to '{family}', not IBM Plex Sans Arabic")
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    b = probe.textbbox((0, 0), COPYRIGHT, font=font)
    im = Image.new("RGBA", (b[2] - b[0] + 4, b[3] - b[1] + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((2 - b[0], 2 - b[1]), COPYRIGHT, font=font, fill=(150, 150, 162, 255))
    im.save(path)
    print(f"footer: wrote {path} {im.size[0]}x{im.size[1]}")


def main():
    entry_font = check("entry", ENTRY_FONT)
    entry_font = ImageFont.truetype(ENTRY_FONT, ENTRY_SIZE)
    hint_font = ImageFont.truetype(HINT_FONT, HINT_SIZE)
    copy_font = ImageFont.truetype(COPYRIGHT_FONT, COPYRIGHT_SIZE)

    im = Image.open(BASE).convert("RGB")
    px = im.load()
    # wipe every band this script owns before drawing, so re-runs are clean
    clear_band(px, 470, 700)     # the three entries
    clear_band(px, 700, 750)     # the hint
    clear_band(px, 750, 795)     # the copyright
    d = ImageDraw.Draw(im)

    for text, cy in zip(ENTRIES, ENTRY_CENTRES):
        b = d.textbbox((0, 0), text, font=entry_font)
        x = (W - (b[2] - b[0])) // 2 - b[0]
        y = cy - (b[3] - b[1]) // 2 - b[1]
        d.text((x, y), text, font=entry_font, fill=ENTRY_COLOUR)
        print(f"bootmenu: entry '{text}' size {ENTRY_SIZE} at y={cy} "
              f"width {b[2] - b[0]} word gaps {word_gaps(d, text, entry_font)}")

    b = d.textbbox((0, 0), HINT, font=hint_font)
    d.text(((W - (b[2] - b[0])) // 2 - b[0], HINT_CENTRE - (b[3] - b[1]) // 2 - b[1]),
           HINT, font=hint_font, fill=HINT_COLOUR)
    print(f"bootmenu: hint size {HINT_SIZE} width {b[2] - b[0]} "
          f"word gaps {word_gaps(d, HINT, hint_font)}")

    b = d.textbbox((0, 0), COPYRIGHT, font=copy_font)
    d.text(((W - (b[2] - b[0])) // 2 - b[0], COPYRIGHT_CENTRE - (b[3] - b[1]) // 2 - b[1]),
           COPYRIGHT, font=copy_font, fill=COPYRIGHT_COLOUR)
    print(f"bootmenu: copyright '{COPYRIGHT}' size {COPYRIGHT_SIZE} width {b[2] - b[0]}")

    im.save(BASE)
    print(f"bootmenu: wrote {BASE} {im.size[0]}x{im.size[1]}")
    render_footer()


if __name__ == "__main__":
    main()
