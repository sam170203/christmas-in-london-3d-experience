"""Small textures drawn with Pillow: plates, blinds, adverts, dials, moquette, floor slats.
Fonts: OFL families from @fontsource (npm), converted from woff2; see README."""
import os, io, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

WORK = os.environ.get("VEH_WORK", "/tmp/christmas-in-london/vehicles")
_f = {}


def font(name, size, weight=400):
    """name: fontsource package, e.g. 'cabin-condensed'"""
    k = (name, weight)
    if k not in _f:
        ttf = f"{WORK}/fonts/{name}-{weight}.ttf"
        if not os.path.exists(ttf):
            from fontTools.ttLib import TTFont
            t = TTFont(f"{WORK}/fonts/node_modules/@fontsource/{name}/files/{name}-latin-{weight}-normal.woff2")
            t.flavor = None
            t.save(ttf)
        _f[k] = ttf
    return ImageFont.truetype(_f[k], int(size))


def text(d, xy, s, f, fill, anchor="mm", sp=0):
    """draw text with letter spacing"""
    if not sp:
        d.text(xy, s, font=f, fill=fill, anchor=anchor)
        return
    w = [d.textlength(c, font=f) for c in s]
    tot = sum(w) + sp * (len(s) - 1)
    x = xy[0] - (tot / 2 if anchor[0] == "m" else tot if anchor[0] == "r" else 0)
    for c, cw in zip(s, w):
        d.text((x, xy[1]), c, font=f, fill=fill, anchor="l" + anchor[1])
        x += cw + sp


def fit(d, s, name, weight, w, h, sp=0):
    z = h
    while z > 6:
        f = font(name, z, weight)
        b = d.textbbox((0, 0), s, font=f)
        if b[2] - b[0] + sp * (len(s) - 1) <= w and b[3] - b[1] <= h:
            return f
        z -= 1
    return font(name, 6, weight)


def plate(s="XM25 LDN", rear=False, w=512, h=110):
    bg = (236, 190, 40) if rear else (232, 232, 226)
    im = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([3, 3, w - 4, h - 4], 10, outline=(20, 20, 20), width=3)
    f = fit(d, s, "cabin", 700, w * .86, h * .72)
    text(d, (w / 2, h * .52), s, f, (12, 12, 12), sp=4)
    return im


