#!/usr/bin/env python3
"""
Generate a course's PWA image assets (app icons + iOS launch/splash screens)
into build/pwa/. Run once when the brand/design changes; the PNGs are committed
so CI does not need PIL or fonts.

    python build/gen_assets.py

The device list (SPLASH_DEVICES / splash_name) is owned by pwa_inject.py — the
PIL-free runtime module CI imports — so the two never drift.
"""
import pathlib
from PIL import Image, ImageDraw, ImageFont, ImageChops

from pwa_inject import SPLASH_DEVICES, splash_name  # PIL-free source of truth

# Wordmark = the course code from docs/course.json, split on the space:
# e.g. "ABC 1234" -> "ABC" / "1234". One shared file,
# no per-course edits.
import json
_CODE = json.loads((pathlib.Path(__file__).resolve().parent.parent
                    / "docs" / "course.json").read_text())["course"]["code"]
_P = _CODE.split()
TOP = _P[0]
BOTTOM = "".join(_P[1:])

OUT = pathlib.Path(__file__).resolve().parent / "pwa"
SPLASH = OUT / "splash"
NAVY = (18, 80, 143)      # #12508f  brand accent
NAVY_DK = (13, 58, 105)
GREEN = (15, 157, 120)    # #0f9d78  accent2
WHITE = (255, 255, 255)
FAINT = (220, 230, 245)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _fit(text, target_w, start):
    s = start
    while s > 8:
        f = ImageFont.truetype(FONT, s)
        w = f.getbbox(text)[2] - f.getbbox(text)[0]
        if w <= target_w:
            return f
        s -= 2
    return ImageFont.truetype(FONT, 8)


def _wordmark(d, cx, cy, unit, faint_sub=FAINT):
    """Draw the TOP / accent-bar / BOTTOM lockup centered on (cx, cy).
    `unit` scales the lockup (≈ full width of the top wordmark)."""
    f_big = _fit(TOP, unit, int(unit * 0.9))
    bb = d.textbbox((0, 0), TOP, font=f_big)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    y_big = cy - th * 0.95
    d.text((cx - tw / 2 - bb[0], y_big - bb[1]), TOP, font=f_big, fill=WHITE)

    barw = tw * 0.72
    bary = y_big + th + unit * 0.10
    barh = max(3, int(unit * 0.05))
    d.rounded_rectangle([cx - barw / 2, bary, cx + barw / 2, bary + barh],
                        radius=barh / 2, fill=GREEN)

    f_sm = _fit(BOTTOM, unit * 0.82, int(unit * 0.4))
    bb2 = d.textbbox((0, 0), BOTTOM, font=f_sm)
    tw2 = bb2[2] - bb2[0]
    y_sm = bary + barh + unit * 0.08
    d.text((cx - tw2 / 2 - bb2[0], y_sm - bb2[1]), BOTTOM, font=f_sm, fill=faint_sub)


def draw_icon(size, safe=1.0, rounded=False):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if rounded:
        d.rounded_rectangle([0, 0, size - 1, size - 1],
                            radius=int(size * 0.22), fill=NAVY)
    else:
        d.rectangle([0, 0, size, size], fill=NAVY)

    grad = Image.new("L", (1, size))
    for y in range(size):
        grad.putpixel((0, y), int(30 * (y / size)))
    grad = grad.resize((size, size))
    grad = ImageChops.multiply(grad, img.split()[3])
    shade = Image.new("RGBA", (size, size), NAVY_DK + (0,))
    shade.putalpha(grad)
    base = Image.alpha_composite(img, shade)

    d = ImageDraw.Draw(base)
    _wordmark(d, size / 2, size / 2, size * 0.62 * safe)
    return base


def draw_splash(w, h, dpr):
    W, H = w * dpr, h * dpr
    img = Image.new("RGB", (W, H), NAVY)
    grad = Image.new("L", (1, H))
    for y in range(H):
        grad.putpixel((0, y), int(26 * (y / H)))
    grad = grad.resize((W, H))
    shade = Image.new("RGB", (W, H), NAVY_DK)
    img = Image.composite(shade, img, grad)
    d = ImageDraw.Draw(img)
    _wordmark(d, W / 2, H / 2, W * 0.42)
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    SPLASH.mkdir(parents=True, exist_ok=True)

    draw_icon(512).save(OUT / "icon-512.png")
    draw_icon(192).save(OUT / "icon-192.png")
    draw_icon(512, safe=0.76).save(OUT / "icon-maskable-512.png")
    draw_icon(180).convert("RGB").save(OUT / "apple-touch-icon.png")
    draw_icon(32).save(OUT / "favicon-32.png")

    for (w, h, dpr) in SPLASH_DEVICES:
        draw_splash(w, h, dpr).save(SPLASH / splash_name(w, h, dpr))

    print("icons:")
    for p in sorted(OUT.glob("*.png")):
        print("  ", p.name, Image.open(p).size)
    print(f"splash ({len(SPLASH_DEVICES)}):")
    for p in sorted(SPLASH.glob("*.png")):
        print("  ", p.name, Image.open(p).size)


if __name__ == "__main__":
    main()
