"""Scene-linear render -> glow -> exposure -> sRGB webp + depth webp, plus the numbers for windows.json."""
import math
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, median_filter, minimum_filter


def enc(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)


def glow(a, amount=.10, thresh=.9, scale=1.0):
    """Lens glow around fairy lights and flames (energy-limited so faces never wash out)."""
    lum = a.max(-1, keepdims=True)
    hot = a * np.clip((lum - thresh) / np.maximum(lum, 1e-6), 0, 1)
    hot = np.minimum(hot, 14)
    out = np.zeros_like(a)
    for s, w in ((1.6, .42), (4.5, .30), (13, .18), (38, .10)):
        out += w * np.stack([gaussian_filter(hot[..., i], s * scale) for i in range(3)], -1)
    return a + amount * out * 6


def shoulder(x, k=.72):
    """Linear to k, then rolls off to 1."""
    return np.where(x < k, x, k + (1 - k) * (1 - np.exp(-(x - k) / (1 - k))))


def finish(lin, exposure=1.0, glow_amt=.10, white=None, scale=1.0, sat=1.0, pct=98.0):
    """Returns (srgb uint8, intensity, avg linear rgb of the emitted light)."""
    a = glow(np.maximum(lin, 0) * exposure, glow_amt, scale=scale)
    if sat != 1.0:
        g = (a * [.2126, .7152, .0722]).sum(-1, keepdims=True)
        a = np.maximum(g + (a - g) * sat, 0)
    # 98th percentile, unless a wall of fairy lights would push everything else into the dark
    m = a.max(-1)
    w = white or float(min(np.percentile(m, pct), 12 * np.percentile(m, 75)))
    n = a / w
    # hue-preserving roll-off with a little desaturation in the hottest parts
    m = n.max(-1, keepdims=True)
    s = shoulder(m)
    c = n * (s / np.maximum(m, 1e-6))
    c = c + (s - c) * np.clip((m - 1.2) / 8, 0, .55)
    avg = np.minimum(a, 6 * w).mean((0, 1))
    return (enc(c) * 255 + .5).astype(np.uint8), w, avg


def depth8(d, smooth=True):
    """Despeckle, favour the nearest surface at edges by one pixel, quantise."""
    if smooth:
        d = median_filter(d, 3)
        d = minimum_filter(d, 3)
        d = median_filter(d, 3)
    return (np.clip(d, 0, 1) * 255 + .5).astype(np.uint8)


BOXES = {3.2: (3.2, 2.6, 2.36, .16, .28, .10), 1.2: (1.2, 2.0, 2.95, .14, .06, .30)}      # w, h, back, taper, rake, drop


def box_depth(H, W, opening_w):
    """Depth of the empty tapered set at every pixel."""
    w, h, back, taper, rake, drop = BOXES[opening_w]
    x = np.abs((np.arange(W) + .5) / W - .5)[None] * w
    y = (1 - (np.arange(H) + .5) / H)[:, None] * h
    return np.minimum(np.minimum((w / 2 - x) / taper * back, y / rake * back), np.minimum((h - y) / drop * back, back)).astype(np.float32)


def pack_depth(d8, opening_w=3.2, depth=2.4, tmax=.34, rear=None):
    """R depth, G local thickness of free-standing things (from their width; 255 = part of the walls), B free-cone ratio.
    See relief.glsl."""
    import cv2
    H, W = d8.shape
    D = d8.astype(np.float32) / 255 * depth
    wall = D > box_depth(H, W, opening_w) - .11
    # thickness: the widest disc of 'nearer than its surroundings' a pixel belongs to
    s = cv2.resize(D, (W // 2, H // 2), interpolation=cv2.INTER_NEAREST)
    px = opening_w / s.shape[1]
    T = np.full_like(s, .02)
    alive = np.ones_like(s, bool)
    for r in (1, 2, 3, 4, 6, 8, 11, 15, 20, 26):
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        c = cv2.morphologyEx(cv2.copyMakeBorder(s, r + 1, r + 1, r + 1, r + 1, cv2.BORDER_REPLICATE), cv2.MORPH_CLOSE, k)[r + 1:-r - 1, r + 1:-r - 1]
        alive &= (c - s) < .10
        T[alive] = min(2.1 * (r + 1) * px, tmax)
    T = cv2.dilate(T, np.ones((3, 3), np.uint8))
    T = cv2.resize(T, (W, H), interpolation=cv2.INTER_NEAREST)
    if rear is not None:                    # never thicker than the thing really is
        R = cv2.dilate(rear.astype(np.float32), np.ones((3, 3), np.uint8)) * depth
        t = np.where(R > 0, np.maximum(R - D, .012), .03)
        # a big gap means a second object stands behind this one: borrow the thickness from the nearest honest pixel of the same surface
        bad = (t > .42) | wall
        _, lab = cv2.distanceTransformWithLabels(bad.astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        good = np.zeros(lab.max() + 1, np.int64)
        idx = np.flatnonzero(~bad)
        good[lab.ravel()[idx]] = idx
        near_ = good[lab]
        same = np.abs(D.ravel()[near_] - D) < .15
        t = np.where(bad, np.where(same, t.ravel()[near_], .10), t)
        T = np.minimum(T, t)
    G = np.round(T / .5 * 255 / 4) * 4
    G[wall] = 255
    # cone ratios on a coarse grid, conservative
    f = 4
    hh, ww = H // f, W // f
    B = np.where(wall, 9.0, D)[:hh * f, :ww * f].reshape(hh, f, ww, f)
    near, far = B.min((1, 3)), np.minimum(B.max((1, 3)), depth)
    cp = opening_w / ww
    C = np.full((hh, ww), 2.0, np.float32)
    R = int(1.15 / cp)
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            q = math.hypot(dx, dy)
            if q == 0 or q > R or (q > 24 and (dx % 2 or dy % 2)):
                continue
            y0, y1, x0, x1 = max(0, -dy), min(hh, hh - dy), max(0, -dx), min(ww, ww - dx)
            if y1 <= y0 or x1 <= x0:
                continue
            nq = near[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
            dd = far[y0:y1, x0:x1] - nq
            v = max(q - 1.42 - (1 if q > 24 else 0), 0) * cp / np.maximum(dd, 1e-3)
            t = C[y0:y1, x0:x1]
            np.minimum(t, np.where(dd > .004, v, 2.0), out=t)
    b = np.floor(np.sqrt(np.clip(C / 2, 0, 1)) * 255 / 8) * 8
    b = np.kron(b, np.ones((f, f), np.float32))
    return np.stack([d8, G.astype(np.uint8), b.astype(np.uint8)], -1)


def half(img):
    im = Image.fromarray(img)
    return im.resize((im.width // 2, im.height // 2), Image.LANCZOS if img.ndim == 3 else Image.NEAREST)