def blind(num, dest, via=None, w=512, h=128, tint=(255, 244, 214)):
    """white on black roller blind, slightly uneven like printed linen"""
    im = Image.new("RGB", (w, h), (9, 9, 9))
    d = ImageDraw.Draw(im)
    nw = int(h * 1.32)
    f = fit(d, num, "cabin-condensed", 700, nw * .84, h * .80)
    text(d, (nw * .5, h * .5), num, f, tint)
    d.line([(nw, h * .08), (nw, h * .92)], fill=(40, 40, 38), width=2)
    x0 = nw + 6
    ww = w - x0 - 8
    if via:
        f = fit(d, dest, "cabin-condensed", 700, ww * .95, h * .40)
        text(d, (x0 + ww / 2, h * .27), dest, f, tint)
        for i, v in enumerate(via):
            f = fit(d, v, "cabin-condensed", 600, ww * .92, h * .17)
            text(d, (x0 + ww / 2, h * (.58 + .20 * i)), v, f, tint)
    else:
        f = fit(d, dest, "cabin-condensed", 700, ww * .94, h * .62)
        text(d, (x0 + ww / 2, h * .5), dest, f, tint)
    rng = np.random.default_rng(1)
    a = np.asarray(im, float)
    n = Image.fromarray((rng.random((h // 8, w // 8)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    a *= (.90 + .12 * np.asarray(n, float) / 255)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def lettering(s, w, h, name="cabin", weight=700, fill=(226, 178, 84), shade=(66, 14, 10), underline=False, sp=6):
    """gilded letters with a fine dark edge on transparency"""
    k = 2
    im = Image.new("RGBA", (w * k, h * k), (*fill, 0))
    d = ImageDraw.Draw(im)
    f = fit(d, s, name, weight, w * k * .94, h * k * (.66 if underline else .8), sp * k)
    text(d, (w * k / 2, h * k * (.42 if underline else .5)), s, f, (*fill, 255), sp=sp * k)
    if underline:
        d.rectangle([w * k * .04, h * k * .84, w * k * .96, h * k * .90], fill=(*fill, 255))
    return im.resize((w, h), Image.LANCZOS)


def head_lens(n=128):
    y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1
    r = np.hypot(x, y)
    core = np.exp(-(r / .42) ** 2)
    rim = np.clip(1.06 - r, 0, 1) ** .5
    fl = .78 + .22 * np.cos(x * 44) * np.where(np.abs(y) < .75, 1, .3)
    v = np.clip((.16 + .95 * core) * rim * fl, 0, 1)
    e = np.stack([v, v ** 1.05, v ** 1.15], -1)
    b = np.clip(.45 + .4 * core + .16 * (fl - .78), 0, 1)
    f = lambda a: Image.fromarray((np.clip(a, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))
    return f(np.repeat(b[..., None], 3, -1)), f(e)


def moquette(n=256):
    """invented tartan moquette: burgundy ground, bottle green and straw lines"""
    base = np.zeros((n, n, 3)) + [112, 24, 30]
    y, x = np.mgrid[0:n, 0:n]

    def band(t, c, w, col, a):
        m = np.abs((t - c + n / 2) % n - n / 2) < w / 2
        base[m] = base[m] * (1 - a) + np.array(col) * a
    for t in (x, y):
        band(t, 64, 40, (28, 62, 44), .55)
        band(t, 192, 40, (28, 62, 44), .55)
        band(t, 64, 5, (214, 176, 92), .8)
        band(t, 192, 5, (214, 176, 92), .8)
        band(t, 0, 9, (60, 10, 16), .7)
        band(t, 128, 3, (200, 74, 58), .8)
    rng = np.random.default_rng(4)
    pile = rng.normal(0, 1, (n, n))
    pile = np.asarray(Image.fromarray(pile.astype(np.float32)).filter(ImageFilter.BoxBlur(0)), float)
    rib = .90 + .10 * np.cos(x / n * 2 * np.pi * 64)
    out = base * (rib * (1 + .07 * pile))[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def slats(n=256, k=8):
    """varnished ash floor slats, dirt in the grooves; slats run along v"""
    y, x = np.mgrid[0:n, 0:n]
    rng = np.random.default_rng(5)
    i = (x * k // n)
    tone = rng.uniform(.82, 1.12, k)[i]
    g = rng.random((n // 32, n))
    g = np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), float) / 255
    u = (x * k / n) % 1
    groove = np.clip(np.minimum(u, 1 - u) / .10, 0, 1) ** .6
    c = np.stack([128 * np.ones_like(tone), 88 * np.ones_like(tone), 50 * np.ones_like(tone)], -1) * (tone * (.8 + .35 * g) * (.18 + .82 * groove))[..., None]
    return Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))


def dial(title, marks, maxv, n=192, bg=(14, 14, 15), fg=(236, 228, 200), needle=.25):
    im = Image.new("RGB", (n * 2, n * 2), bg)
    d = ImageDraw.Draw(im)
    c = n
    d.ellipse([6, 6, 2 * n - 6, 2 * n - 6], outline=(90, 90, 90), width=5)
    for i in range(marks * 2 + 1):
        a = np.radians(135 + 270 * i / (marks * 2))
        r0, r1 = n * (.72 if i % 2 == 0 else .79), n * .87
        d.line([c + r0 * np.cos(a), c + r0 * np.sin(a), c + r1 * np.cos(a), c + r1 * np.sin(a)], fill=fg, width=6 if i % 2 == 0 else 3)
        if i % 2 == 0:
            d.text((c + n * .56 * np.cos(a), c + n * .56 * np.sin(a)), str(round(maxv * i / (marks * 2))), font=font("cabin-condensed", n * .17, 600), fill=fg, anchor="mm")
    d.text((c, c * 1.42), title, font=font("cabin-condensed", n * .14, 600), fill=fg, anchor="mm")
    a = np.radians(135 + 270 * needle)
    d.line([c - n * .12 * np.cos(a), c - n * .12 * np.sin(a), c + n * .74 * np.cos(a), c + n * .74 * np.sin(a)], fill=(232, 92, 40), width=7)
    d.ellipse([c - 13, c - 13, c + 13, c + 13], fill=(50, 50, 50))
    return im.resize((n, n), Image.LANCZOS)


def atlas(items, W=1024, pad=4, mode="RGB", H=None):
    """shelf-pack {name: image}; returns (image, {name: (u0, v0, u1, v1)}) with v0 at the top edge (glTF)"""
    order = sorted(items, key=lambda k: -items[k].size[1])
    x = y = pad
    sh = 0
    pos = {}
    for k in order:
        w, h = items[k].size
        if x + w + pad > W:
            x, y, sh = pad, y + sh + pad, 0
        pos[k] = (x, y)
        x += w + pad
        sh = max(sh, h)
    need = y + sh + pad
    HH = H or 2 ** int(np.ceil(np.log2(need)))
    im = Image.new(mode, (W, HH), (0, 0, 0) if mode == "RGB" else (0, 0, 0, 0))
    uv = {}
    for k in order:
        t = items[k].convert(mode)
        w, h = t.size
        px, py = pos[k]
        im.paste(t.resize((w + 4, h + 4)), (px - 2, py - 2))       # bleed
        im.paste(t, (px, py))
        uv[k] = (px / W, py / HH, (px + w) / W, (py + h) / HH)
    return im, uv
