#!/usr/bin/env python3
"""MCIE Dedicated Server Volume 1 — illustration (triptyque des trois serveurs).

Assemble les illustrations originales des trois projets (ARK, 7 Days to Die, GTA RP)
en panneaux inclinés, puis ajoute le titre. Sortie : artwork/*.png
Usage : python3 scripts/make-artwork.py [dossier_ark dossier_7d2d dossier_gtarp]
Par défaut, lit artwork/sources/{ark,7d2d,gtarp}.png (fournis dans le dépôt).
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "artwork"
SRC = OUT / "sources"
FONT_B = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FONT_M = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)


def cover(img, w, h):
    r = max(w / img.width, h / img.height)
    img = img.resize((int(img.width * r) + 1, int(img.height * r) + 1), Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x, y, x + w, y + h))


def triptych(srcs, W, H, slant):
    """Trois panneaux séparés par des diagonales lumineuses."""
    base = Image.new("RGB", (W, H), (8, 8, 14))
    n = len(srcs)
    for i, s in enumerate(srcs):
        panel = cover(s, W // n + slant * 2, H)
        layer = Image.new("RGB", (W, H))
        x0 = i * W // n - slant
        layer.paste(panel, (x0, 0))
        mask = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(mask)
        a = i * W // n
        b = (i + 1) * W // n
        left_top, left_bot = (a + slant, a - slant) if i else (0, 0)
        right_top, right_bot = (b + slant, b - slant) if i < n - 1 else (W, W)
        d.polygon([(left_top, 0), (right_top, 0), (right_bot, H), (left_bot, H)], fill=255)
        base.paste(layer, (0, 0), mask)
    d = ImageDraw.Draw(base)
    for i in range(1, n):
        x = i * W // n
        for k, a in ((10, 40), (5, 90), (2, 230)):
            d.line([(x + slant, 0), (x - slant, H)], fill=(255, 255, 255, a), width=k)
    return base


def shade(img, top=0.0, bottom=0.75, band=None):
    W, H = img.size
    g = Image.new("L", (1, H))
    for y in range(H):
        t = y / (H - 1)
        v = top + (bottom - top) * (t ** 1.6)
        if band:
            c, w, s = band
            v = max(v, s * max(0.0, 1 - abs(t - c) / w))
        g.putpixel((0, y), int(255 * min(1.0, v)))
    g = g.resize((W, H))
    black = Image.new("RGB", (W, H), (6, 6, 12))
    return Image.composite(black, img, g)


def title(img, cx, cy, scale, sub=True):
    d = ImageDraw.Draw(img)
    f1, f2, f3 = font(FONT_M, int(30 * scale)), font(FONT_B, int(96 * scale)), font(FONT_M, int(30 * scale))
    lines = [("M C I E", f1, (255, 214, 102)), ("DEDICATED SERVER", f2, (255, 255, 255)),
             ("VOLUME 1", f1, (255, 214, 102))]
    if sub:
        lines.append(("ARK: Survival Evolved  ·  7 Days to Die  ·  GTA RP  —  Debian 13", f3, (225, 225, 235)))
    hs = [d.textbbox((0, 0), t, font=f)[3] for t, f, _ in lines]
    gap = int(16 * scale)
    y = cy - (sum(hs) + gap * (len(lines) - 1)) // 2
    for (t, f, col), h in zip(lines, hs):
        w = d.textlength(t, font=f)
        x = cx - w / 2
        glow = Image.new("L", img.size, 0)
        ImageDraw.Draw(glow).text((x, y), t, font=f, fill=200)
        glow = glow.filter(ImageFilter.GaussianBlur(int(10 * scale)))
        img.paste(Image.new("RGB", img.size, (0, 0, 0)), (0, 0), glow)
        d.text((x, y), t, font=f, fill=col)
        y += h + gap
    return img


def main():
    if len(sys.argv) == 4:
        srcs = [Image.open(Path(p) / "wallpaper-notext-1920x1080.png").convert("RGB") for p in sys.argv[1:]]
    else:
        srcs = [Image.open(SRC / f"{n}.png").convert("RGB") for n in ("ark", "7d2d", "gtarp")]
    OUT.mkdir(exist_ok=True)

    wp = triptych(srcs, 1920, 1080, 90)
    wp.save(OUT / "wallpaper-notext-1920x1080.png")
    wp = shade(wp, 0.15, 0.55, band=(0.5, 0.22, 0.62))
    title(wp, 960, 540, 1.25).save(OUT / "wallpaper-1920x1080.png")

    bn = shade(triptych(srcs, 1600, 420, 40), 0.2, 0.5, band=(0.5, 0.45, 0.6))
    title(bn, 800, 210, 0.82).save(OUT / "banner-1600x420.png")

    for w, h, s in ((640, 480, 0.42), (1024, 768, 0.66)):
        sp = shade(triptych(srcs, w, h, int(30 * s / 0.42)), 0.2, 0.85, band=(0.32, 0.2, 0.7))
        title(sp, w // 2, int(h * 0.32), s, sub=False).save(OUT / f"splash-{w}x{h}.png")
    print("illustrations écrites dans", OUT)


if __name__ == "__main__":
    main()
