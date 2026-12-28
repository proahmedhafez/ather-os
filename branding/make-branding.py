#!/usr/bin/env python3
"""Draw the Ather OS boot menu background.

syslinux cannot shape Arabic, so the labels live in this image and the menu
entries are blanked. Everything Arabic is drawn here with HarfBuzz shaping
(Pillow with libraqm), in IBM Plex Sans Arabic, at a size and weight that read
as a menu rather than as a caption.

The script refuses to draw with any other family: a silent fallback to DejaVu
or Noto is exactly the bug this exists to prevent.
"""
import math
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


# The approved mockup, measured as fractions of the screen:
#   lockup  43.75% of width, centred at 43.75% of height
#   bar     20.3% of width, 0.5% of height thick, centred at 58.9% of height
#   name    1.5% of height, peak luminance ~108, centred at 65.1% of height
# Plymouth cannot scale an image, so each supported screen size is drawn.
SCREENS = (1024, 1280, 1920)


def render_splash_assets():
    for w in SCREENS:
        h = {1024: 768, 1280: 800, 1920: 1080}[w]
        # the mockup measures the lockup's ink, not its transparent margin, so
        # size the image until the ink lands on 43.75% of the width
        src = Image.open(f"{HERE}/plymouth/ather/logo-master.png").convert("RGBA")
        ink = src.split()[3].getbbox()
        ink_ratio = (ink[2] - ink[0]) / src.width
        logo_w = int(round((w * 0.4375) / ink_ratio))
        logo_h = int(round(src.height * logo_w / src.width))
        logo = src.resize((logo_w, logo_h), Image.LANCZOS)
        # the lockup is pure white: keep the antialiasing in alpha, make the ink
        # #FFFFFF, so a measured peak is 255 and not 234
        _r, _g, _b, _a = logo.split()
        logo = Image.merge("RGBA", (Image.new("L", logo.size, 255),) * 3 + (_a,))
        logo.save(f"{HERE}/plymouth/ather/logo-{w}.png")

        # the halo around the lockup is light, not dark. The master's shape is
        # right but its colour is near-black, and drawn over the logo it pulled
        # pure white down to 240; drawn behind the logo a dark halo reads as a
        # smudge. White with a low alpha, behind the lockup.
        gsrc = Image.open(f"{HERE}/plymouth/ather/glow-master.png").convert("RGBA")
        ga = gsrc.split()[3]
        gmax = max(ga.getdata()) or 1
        ga = ga.point(lambda v: int(round(v * 34.0 / gmax)))
        gimg = Image.merge("RGBA", (Image.new("L", gsrc.size, 255),) * 3 + (ga,))
        gimg.resize((logo_w, logo_h), Image.LANCZOS).save(f"{HERE}/plymouth/ather/glow-{w}.png")

        bar_w = int(round(w * 0.203))
        bar_h = max(2, int(round(h * 0.005)))
        radius = max(1, bar_h // 2)
        track = Image.new("RGBA", (bar_w, bar_h), (0, 0, 0, 0))
        # the track reads 50-53 in the approved screen, not 26: at half progress
        # the empty half has to be a track the fill is entering, not nothing
        ImageDraw.Draw(track).rounded_rectangle((0, 0, bar_w - 1, bar_h - 1), radius=radius,
                                                fill=(255, 255, 255, 33))
        track.save(f"{HERE}/plymouth/ather/bar-bg-{w}.png")
        # The fill is drawn at every percent, 0 to 100. Plymouth cannot scale an
        # image, and the old way of faking a partial bar — a full fill with a
        # black cover sliding over it — punched a black block through the glow
        # past the bar's end, and put black under the track so the track read 33
        # instead of 53. A pre-drawn fill has neither problem.
        for pct in range(0, 101):
            fw = max(1, int(round(bar_w * pct / 100.0)))
            f = Image.new("RGBA", (fw, bar_h), (0, 0, 0, 0))
            if pct > 0:
                ImageDraw.Draw(f).rounded_rectangle(
                    (0, 0, fw - 1, bar_h - 1), radius=radius, fill=(207, 207, 218, 255))
                if pct < 100:      # square right edge while it is still growing
                    ImageDraw.Draw(f).rectangle((fw - radius, 0, fw - 1, bar_h - 1),
                                                fill=(207, 207, 218, 255))
            # the name has to match what the script builds by concatenation:
            # "bar-fill-1280-" + i, with no padding
            f.save(f"{HERE}/plymouth/ather/bar-fill-{w}-{pct}.png")
        sweep = Image.new("RGBA", (max(8, bar_w // 3), bar_h), (0, 0, 0, 0))
        ImageDraw.Draw(sweep).rounded_rectangle((0, 0, sweep.width - 1, bar_h - 1), radius=radius,
                                                fill=(255, 255, 255, 90))
        sweep.save(f"{HERE}/plymouth/ather/bar-sweep-{w}.png")

        # the name: 1.5% of the screen height, dim (peak ~108), not white
        px = max(10, int(round(h * 0.017)))
        font = ImageFont.truetype(COPYRIGHT_FONT, px * 2)
        probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        b = probe.textbbox((0, 0), COPYRIGHT, font=font)
        im = Image.new("RGBA", (b[2] - b[0] + 2, b[3] - b[1] + 2), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((1 - b[0], 1 - b[1]), COPYRIGHT, font=font,
                                fill=(163, 163, 168, 255))
        im = im.resize((max(1, im.width // 2), max(1, im.height // 2)), Image.LANCZOS)
        im.save(f"{HERE}/plymouth/ather/footer-{w}.png")

        # the same radial the boot screen has: 26 at the centre, 0 at the corners.
        # Plymouth cannot scale an image, so it is drawn per screen size.
        small = (max(2, w // 4), max(2, h // 4))
        bg = Image.new("L", small)
        bgp = bg.load()
        scx, scy = (small[0] - 1) / 2.0, (small[1] - 1) / 2.0
        dc = math.hypot(scx, scy)
        for y in range(small[1]):
            for x in range(small[0]):
                d = math.hypot(x - scx, y - scy) / dc
                bgp[x, y] = int(round(26 * max(0.0, 1.0 - d)))
        bg = bg.resize((w, h), Image.BICUBIC)
        bg.convert("RGB").save(f"{HERE}/plymouth/ather/background-{w}.png")

        print(f"splash {w}x{h}: logo {logo_w}x{logo_h}, bar {bar_w}x{bar_h}, "
              f"name {im.width}x{im.height}, glow centre {max(bg.getdata())}")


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
    """The boot screen carries no menu: the lockup, and his name. Nothing else.

    syslinux's menu is hidden behind MENU HIDDEN, so there is no list to draw,
    no hint, no countdown and no selected row. selected is kept for the case
    where a menu is wanted again."""
    entry_font = ImageFont.truetype(ENTRY_FONT, ENTRY_SIZE)
    hint_font = ImageFont.truetype(HINT_FONT, HINT_SIZE)
    auto_font = ImageFont.truetype(HINT_FONT, AUTO_SIZE)
    copy_font = ImageFont.truetype(COPYRIGHT_FONT, COPYRIGHT_SIZE)

    im = Image.open(BASE).convert("RGB")
    px = im.load()
    clear_band(px, LOCKUP_BOTTOM + 2, 795)
    d = ImageDraw.Draw(im, "RGBA")

    # nothing but his name under the lockup, on the same axis, at the same
    # distance from the bottom as the lockup is from the top
    b = d.textbbox((0, 0), COPYRIGHT, font=copy_font)
    copy_bottom_target = H - TOP_MARGIN
    copy_top = copy_bottom_target - (b[3] - b[1])
    d.text(((W - (b[2] - b[0])) // 2 - b[0], copy_top - b[1]), COPYRIGHT,
           font=copy_font, fill=COPYRIGHT_COLOUR)
    if True:
        print(f"bootmenu: lockup ink 178-{LOCKUP_BOTTOM}, copyright {copy_top}-{copy_bottom_target}")
        print(f"bootmenu: margins — above lockup {178}, below copyright {H - copy_bottom_target}, "
              f"centres lockup {W / 2:.1f} copyright {W / 2:.1f}")
    return im




def main():
    check("entry", ENTRY_FONT)
    check("hint", HINT_FONT)
    check("copyright", COPYRIGHT_FONT)
    compose(None).save(BASE)
    print(f"bootmenu: wrote {BASE} {W}x{H} (no highlight)")
    # the menu is hidden, so there is one background and no selection states
    render_footer()
    render_splash_assets()


if __name__ == "__main__":
    main()
