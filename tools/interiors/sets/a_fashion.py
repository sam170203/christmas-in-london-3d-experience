"""Fashion windows."""
from lib.core import *
from lib import mats as M, figure as F
from lib.props import build as B, soft as S, green as G, gifts as X, fashion as A
from .registry import window


def fig(kind='female', pose='stand', x=0, y=1, rot=0, st=None, skin=None, h=1.78, plate=None, headless=False, lift=0.0, dress=(), heel=.06):
    """Dressed mannequin: dress = functions(body) -> object."""
    b = F.Body(kind, pose, h, heel)
    if heel == 0:
        lift += .055
    obs = [F.mannequin(b, skin or M.plain('#d9cfc2', .35, coat=.4), headless, feet=heel > 0)]
    for d in dress:
        obs.append(d(b))
    g = group(obs, 'fig')
    p = F.base_plate(plate or M.metal('champagne', .2), .20)
    p.parent = g
    for o in obs:
        o.location.z += .012
    g.location = (x, y, st.fz(y) + lift)
    g.rotation_euler = (0, 0, math.radians(rot))
    return g


@window('win_01', 'Couture coats beneath cut-paper snow', ['luxury', 'fashion'], ['Pemberton & Vale', 'Marlow & Finch'], '#0b1626', exposure=1.0)
def couture():
    world((.010, .014, .030), 1)
    wall = M.paint('#152c48', .5, .15)
    st = B.Stage(M.lacquer('#07090d', .08), wall, ceil=M.plain('#05080f', .9))
    B.panelling(st, wall, 5, .0, gilt=M.metal('gold', .3))
    # light curtain against the panelling
    for x in np.linspace(-1.22, 1.22, 17):
        L = random.uniform(.7, 1.9)
        G.lights_along([(x, 2.28, 2.5), (x + .01, 2.28, 2.5 - L)], .085, .0042, '#ffc27a', 34, True, .003, int(x * 100) + 200)
    backdrop()
    ivory = M.wool('#e6dccb', '#c9bba3', 'boucle')
    camel = M.wool('#9c7148', '#6e4a2c', 'plain')
    red = M.wool('#86101a', '#4f080e', 'plain')
    blk = M.leather('#0b0a0a', .25)
    skin = M.plain('#e4dbcf', .3, coat=.5)
    fig('female', 'hip', -1.00, 1.30, 14, st, skin, 1.84, heel=0, dress=[
        lambda b: F.top(b, M.knit('#efe6d6', 1.4), hem=b.waist + .10, neck='roll', sleeves=False, ease=.003),
        lambda b: F.coat(b, camel, hem=.42, flare=.085, belt=camel, lapel='notch', seed=2, button=M.lacquer('#3a1d0c'), lining=M.satin('#5a2a16')),
        lambda b: F.boots(b, M.leather('#2b1509', .25))])
    fig('female', 'walk', .05, .90, -4, st, skin, 1.84, heel=0, dress=[
        lambda b: F.coat(b, red, hem=.26, flare=.17, belt=None, lapel='shawl', seed=5, db=True, k=10, fold=.035, button=M.metal('gold', .15), collar_mat=M.velvet('#3d060b'), lining=M.satin('#2a0508')),
        lambda b: F.top(b, M.knit('#1a0506', 1.4), hem=b.waist + .10, neck='roll', sleeves=False, ease=.003),
        lambda b: F.hat_worn(b, M.wool('#6e0c14'), 'beret'),
        lambda b: F.boots(b, blk)])
    fig('female', 'stand', 1.02, 1.40, -16, st, skin, 1.84, heel=0, dress=[
        lambda b: F.top(b, M.knit('#1a1a1c', 1.4), hem=b.waist + .10, neck='roll', sleeves=False, ease=.003),
        lambda b: F.coat(b, ivory, hem=.54, flare=.05, belt=None, lapel='notch', seed=8, db=False, button=M.metal('gold', .15), collar_mat=ivory, lining=M.satin('#d9cdb9')),
        lambda b: F.boots(b, blk)])
    lamps = [(-.42, .25, -1.0, 1.30, 150, 40), (-1.2, .35, -1.0, 1.30, 45, 44), (.75, .12, .05, .90, 130, 40), (-.35, .1, .05, .90, 34, 44), (.45, .3, 1.02, 1.40, 150, 40), (1.22, .35, 1.02, 1.40, 45, 44)]
    for x, y, tx, ty, p, a in lamps:
        spot((x, y, 2.57), (tx, ty, 1.42), p, WARM, a + 8, .75, .03)
    # paper snowflakes on threads, five depths
    rs = np.random.RandomState(4)
    ms = [M.paper('#f4efe4', .8, .3), M.paper('#e9dfcc', .8, .3), M.metal('champagne', .3)]
    pts = []
    tries = 0
    while len(pts) < 60 and tries < 6000:
        tries += 1
        x, y, z = rs.uniform(-1.3, 1.3), rs.uniform(.35, 2.2), 2.46 - 1.8 * rs.beta(1.0, 1.9)
        r = rs.choice([.04, .055, .085, .125, .17], p=[.34, .3, .2, .10, .06])
        if any(abs(x - a) < r + q + .015 and abs(z - c) < r + q + .015 for a, _, c, q in pts):
            continue
        if min(math.dist((x, y, z), (a[0], a[1], 2.57)) for a in lamps) < 1.15:
            continue
        if abs(x) > 1.0 and y < .9:
            continue
        if min(abs(x - .05), abs(x + 1.0), abs(x - 1.02)) < .30 + r and z < 2.02:
            continue
        pts.append((x, y, z, r))
    for i, (x, y, z, r) in enumerate(pts):
        o = X.snowflake(r, ms[rs.choice(3, p=[.6, .3, .1])], i)
        o.location = (x, y, z)
        o.rotation_euler = (rs.normal(0, .12), rs.uniform(0, 1), rs.normal(0, .5))
        X.hang(o, 2.6)
    navy, crm = M.wrap('#0e1d38', '#d9b566', 'thin'), M.wrap('#e9e0cf', '#caa04e', 'confetti')
    gold = M.satin('#b98a3a', .25)
    bur = M.satin('#7d0f1a')
    st.put(X.gift(.40, .34, .26, crm, bur, seed=1), -.50, .62, 12)
    st.put(X.gift(.24, .22, .15, navy, gold, seed=2), -.48, .60, -14, .262)
    st.put(X.gift(.26, .26, .24, navy, gold, seed=3), -.80, .42, 20)
    st.put(X.gift(.36, .30, .20, navy, gold, seed=4), .58, .55, -10)
    st.put(X.gift(.22, .22, .22, M.wrap('#7d0f1a', '#d9b566', 'dots'), gold, seed=5), .84, .36, 18)
    st.put(X.gift(.20, .20, .10, crm, bur, seed=6), .56, .54, 24, .203)
    st.put(A.handbag(.27, .20, .11, M.leather('#5c1016', .25)), 1.20, .55, -20)
    st.put(A.pump(M.lacquer('#8e0f18', .05), size=1.05), -1.16, .42, 24)
    st.put(A.pump(M.lacquer('#8e0f18', .05), size=1.05), -1.30, .46, 60)
    for i in range(26):
        o = X.snowflake(rs.uniform(.045, .09), ms[0], i % 12)
        y = rs.uniform(.12, 2.2)
        o.location = (rs.uniform(-1.4, 1.4), y, st.fz(y) + .006)
        o.rotation_euler = (pi / 2 + rs.normal(0, .06), rs.normal(0, .06), rs.uniform(0, 6))
    for x in (-1.3, -.45, .45, 1.3):
        spot((x, 1.98, 2.48), (x * .95, 2.36, .9), 55, kelvin(3300), 70, .9, .03)
        spot((x, 2.2, 2.45), (x * .6, .9, 1.4), 30, kelvin(4200), 60, .8, .04)
    area((0, -.3, .25), (0, 1.2, .9), (2.8, .3), 6, kelvin(3200))
    for s in (-1, 1):
        spot((s * .9, .06, 2.5), (s * 1.48, .5, 1.3), 42, kelvin(3300), 50, .9, .03)
    for x in (-.6, .7, -1.2, 1.2):
        spot((x, .1, 2.5), (x, .5, .3), 26, WARM, 44, .9, .03)
