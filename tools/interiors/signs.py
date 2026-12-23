"""Shop-sign atlas: 48 invented names, 512 x 96 cells, 4 x 12.
   R = coverage mask, G = distance to the letter edge (0.5 = edge, 1/16 px per step) for gilded bevels and halo light.
   python3 signs.py [--sheet out.png]"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt

SCRATCH = os.environ.get('INTERIORS_SCRATCH', '/tmp/christmas-in-london/interiors')
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CW, CH, COLS, SS = 512, 96, 4, 4


def font(name, weight=400, style='normal'):
    out = f'{SCRATCH}/fonts/{name}-{weight}-{style}.ttf'
    if not os.path.exists(out):
        from fontTools.ttLib import TTFont
        os.makedirs(os.path.dirname(out), exist_ok=True)
        f = TTFont(f'{SCRATCH}/fonts_npm/node_modules/@fontsource/{name}/files/{name}-latin-{weight}-{style}.woff2')
        f.flavor = None
        f.save(out)
    return out


# name, font, weight, tracking (em), tags, style, strapline, suggested letter colour, suggested fascia colour
GOLD, IVORY, BLACK = '#d9b46a', '#f4ecd9', '#14110f'
SIGNS = [
    ('PEMBERTON & VALE', 'cinzel', 600, .10, ['luxury', 'clothing'], 'plain', '', GOLD, '#0b1626'),
    ('Marlow & Finch', 'playfair-display', 500, .02, ['luxury', 'clothing'], 'plain', '', GOLD, '#17211c'),
    ('HAWTHORNE LANE', 'jost', 400, .22, ['highstreet', 'clothing'], 'plain', '', IVORY, '#1c1b1a'),
    ('Isolde Wren', 'cormorant-garamond', 500, .02, ['luxury', 'clothing'], 'plain', '', IVORY, '#2a1a20'),
    ('KESTREL ROW', 'syncopate', 700, .06, ['highstreet', 'clothing'], 'plain', '', IVORY, '#101215'),
    ('Tamsin & Blythe', 'dm-serif-display', 400, .01, ['highstreet', 'clothing'], 'plain', '', BLACK, '#e9dfd2'),
    ('FENELLA ASHBY', 'italiana', 400, .14, ['luxury', 'clothing', 'cashmere'], 'plain', '', GOLD, '#2c2a26'),
    ('Loom & Lantern', 'libre-caslon-text', 400, .01, ['clothing', 'cashmere'], 'strap', 'SCOTTISH KNITWEAR', IVORY, '#3a2a22'),
    ("HARTLEY'S TOYS", 'abril-fatface', 400, .05, ['toy'], 'stars', '', GOLD, '#7a0f16'),
    ('The Tin Soldier', 'rye', 400, .02, ['toy'], 'plain', '', GOLD, '#12305e'),
    ('Ashcombe & Rye', 'petit-formal-script', 400, .0, ['food', 'chocolate', 'luxury'], 'strap', 'CHOCOLATE MAKERS', GOLD, '#2a130c'),
    ('DELAFIELD', 'cinzel-decorative', 700, .08, ['food', 'chocolate', 'luxury'], 'strap', 'CHOCOLATIERS', GOLD, '#3a0f1c'),
    ('Whitlock & Daughters', 'im-fell-english-sc', 400, .02, ['book'], 'strap', 'BOOKSELLERS', GOLD, '#14281e'),
    ('CANDLEWICK BOOKS', 'old-standard-tt', 700, .10, ['book'], 'plain', '', IVORY, '#1b2438'),
    ('Rosalind Thorne', 'pinyon-script', 400, .0, ['beauty', 'luxury'], 'strap', 'PERFUMER', IVORY, '#6d3f45'),
    ('MAISON EVERLEIGH', 'bodoni-moda', 500, .12, ['beauty', 'luxury'], 'plain', '', GOLD, '#1a1416'),
    ('Larkspur & Sons', 'playfair-display', 700, .02, ['jewellery', 'luxury'], 'strap', 'JEWELLERS SINCE 1871', GOLD, '#0a1230'),
    ('ORRIN VALE', 'marcellus-sc', 400, .20, ['jewellery', 'luxury'], 'plain', '', GOLD, '#101a2c'),
    ('Thistlewood Hatters', 'libre-caslon-display', 400, .01, ['hats', 'clothing'], 'plain', '', IVORY, '#3b1418'),
    ('BRIAR & GLOVE', 'cormorant-sc', 600, .10, ['hats', 'clothing'], 'plain', '', GOLD, '#1d2a22'),
    ('Quillfeather Tea Co.', 'gilda-display', 400, .01, ['food', 'tea'], 'strap', 'FINE TEAS & CHINA', GOLD, '#123a34'),
    ('SINGLETON & BRAE', 'forum', 400, .10, ['food', 'tea'], 'plain', '', GOLD, '#22313a'),
    ('Pennywhistle & Rind', 'gloock', 400, .0, ['food', 'cheese'], 'strap', 'CHEESEMONGERS', IVORY, '#1c2f4a'),
    ('THE LARDER ROOM', 'josefin-sans', 600, .16, ['food', 'cheese', 'highstreet'], 'plain', '', IVORY, '#33402e'),
    ('Butterwick Patisserie', 'parisienne', 400, .0, ['food', 'patisserie', 'cafe'], 'plain', '', GOLD, '#4b6a72'),
    ('Clementine Bakehouse', 'lobster-two', 700, .0, ['food', 'patisserie', 'cafe'], 'plain', '', IVORY, '#7a3a1c'),
    ('Fern & Hellebore', 'cormorant-garamond', 600, .02, ['florist'], 'strap', 'FLOWERS', IVORY, '#24392c'),
    ('Posy Whitlow', 'tangerine', 700, .0, ['florist'], 'plain', '', IVORY, '#55434c'),
    ('EVERARD GAUNT', 'cinzel', 500, .16, ['watch', 'luxury'], 'strap', 'WATCHMAKERS  LONDON', GOLD, '#12201c'),
    ('Tidewell & Crane', 'sorts-mill-goudy', 400, .02, ['shoes', 'luxury'], 'strap', 'BOOT & SHOE MAKERS', GOLD, '#3a2114'),
    ('PADDLEFOOT', 'archivo-black', 400, .04, ['shoes', 'highstreet'], 'plain', '', IVORY, '#1a1c20'),
    ('Hearth & Holly', 'gloock', 400, .01, ['home', 'highstreet'], 'plain', '', IVORY, '#2f3d38'),
    ('MERIDEW HOME', 'montserrat', 300, .24, ['home', 'highstreet'], 'plain', '', BLACK, '#e4ddd2'),
    ('Pirouette', 'monsieur-la-doulaise', 400, .0, ['dance', 'luxury'], 'plain', '', IVORY, '#7b5560'),
    ('Cadenza & Co.', 'great-vibes', 400, .0, ['music'], 'strap', 'VIOLINS  PIANOS  SCORES', GOLD, '#2a1510'),
    ('INKLING & QUIRE', 'cormorant-sc', 700, .08, ['stationery', 'book'], 'plain', '', GOLD, '#1e2b45'),
    ('Bartholomew Cork', 'old-standard-tt', 400, .02, ['wine', 'food'], 'strap', 'WINE MERCHANT', GOLD, '#3a0d18'),
    ('THE GILDED STAG', 'almendra-sc', 400, .06, ['pub'], 'rules', '', GOLD, '#16251c'),
    ('The Lamplighter', 'unifrakturcook', 700, .02, ['pub'], 'plain', '', GOLD, '#2a1010'),
    ('THE ROBIN & CROWN', 'limelight', 400, .04, ['pub'], 'rules', '', GOLD, '#0f1e30'),
    ('Juniper & Thyme', 'playfair-display', 400, .02, ['restaurant'], 'plain', '', GOLD, '#202a26'),
    ('OSTERIA BELLWETHER', 'poiret-one', 400, .10, ['restaurant'], 'plain', '', IVORY, '#3a1512'),
    ('The Copper Kettle', 'kaushan-script', 400, .0, ['cafe'], 'plain', '', GOLD, '#1f3a33'),
    ('MILK & MARMALADE', 'josefin-sans', 700, .10, ['cafe', 'highstreet'], 'plain', '', IVORY, '#8a4a1e'),
    ('Winterbourne', 'bodoni-moda', 600, .04, ['department', 'luxury'], 'plain', '', GOLD, '#0e1f1a'),
    ('TREVANION', 'cinzel', 700, .24, ['department', 'luxury'], 'strap', 'OF REGENT STREET', GOLD, '#16161a'),
    ('juno & otto', 'outfit', 600, .02, ['highstreet', 'clothing'], 'plain', '', IVORY, '#c0392b'),
    ('DAPPLE', 'jost', 700, .30, ['highstreet', 'beauty', 'home'], 'plain', '', BLACK, '#d9c4b4'),
]


def line(d, s, f, track, cx, cy):
    """Tracked text centred on its visual box."""
    sp = track * f.size
    if track < .005:
        b = d.textbbox((0, 0), s, font=f)
        d.text((cx - (b[0] + b[2]) / 2, cy - (b[1] + b[3]) / 2), s, 255, font=f)
        return cx - (b[2] - b[0]) / 2, cx + (b[2] - b[0]) / 2
    xs, x = [], 0
    for i, c in enumerate(s):
        xs.append(x)
        k = f.getlength(s[i:i + 2]) - f.getlength(s[i + 1:i + 2]) if i + 1 < len(s) else f.getlength(c)
        x += k + sp
    w = x - sp
    b = d.textbbox((0, 0), s, font=f)
    for c, q in zip(s, xs):
        d.text((cx - w / 2 + q, cy - (b[1] + b[3]) / 2), c, 255, font=f)
    return cx - w / 2, cx + w / 2


def width(s, f, track):
    return f.getlength(s) + track * f.size * (len(s) - 1)


def sign(spec):
    name, fn, wt, tr, tags, style, strap, *_ = spec
    im = Image.new('L', (CW * SS, CH * SS), 0)
    d = ImageDraw.Draw(im)
    path = font(fn, wt)
    maxw = CW * SS * (.90 if style == 'plain' or strap else .78)
    maxh = CH * SS * (.60 if strap else .76)
    size = 40
    while True:
        f = ImageFont.truetype(path, size)
        b = d.textbbox((0, 0), name, font=f)
        if width(name, f, tr) > maxw or b[3] - b[1] > maxh or size > 330:
            break
        size += 2
    f = ImageFont.truetype(path, size - 2)
    cy = CH * SS * (.39 if strap else .5)
    x0, x1 = line(d, name, f, tr, CW * SS / 2, cy)
    if strap:
        sf = ImageFont.truetype(font('jost', 500) if style != 'x' else path, int(CH * SS * .135))
        a, b_ = line(d, strap, sf, .30, CW * SS / 2, CH * SS * .865)
        y = CH * SS * .865
        L = min(CW * SS * .12, a - CW * SS * .06)
        for sx, e in ((a - CW * .06 * SS / 2, -1), (b_ + CW * .06 * SS / 2, 1)):
            if L > 40:
                d.rectangle(sorted((sx, sx + e * L))[:1] + [y - 3] + sorted((sx, sx + e * L))[1:] + [y + 3], fill=255)
    if style in ('stars', 'rules'):
        for e, x in ((-1, x0), (1, x1)):
            c = x + e * CW * SS * .055
            if style == 'stars':
                p = []
                for i in range(10):
                    r = CH * SS * (.17 if i % 2 == 0 else .068)
                    a = -np.pi / 2 + i * np.pi / 5
                    p.append((c + r * np.cos(a), CH * SS / 2 + r * np.sin(a)))
                d.polygon(p, fill=255)
            else:
                r = CH * SS * .085
                y = CH * SS / 2
                d.polygon([(c, y - r * 1.5), (c + r, y), (c, y + r * 1.5), (c - r, y)], fill=255)
    big = np.asarray(im)
    m = np.asarray(im.resize((CW, CH), Image.LANCZOS))
    ins = big > 127
    sd = (distance_transform_edt(ins) - distance_transform_edt(~ins)) / SS
    sd = np.asarray(Image.fromarray(sd.astype(np.float32)).resize((CW, CH), Image.BOX))
    return m, np.clip(128 + sd * 16, 0, 255).astype(np.uint8)


def main():
    rows = -(-len(SIGNS) // COLS)
    A = np.zeros((rows * CH, COLS * CW, 3), np.uint8)
    out = []
    for i, s in enumerate(SIGNS):
        m, g = sign(s)
        x, y = (i % COLS) * CW, (i // COLS) * CH
        A[y:y + CH, x:x + CW, 0] = m
        A[y:y + CH, x:x + CW, 1] = g
        cols = np.where(m.max(0) > 40)[0]
        out.append(dict(id=i, name=s[0], tags=s[4], col=i % COLS, row=i // COLS, extent=[round(int(cols[0]) / CW, 4), round(int(cols[-1] + 1) / CW, 4)], letter=s[7], fascia=s[8]))
    os.makedirs(f'{REPO}/public/textures', exist_ok=True)
    Image.fromarray(A).save(f'{REPO}/public/textures/signs.webp', lossless=True, quality=100, method=6)
    json.dump(dict(texture='signs.webp', cols=COLS, rows=rows, cell=[CW, CH], channels='R mask, G distance: (g - 0.502) * 16 = pixels inside the letter edge', signs=out), open(f'{REPO}/public/textures/signs.json', 'w'), indent=0, ensure_ascii=False)
    if '--sheet' in sys.argv:
        B = np.zeros((rows * CH, COLS * CW, 3), np.uint8)
        for i, s in enumerate(SIGNS):
            x, y = (i % COLS) * CW, (i // COLS) * CH
            h = lambda c: np.array([int(c[k:k + 2], 16) for k in (1, 3, 5)], float)
            a = A[y:y + CH, x:x + CW, :1] / 255.
            B[y:y + CH, x:x + CW] = h(s[8]) * (1 - a) + h(s[7]) * a
        Image.fromarray(B).save(sys.argv[sys.argv.index('--sheet') + 1])
    print(len(SIGNS), 'signs', os.path.getsize(f'{REPO}/public/textures/signs.webp') // 1024, 'KB')


if __name__ == '__main__':
    main()
