"""Invented period adverts and saloon cards. All names are made up."""
import numpy as np
from PIL import Image, ImageDraw
from .tex import font, fit, text


def _aged(im, seed=0, k=.06):
    a = np.asarray(im, float)
    r = np.random.default_rng(seed)
    n = np.asarray(Image.fromarray((r.random((6, 24)) * 255).astype(np.uint8)).resize(im.size, Image.BICUBIC), float) / 255
    return Image.fromarray(np.clip(a * (1 - k + 2 * k * n)[..., None] * .96, 0, 255).astype(np.uint8))


def _star(d, x, y, r, c, n=5, k=.42):
    p = []
    for i in range(2 * n):
        a = np.pi * i / n - np.pi / 2
        q = r if i % 2 == 0 else r * k
        p.append((x + q * np.cos(a), y + q * np.sin(a)))
    d.polygon(p, fill=c)


def _holly(d, x, y, s):
    for sg in (-1, 1):
        p = []
        for t in np.linspace(0, 1, 13):
            w = np.sin(np.pi * t) * s * .30 * (1.25 if int(t * 12) % 2 else .75)
            p.append((x + sg * t * s, y - t * s * .35 - w))
        for t in np.linspace(1, 0, 13):
            w = np.sin(np.pi * t) * s * .30 * (1.25 if int(t * 12) % 2 else .75)
            p.append((x + sg * t * s, y - t * s * .35 + w))
        d.polygon(p, fill=(24, 92, 52))
        d.line([(x, y), (x + sg * s, y - s * .35)], fill=(120, 170, 110), width=2)
    for dx, dy in ((-.12, 0), (.14, .02), (0, .2)):
        d.ellipse([x + dx * s - s * .13, y + dy * s - s * .13, x + dx * s + s * .13, y + dy * s + s * .13], fill=(196, 26, 34))


def side_ads():
    out = {}
    W, H = 1000, 150
    im = Image.new("RGB", (W, H), (246, 226, 164))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 14], fill=(20, 70, 48)), d.rectangle([0, H - 14, W, H], fill=(20, 70, 48))
    text(d, (312, 74), "Pemberley's Plum Puddings", fit(d, "Pemberley's Plum Puddings", "lobster", 400, 556, 70), (150, 22, 28))
    text(d, (806, 52), "STEAMED WITH LOVE", font("cabin-condensed", 30, 700), (20, 70, 48), sp=2)
    text(d, (806, 98), "SINCE 1871", font("limelight", 38), (150, 22, 28))
    _holly(d, 636, 90, 24), _holly(d, 962, 80, 24)
    out["ad_long1"] = _aged(im, 1)
    im = Image.new("RGB", (W, H), (16, 40, 84))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(2)
    for _ in range(70):
        x, y, s = r.uniform(0, W), r.uniform(0, H), r.uniform(1, 3)
        d.ellipse([x - s, y - s, x + s, y + s], fill=(200, 214, 236))
    text(d, (296, 76), "MARCHBANK & FINCH", fit(d, "MARCHBANK & FINCH", "limelight", 400, 500, 60), (246, 214, 130))
    d.rectangle([590, 30, 594, 120], fill=(246, 214, 130))
    text(d, (790, 52), "Five floors of toys", fit(d, "Five floors of toys", "playfair-display", 700, 330, 44), (250, 246, 232))
    text(d, (790, 102), "OPEN TILL EIGHT EVERY EVENING", font("cabin-condensed", 24, 600), (246, 214, 130), sp=1)
    _star(d, 568, 34, 12, (255, 240, 190)), _star(d, 40, 110, 11, (255, 240, 190)), _star(d, 965, 32, 12, (255, 240, 190))
    out["ad_long2"] = _aged(im, 3)
    im = Image.new("RGB", (170, 160), (190, 28, 36))
    d = ImageDraw.Draw(im)
    text(d, (85, 40), "DRINK", font("cabin-condensed", 28, 700), (250, 236, 200), sp=3)
    text(d, (85, 84), "Bramble's", font("pacifico", 34), (255, 250, 236))
    text(d, (85, 130), "HOT GINGER", font("cabin-condensed", 26, 700), (250, 214, 110), sp=1)
    out["ad_sq1"] = _aged(im, 4)
    im = Image.new("RGB", (170, 160), (238, 232, 212))
    d = ImageDraw.Draw(im)
    text(d, (85, 34), "POST EARLY", font("cabin", 25, 700), (22, 58, 104), sp=1)
    _star(d, 85, 84, 30, (196, 26, 34), 5)
    text(d, (85, 134), "for Christmas", font("lobster", 26), (22, 58, 104))
    out["ad_sq2"] = _aged(im, 5)
    im = Image.new("RGB", (250, 262), (22, 74, 58))
    d = ImageDraw.Draw(im)
    d.rectangle([8, 8, 241, 253], outline=(240, 210, 130), width=4)
    text(d, (125, 48), "THE", font("limelight", 28), (240, 210, 130))
    text(d, (125, 88), "ALDERTON", font("limelight", 40), (250, 240, 214))
    text(d, (125, 136), "Carols by", font("lobster", 38), (240, 210, 130))
    text(d, (125, 176), "Candlelight", font("lobster", 38), (240, 210, 130))
    text(d, (125, 222), "NIGHTLY AT SEVEN", font("cabin-condensed", 24, 700), (250, 240, 214), sp=1)
    out["ad_rear"] = _aged(im, 6)
    return out


def interior_cards():
    out = {}
    for k, (bg, fg, a, b) in enumerate([((240, 232, 206), (150, 24, 30), "Whitlock's Mint Humbugs", "A TWIST IN EVERY POCKET"), ((26, 58, 96), (246, 236, 206), "Winter Lights on the River", "BOATS FROM WESTMINSTER PIER"),
                                       ((214, 168, 60), (44, 24, 12), "Oakes & Daughter, Hatters", "WARM HEADS SINCE 1888"), ((232, 226, 214), (24, 80, 54), "Hold tight, please!", "MERRY CHRISTMAS FROM YOUR CONDUCTOR")]):
        im = Image.new("RGB", (320, 80), bg)
        d = ImageDraw.Draw(im)
        text(d, (160, 29), a, fit(d, a, "lobster", 400, 292, 34), fg)
        text(d, (160, 62), b, fit(d, b, "cabin-condensed", 600, 280, 18, 1), fg, sp=1)
        out["card%d" % (k + 1)] = _aged(im, 10 + k)
    return out
