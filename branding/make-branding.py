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
HINT = "اختار بالأسهم واضغط Enter للتشغيل"
AUTO = "بيبدأ التشغيل تلقائيًا"
COPYRIGHT = "© Ahmed Abdelhafez"

# Composition, measured rather than eyeballed. The lockup is part of the
# artwork at ink rows 178-261; everything below it is placed by ink box so the
# vertical rhythm is exact and the top and bottom margins come out equal
# (178 above, 167 below). Each block's numbers are printed when this runs.
LOCKUP_BOTTOM = 261
GAP_AFTER_LOCKUP = 90      # the one deliberate breath on the screen
GAP_AFTER_LOCKUP = 64
ENTRY_TOP = LOCKUP_BOTTOM + GAP_AFTER_LOCKUP
ENTRY_PITCH = 62
GAP_AFTER_ENTRIES = 48
GAP_AFTER_HINT = 20
GAP_AFTER_AUTO = 22
TOP_MARGIN = 178

ENTRY_SIZE = 34          # quiet, not shouty: smaller than the first attempt
HINT_SIZE = 17
AUTO_SIZE = 15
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


def compose(selected=None):
    """Draw the menu. selected=None draws no highlight; 1..3 highlights that row."""
    entry_font = ImageFont.truetype(ENTRY_FONT, ENTRY_SIZE)
    hint_font = ImageFont.truetype(HINT_FONT, HINT_SIZE)
    auto_font = ImageFont.truetype(HINT_FONT, AUTO_SIZE)
    copy_font = ImageFont.truetype(COPYRIGHT_FONT, COPYRIGHT_SIZE)

    im = Image.open(BASE).convert("RGB")
    px = im.load()
    clear_band(px, LOCKUP_BOTTOM + 2, 795)
    d = ImageDraw.Draw(im, "RGBA")

    boxes = []
    top = ENTRY_TOP
    for i, text in enumerate(ENTRIES, 1):
        b = d.textbbox((0, 0), text, font=entry_font)
        x = (W - (b[2] - b[0])) // 2 - b[0]
        y = top - b[1]
        if selected == i:
            # one geometry for every row: 54px tall around the text's ink,
            # 280 wide, no outline. Only the fill changes between rows, so the
            # screen reads as a list with one row lit rather than a button.
            ink_mid = top + (b[3] - b[1]) / 2
            band_h = 54
            band_top = int(round(ink_mid - band_h / 2))
            d.rounded_rectangle((W // 2 - 140, band_top, W // 2 + 140, band_top + band_h),
                                radius=12, fill=(255, 255, 255, 18))
            d.text((x, y), text, font=entry_font, fill=(238, 238, 244))
        else:
            d.text((x, y), text, font=entry_font, fill=ENTRY_COLOUR)
        boxes.append((text, b[2] - b[0], top, top + (b[3] - b[1])))
        top += ENTRY_PITCH

    entry_bottom = boxes[-1][3]
    b = d.textbbox((0, 0), HINT, font=hint_font)
    hint_top = entry_bottom + GAP_AFTER_ENTRIES
    d.text(((W - (b[2] - b[0])) // 2 - b[0], hint_top - b[1]), HINT,
           font=hint_font, fill=HINT_COLOUR)
    hint_bottom = hint_top + (b[3] - b[1])

    b = d.textbbox((0, 0), AUTO, font=auto_font)
    auto_top = hint_bottom + GAP_AFTER_HINT
    d.text(((W - (b[2] - b[0])) // 2 - b[0], auto_top - b[1]), AUTO,
           font=auto_font, fill=HINT_COLOUR)
    auto_bottom = auto_top + (b[3] - b[1])

    b = d.textbbox((0, 0), COPYRIGHT, font=copy_font)
    copy_top = auto_bottom + GAP_AFTER_AUTO
    d.text(((W - (b[2] - b[0])) // 2 - b[0], copy_top - b[1]), COPYRIGHT,
           font=copy_font, fill=COPYRIGHT_COLOUR)
    copy_bottom = copy_top + (b[3] - b[1])

    if selected is None:
        print(f"bootmenu: lockup ink 178-{LOCKUP_BOTTOM}, first entry ink top {boxes[0][2]}, "
              f"entry pitch {ENTRY_PITCH}, entries end {entry_bottom}, hint {hint_top}-{hint_bottom}, "
              f"auto line {auto_top}-{auto_bottom}, copyright {copy_top}-{copy_bottom}")
        print(f"bootmenu: margins — above lockup 178, below copyright {H - copy_bottom}, "
              f"gap lockup->entries {boxes[0][2] - LOCKUP_BOTTOM}")
        for text, w, t, b_ in boxes:
            print(f"bootmenu: entry '{text}' ink {t}-{b_} width {w} centre {W / 2:.1f}")
    return im


def main():
    check("entry", ENTRY_FONT)
    check("hint", HINT_FONT)
    check("copyright", COPYRIGHT_FONT)
    compose(None).save(BASE)
    print(f"bootmenu: wrote {BASE} {W}x{H} (no highlight)")
    for i in (1, 2, 3):
        path = f"{HERE}/bootmenu-{i}.png"
        compose(i).save(path)
        print(f"bootmenu: wrote {path} (row {i} highlighted)")
    render_footer()


if __name__ == "__main__":
    main()
