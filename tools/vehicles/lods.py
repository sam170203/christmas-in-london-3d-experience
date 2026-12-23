"""Low levels of detail: one mesh, at most three materials (paint_body, trim, emit_lights)."""
from vlib.lod import *

PB = ("paint_body", None)
T = lambda c: ("trim", c)
G = T(GLASS)
# what each region of the body shell turns into
LAB = {
    "car": dict(body=PB, door=PB, bonnet=PB, boot=PB, roof=T("#ece7d8"), under=T("#0b0b0c"), grille=T("#77797b"), ws=G, rw=G, dw=G, qw=G),
    "cab": dict(body=PB, d1=PB, d2=PB, bonnet=PB, boot=PB, bumper=T("#17181a"), under=T("#0b0b0c"), grille=T("#4c4e50"), ws=G, rw=G, w1=G, w2=G, w3=G, tail=("emit", "tail"), brake=("emit", "tail"), ind=T("#7a3a08"), rev=T("#9a9a98")),
    "bus": dict(body=PB, bonlid=PB, cream=T("#e9dcb4"), black=T("#0b0b0c"), under=T("#0a0a0a"), glass=("win", None), grille=T("#55575a")),
    "_t": dict(body=PB, door1=PB, door2=PB, bonnet=PB, boot=PB, clad=T("#17181a"), under=T("#0a0a0a"), glass=G, grille=T("#0c0c0d"), intake=T("#08080a"), dark=G, head=("emit", "head"), tail=("emit", "tail")),
    "bus_modern": dict(body=PB, band=T("#0c0e10"), glass=("win", None), under=T("#0a0a0a"), grille=T("#0c0c0d"), head=("emit", "head"), tail=("emit", "tail")),
}
HUB = {"car": "#e4dfd0", "bus": "#8c1018", "cab": "#a8abae", "bus_modern": "#8f9296"}


def lod(name, M, tx, level, target, win=None):
    lab = LAB.get(name, LAB["_t"])
    big = name.startswith("bus")
    wh = []
    for k, (p, R) in M.nodes.items():
        if k.startswith("wheel"):
            w = {"car": .14, "bus": .27 if k[6] == "F" else .5, "bus_modern": .30 if k[6] == "F" else .52}.get(name, .21)
            wh.append((p[0] - (np.sign(p[0]) * .10 if big and k[6] == "R" else 0), p[1], p[2], w, p[2] * (.56 if name != "car" else .55), HUB.get(name, "#8d9195")))
    # trim is thinned until it leaves the body shell its share; the shell then gets everything that is left
    share = .52 if level == 1 else .60
    pm, pt = (.16, .006) if level == 1 else (.50, .030)
    drop = ("emit_fairy", "emit_side") if level == 2 else ()
    for _ in range(12):
        L = make(M, tx, lab, level, 40, pm, pt, wh, win, drop=drop)
        rest = L.tris() - L.shell_tris
        if rest <= target * (1 - share):
            break
        pm, pt = pm * 1.18, pt * 1.25
    L = make(M, tx, lab, level, target - rest, pm, pt, wh, win, drop=drop)
    L.bake_ao(rays=48)
    L.info = M.info
    return L
