"""Draws the Jarvis icon and the README banner. Made by Nur Al Mahtab."""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).resolve().parent.parent / "assets"
OUT.mkdir(exist_ok=True)
CY, DEEP = (79, 216, 255), (0, 110, 255)


def orb(size: int, bg=True) -> Image.Image:
    s = size
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    if bg:
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, s - 1, s - 1), radius=int(s * 0.22), fill=(5, 9, 15, 255))
    glow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    c, r = s / 2, s * 0.27
    for k, a in ((1.55, 40), (1.3, 70), (1.1, 120)):
        g.ellipse((c - r * k, c - r * k, c + r * k, c + r * k), fill=DEEP + (a,))
    glow = glow.filter(ImageFilter.GaussianBlur(s * 0.06))
    im = Image.alpha_composite(im, glow)
    d = ImageDraw.Draw(im)
    for i in range(int(r), 0, -1):                       # radial gradient core
        t = i / r
        col = tuple(int(CY[j] * (1 - t) + DEEP[j] * t * 0.9 + 255 * (1 - t) ** 3 * 0.35) for j in range(3))
        d.ellipse((c - i, c - i, c + i, c + i), fill=min(col[0], 255), outline=None) if False else d.ellipse((c - i, c - i, c + i, c + i), fill=tuple(min(v, 255) for v in col) + (255,))
    w = max(2, s // 40)
    d.ellipse((c - r * 1.35, c - r * 1.35, c + r * 1.35, c + r * 1.35), outline=CY + (200,), width=w)
    d.arc((c - r * 1.7, c - r * 1.7, c + r * 1.7, c + r * 1.7), 200, 330, fill=CY + (255,), width=w * 2)
    return im


def banner() -> Image.Image:
    W, H = 1280, 640
    im = Image.new("RGBA", (W, H), (5, 9, 15, 255))
    px = im.load()
    for y in range(H):                                   # vertical gradient + vignette
        for x in range(0, W):
            dx, dy = (x - W * 0.3) / W, (y - H * 0.5) / H
            v = max(0.0, 1 - math.hypot(dx * 1.1, dy * 1.5) * 1.6)
            px[x, y] = (int(5 + 10 * v), int(9 + 40 * v), int(15 + 70 * v), 255)
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for gx in range(0, W, 64):
        gd.line((gx, 0, gx, H), fill=(79, 216, 255, 14))
    for gy in range(0, H, 64):
        gd.line((0, gy, W, gy), fill=(79, 216, 255, 14))
    im = Image.alpha_composite(im, grid)
    o = orb(420, bg=False)
    im.alpha_composite(o, (120, 110))
    f = lambda n, b=False: ImageFont.truetype("C:/Windows/Fonts/" + ("segoeuib.ttf" if b else "segoeui.ttf"), n)
    d = ImageDraw.Draw(im)
    d.text((620, 190), "JARVIS", font=f(150, True), fill=(220, 245, 255, 255))
    d.text((626, 385), "Think it. Say it. Done.", font=f(44), fill=CY + (255,))
    d.text((626, 455), "A voice-controlled AI desktop assistant", font=f(28), fill=(150, 190, 210, 255))
    d.text((40, H - 56), "Made by Nur Al Mahtab", font=f(24), fill=(120, 170, 195, 255))
    return im.convert("RGB")


if __name__ == "__main__":
    ico = orb(256)
    ico.save(OUT / "jarvis.ico", format="ICO", sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
    ico.save(OUT / "icon.png")
    banner().save(OUT / "banner.png")
    print("art written to", OUT)
