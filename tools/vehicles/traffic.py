"""Everyday London traffic: saloon, hatch, suv, van. Generic modern shapes, no marque."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from PIL import Image, ImageDraw
from vlib.geo import *
from vlib.sdf import *
from vlib.kit import *
from vlib.model import Model, lin
from vlib import tex

rp = rpoly
SPEC = {
    "saloon": dict(
        L=4.68, W=1.83, H=1.45, WF=-1.445, WR=1.405, RT=.338, track=.785, tw=.235, rim=.248, paint="#2b3138", plate="LN74 KVE",
        T=[(-2.4, .69), (-2.18, .775), (-1.85, .845), (-1.4, .898), (-.95, .940), (-.2, .940), (.8, .965), (1.5, 1.010), (1.95, 1.045), (2.2, 1.050), (2.4, 1.03)],
        PW=[(-2.4, .70), (-2.1, .815), (-1.7, .885), (-1.1, .908), (0, .912), (1.0, .910), (1.7, .885), (2.1, .825), (2.4, .74)],
        S=[(.10, -.10), (.22, -.045), (.34, -.018), (.50, -.014), (.62, -.016), (.70, .000), (.76, -.004), (.86, -.022), (.96, -.050), (1.05, -.085)],
        YF=[(.12, -2.20), (.24, -2.285), (.42, -2.325), (.62, -2.325), (.76, -2.285), (.86, -2.19), (.98, -2.02)],
        YR=[(.15, 2.18), (.28, 2.275), (.50, 2.325), (.70, 2.310), (.88, 2.270), (1.04, 2.265), (1.15, 2.24)],
        BOT=[(-2.4, .20), (-1.8, .185), (1.8, .195), (2.4, .27)], pf=.27, pr=.22,
        ROOF=[(-.9, 1.15), (-.45, 1.325), (-.05, 1.415), (.35, 1.445), (.8, 1.425), (1.2, 1.355), (1.6, 1.24), (2.0, 1.10)], crown=.050,
        GHW=[(.85, .835), (.95, .806), (1.10, .745), (1.25, .672), (1.38, .592), (1.5, .50)], GPL=[(-1.2, -.06), (-.5, -.012), (.2, 0), (1.0, -.014), (1.7, -.085), (2.1, -.15)],
        ws=(-1.075, .92, 1.66, .20), rw=(1.80, .98, 2.05, .16), roof_r=.075, arch=.372,
        W1=[(-.770, .962), (.180, .978), (.215, 1.368), (-.030, 1.352), (-.330, 1.258)], W2=[(.268, .980), (1.110, 1.000), (1.330, 1.030), (1.040, 1.268), (.720, 1.352), (.300, 1.370)],
        D1=[(-.905, .28), (.225, .28), (.235, .97), (.258, 1.392), (-.040, 1.378), (-.360, 1.272), (-.88, .93)], D2=[(.225, .28), (.98, .28), (1.18, .62), (1.240, .98), (1.38, 1.03), (1.075, 1.288), (.73, 1.378), (.258, 1.392), (.235, .97)],
        ws2=[(-.665, .955), (.665, .955), (.520, 1.335), (-.520, 1.335)], rw2=[(-.590, 1.035), (.590, 1.035), (.480, 1.320), (-.480, 1.320)],
        head=[(.470, .665), (.640, .650), (.900, .715), (.900, .800), (.700, .790), (.480, .745)], tail=[(.300, .850), (.90, .815), (.90, .945), (.700, .955), (.300, .925)],
        grille=[(-.360, .520), (.360, .520), (.440, .660), (.420, .745), (-.420, .745), (-.440, .660)], intake=[(-.72, .260), (.72, .260), (.62, .400), (-.62, .400)],
        boot=[(-.640, .640), (.640, .640), (.690, .985), (-.690, .985)], bonnet=(.74, .62, -2.10, -1.02), seats=[(-.38, -.05), (.38, -.05)], bench=(.98, .40), seat_z=.50, dash=(-.70, .84), steer=(-.40, .80), eye=(-.38, .10, 1.17), spokes=(5, .15, True)),
    "hatch": dict(
        L=4.02, W=1.75, H=1.48, WF=-1.215, WR=1.315, RT=.312, track=.745, tw=.205, rim=.212, paint="#17406b", plate="EK23 WRN",
        T=[(-2.1, .62), (-1.88, .715), (-1.6, .815), (-1.2, .895), (-.85, .955), (-.1, .955), (.8, .985), (1.4, 1.02), (1.8, 1.03), (2.1, 1.02)],
        PW=[(-2.1, .66), (-1.8, .775), (-1.4, .850), (-.9, .868), (0, .872), (.9, .872), (1.4, .862), (1.75, .815), (2.05, .735)],
        S=[(.10, -.10), (.22, -.042), (.34, -.016), (.50, -.012), (.62, -.012), (.72, .000), (.80, -.004), (.90, -.024), (1.0, -.052), (1.08, -.085)],
        YF=[(.12, -1.89), (.24, -1.965), (.42, -1.998), (.60, -1.985), (.74, -1.925), (.86, -1.80), (1.0, -1.62)],
        YR=[(.15, 1.88), (.28, 1.965), (.48, 2.000), (.70, 1.985), (.92, 1.930), (1.05, 1.885), (1.2, 1.82)],
        BOT=[(-2.1, .20), (-1.6, .180), (1.5, .190), (2.1, .28)], pf=.25, pr=.20,
        ROOF=[(-.8, 1.17), (-.40, 1.350), (0, 1.445), (.35, 1.475), (.8, 1.462), (1.25, 1.420), (1.6, 1.360), (1.9, 1.29)], crown=.050,
        GHW=[(.88, .805), (.98, .776), (1.12, .722), (1.27, .655), (1.40, .582), (1.52, .50)], GPL=[(-1.1, -.06), (-.4, -.012), (.2, 0), (.9, -.010), (1.4, -.050), (1.9, -.125)],
        ws=(-.985, .955, 1.48, .19), rw=(1.90, 1.0, .62, .17), roof_r=.075, arch=.355,
        W1=[(-.700, .998), (.180, 1.010), (.205, 1.398), (.040, 1.392), (-.270, 1.285)], W2=[(.255, 1.012), (1.000, 1.035), (1.090, 1.345), (.900, 1.382), (.290, 1.400)],
        W3=[(1.080, 1.055), (1.440, 1.115), (1.400, 1.270), (1.150, 1.330)],
        D1=[(-.815, .28), (.215, .28), (.215, 1.0), (.245, 1.420), (.030, 1.415), (-.300, 1.300), (-.79, .97)], D2=[(.215, .28), (.90, .28), (1.040, .66), (1.060, 1.03), (1.130, 1.360), (.91, 1.405), (.245, 1.420), (.215, 1.0)],
        ws2=[(-.640, .995), (.640, .995), (.510, 1.375), (-.510, 1.375)], rw2=[(-.560, 1.060), (.560, 1.060), (.480, 1.350), (-.480, 1.350)],
        head=[(.440, .610), (.600, .575), (.830, .650), (.845, .800), (.700, .790), (.470, .690)], tail=[(.560, .740), (.86, .720), (.86, 1.010), (.640, 1.010)],
        grille=[(-.380, .560), (.380, .560), (.400, .610), (.370, .655), (-.370, .655), (-.400, .610)], intake=[(-.60, .270), (.60, .270), (.52, .480), (-.52, .480)],
        boot=[(-.560, .560), (.560, .560), (.620, .80), (.600, 1.38), (-.600, 1.38), (-.620, .80)], bonnet=(.70, .60, -1.80, -.92), seats=[(-.36, -.04), (.36, -.04)], bench=(.90, .42), seat_z=.52, dash=(-.62, .87), steer=(-.36, .83), eye=(-.36, .08, 1.20), spokes=(5, .15, False)),
    "suv": dict(
        L=4.62, W=1.90, H=1.68, WF=-1.375, WR=1.330, RT=.366, track=.800, tw=.240, rim=.240, paint="#c9ccce", plate="GF72 OZB",
        T=[(-2.4, .80), (-2.15, .900), (-1.85, .990), (-1.4, 1.050), (-1.0, 1.095), (-.2, 1.085), (.8, 1.105), (1.5, 1.140), (2.0, 1.150), (2.4, 1.14)],
        PW=[(-2.4, .74), (-2.1, .850), (-1.7, .925), (-1.1, .942), (0, .945), (1.0, .944), (1.6, .930), (2.0, .880), (2.35, .79)],
        S=[(.14, -.09), (.26, -.040), (.40, -.014), (.58, -.012), (.74, -.014), (.84, .000), (.92, -.004), (1.02, -.024), (1.12, -.052), (1.2, -.085)],
        YF=[(.18, -2.16), (.30, -2.245), (.50, -2.295), (.75, -2.300), (.90, -2.260), (1.0, -2.17), (1.12, -2.0)],
        YR=[(.20, 2.18), (.34, 2.265), (.55, 2.300), (.80, 2.290), (1.02, 2.235), (1.2, 2.18), (1.35, 2.11)],
        BOT=[(-2.4, .27), (-1.8, .245), (1.7, .250), (2.4, .35)], pf=.25, pr=.20,
        ROOF=[(-.9, 1.33), (-.50, 1.520), (-.1, 1.620), (.3, 1.660), (.8, 1.655), (1.4, 1.615), (1.8, 1.560), (2.1, 1.50)], crown=.050,
        GHW=[(1.0, .880), (1.10, .850), (1.25, .795), (1.42, .725), (1.56, .650), (1.70, .555)], GPL=[(-1.2, -.06), (-.5, -.012), (.2, 0), (1.0, -.008), (1.6, -.045), (2.1, -.115)],
        ws=(-1.130, 1.09, 1.30, .20), rw=(2.13, 1.13, .60, .18), roof_r=.085, arch=.425,
        W1=[(-.820, 1.135), (.180, 1.145), (.205, 1.572), (.020, 1.565), (-.330, 1.448)], W2=[(.255, 1.147), (1.090, 1.165), (1.150, 1.535), (.900, 1.562), (.290, 1.575)],
        W3=[(1.170, 1.185), (1.660, 1.240), (1.600, 1.430), (1.230, 1.515)],
        D1=[(-.925, .36), (.215, .36), (.215, 1.14), (.245, 1.600), (.010, 1.592), (-.360, 1.468), (-.90, 1.10)], D2=[(.215, .36), (.92, .36), (1.120, .80), (1.140, 1.16), (1.195, 1.548), (.91, 1.588), (.245, 1.600), (.215, 1.14)],
        ws2=[(-.720, 1.140), (.720, 1.140), (.580, 1.555), (-.580, 1.555)], rw2=[(-.620, 1.190), (.620, 1.190), (.545, 1.510), (-.545, 1.510)],
        head=[(.480, .790), (.640, .775), (.900, .825), (.910, .920), (.720, .920), (.490, .870)], tail=[(.480, .960), (.92, .930), (.92, 1.070), (.680, 1.085), (.480, 1.060)],
        grille=[(-.420, .600), (.420, .600), (.470, .760), (.430, .880), (-.430, .880), (-.470, .760)], intake=[(-.66, .330), (.66, .330), (.58, .480), (-.58, .480)],
        boot=[(-.620, .640), (.620, .640), (.690, .90), (.660, 1.54), (-.660, 1.54), (-.690, .90)], bonnet=(.78, .68, -2.13, -1.06), seats=[(-.40, -.02), (.40, -.02)], bench=(.98, .44), seat_z=.66, dash=(-.74, 1.00), steer=(-.40, .97), eye=(-.40, .12, 1.36), spokes=(10, .085, False), clad=True),
    "van": dict(
        L=5.34, W=2.02, H=2.32, WF=-1.720, WR=1.480, RT=.345, track=.860, tw=.225, rim=.215, paint="#20443a", plate="WX21 HJT",
        T=[(-2.75, .88), (-2.50, .985), (-2.2, 1.090), (-1.9, 1.170), (-1.6, 1.22), (0, 1.25), (2.75, 1.25)],
        PW=[(-2.75, .78), (-2.45, .895), (-2.1, .965), (-1.6, .998), (-1.0, 1.005), (2.3, 1.005), (2.55, .995), (2.8, .97)],
        S=[(.14, -.07), (.28, -.030), (.45, -.010), (.62, -.008), (.70, -.012), (.80, .000), (1.1, .000), (1.4, -.004)],
        YF=[(.18, -2.55), (.32, -2.630), (.52, -2.660), (.80, -2.650), (.96, -2.590), (1.08, -2.48), (1.2, -2.3)],
        YR=[(.20, 2.62), (.36, 2.660), (.52, 2.660), (.60, 2.635), (2.0, 2.625), (2.4, 2.60)],
        BOT=[(-2.75, .27), (-2.1, .240), (2.2, .260), (2.75, .33)], pf=.24, pr=.05,
        ROOF=[(-1.9, 1.88), (-1.45, 2.105), (-1.05, 2.235), (-.6, 2.295), (0, 2.315), (1.6, 2.312), (2.4, 2.285), (2.8, 2.25)], crown=.045,
        GHW=[(1.0, 1.000), (1.25, .994), (1.55, .972), (1.85, .945), (2.10, .918), (2.4, .88)], GPL=[(-2.4, -.10), (-1.7, -.030), (-1.1, 0), (2.4, 0), (2.8, -.02)],
        ws=(-2.030, 1.20, .92, .22), rw=(2.632, 1.25, .025, .03), roof_r=.12, arch=.410,
        W1=[(-1.700, 1.265), (-.760, 1.265), (-.740, 1.860), (-1.020, 1.860), (-1.300, 1.740)],
        D1=[(-1.330, .40), (-1.250, .36), (-.690, .36), (-.690, 1.3), (-.680, 1.930), (-1.030, 1.930), (-1.350, 1.790), (-1.780, 1.22), (-1.300, .82)], D2=[(-.600, .40), (.640, .40), (.640, 2.06), (-.600, 2.06)],
        ws2=[(-.800, 1.245), (.800, 1.245), (.690, 1.985), (-.690, 1.985)], rw2=None,
        head=[(.560, .870), (.700, .830), (.930, .860), (.950, 1.060), (.800, 1.050), (.600, .960)], tail=[(.865, .800), (1.05, .800), (1.05, 1.260), (.880, 1.260)],
        grille=[(-.440, .700), (.440, .700), (.490, .800), (.450, .905), (-.450, .905), (-.490, .800)], intake=[(-.62, .340), (.62, .340), (.56, .500), (-.56, .500)],
        boot=[(-.840, .560), (.840, .560), (.830, 2.06), (-.830, 2.06)], bonnet=(.80, .74, -2.48, -1.98), seats=[(-.46, -.90), (.46, -.90)], bench=None, seat_z=.98, dash=(-1.52, 1.27), steer=(-.46, 1.24), eye=(-.46, -.82, 1.72), spokes=(8, .10, False), clad=True),
}


VRW = rrect(.16, 1.42, .76, 1.90, .06)


def body_fn(p):
    pr = {k: prof(p[k], s) for k, s in dict(T=.09, PW=.12, S=.020, YF=.045, YR=.045, BOT=.10, ROOF=.13, GHW=.05, GPL=.12).items()}
    hw = p["W"] / 2
    zb = p["ws"][1]

    def f(x, y, z):
        ax = np.abs(x)
        q = ax / (hw - .06)
        nose = sstep(-y, -p["bonnet"][3] - .1, -p["bonnet"][3] + .5)
        bon = (.018 * (1 - sstep(ax, p["bonnet"][1] - .12, p["bonnet"][1] + .04)) + .010 * bump(ax, hw * .86, .09)) * nose       # raised bonnet panel, wing crest
        top = z - (pr["T"](y) - .055 * q ** 2.6 + bon)
        side = ax - (pr["PW"](y) + pr["S"](z))
        d = smax(side, top, .055)
        d = smax(d, pr["YF"](z) + p["pf"] * q ** 3 - y, .085)
        d = smax(d, y - (pr["YR"](z) - p["pr"] * q ** 3.2), .070)
        d = smax(d, pr["BOT"](y) - z, .05)
        for wy in (p["WF"], p["WR"]):
            r = np.hypot(y - wy, z - p["RT"])
            d = d - .018 * bump(r, p["arch"] + .006, .042) * sstep(ax, hw - .22, hw - .10)
        y0, z0, k, c = p["ws"]
        w = y0 + (z - z0) * k + c * (ax / (hw - .15)) ** 2.4 - y
        y1, z1, k1, c1 = p["rw"]
        rw = y - (y1 - (z - z1) * k1 - c1 * (ax / (hw - .15)) ** 2.6)
        rf = z - (pr["ROOF"](y) - p["crown"] * (ax / (hw - .22)) ** 2.3)
        g = smax(ax - (pr["GHW"](z) + pr["GPL"](y)), rf, p["roof_r"])
        g = smax(g, w / np.sqrt(1 + k * k), .060)
        g = smax(g, rw / np.sqrt(1 + k1 * k1), .065)
        g = smax(g, zb - .25 - z, .02)
        return smin(d, g, .028)
    return f


def cut_shell(name, p, B):
    s = Shell(B)
    hw, H = p["W"] / 2, p["H"]
    s.cut("void", lambda P: np.minimum(*[np.where(P[:, 0] > hw - .36, np.hypot(P[:, 1] - y, P[:, 2] - p["RT"]) - p["arch"], .5) for y in (p["WF"], p["WR"])]))
    zg = p["ws"][1] - .04
    s.cut("glass", pfront(rp(p["ws2"], .06), lambda P: (P[:, 1] < .3) & (P[:, 2] > zg)))
    if p["rw2"]:
        s.cut("glass", pfront(rp(p["rw2"], .06), lambda P: (P[:, 1] > .8) & (P[:, 2] > zg)))
    for k in ("W1", "W2", "W3"):
        if k in p:
            s.cut("glass", pside(rp(p[k], .03)))
    if name == "van":
        s.cut("dark", pfront(VRW, lambda P: (P[:, 1] > 2.3) & (P[:, 0] > .1)))
    fr = lambda P: P[:, 1] < p["WF"] - .25
    re = lambda P: P[:, 1] > p["WR"] + (.45 if name != "van" else .8)
    s.cut("head", pfront(rp(p["head"], .03), fr), "body")
    s.cut("tail", pfront(rp(p["tail"], .025), re), "body")
    s.cut("grille", pfront(rp(p["grille"], .03), fr), "body")
    s.cut("intake", pfront(rp(p["intake"], .04), fr), "body")
    if p.get("clad"):
        zc = .50 if name == "suv" else .56
        s.cut("clad", lambda P: np.where(P[:, 2] < zc + .3, np.minimum(P[:, 2] - zc + .06 * (np.abs(P[:, 1]) < 1.0), np.where(P[:, 0] > hw - .3, np.minimum(np.hypot(P[:, 1] - p["WF"], P[:, 2] - p["RT"]), np.hypot(P[:, 1] - p["WR"], P[:, 2] - p["RT"])) - p["arch"] - .055, .5)), .5), "body")
    else:
        s.cut("clad", lambda P: P[:, 2] - .262 - .02 * (np.abs(P[:, 1]) > 1.8), "body")
    s.cut("door1", pside(rp(p["D1"], .04), .5), "body")
    s.cut("door2", pside(rp(p["D2"], .04), .5), "body")
    a, b, y0, y1 = p["bonnet"]
    s.cut("bonnet", ptop(rp([(-b, y0 - .5), (b, y0 - .5), (b + .02, y0 + .3), (a, y1), (-a, y1), (-b - .02, y0 + .3)], [0, 0, .1, .05, .05, .1]), lambda P: (P[:, 1] < p["WF"] + .8) & (P[:, 2] > p["T"][1][1] - .02)), "body")
    s.cut("boot", pfront(rp(p["boot"], .05), re), "body")
    s.cut("under", lambda P: P[:, 2] - np.interp(P[:, 1], [q[0] for q in p["BOT"]], [q[1] for q in p["BOT"]]) - .012, ["body", "clad"])
    return s


def build(name):
    p = SPEC[name]
    hw, L, RT = p["W"] / 2, p["L"], p["RT"]
    van = name == "van"
    M = Model(name, dict(paint_body=dict(c=p["paint"], r=.17), glass_body=dict(a=.42), trim_print=dict(c=(1, 1, 1), r=.35), trim_decal=dict(c=(1, 1, 1), r=.35, mask=.5)))
    B = Body(body_fn(p), (-hw - .1, -L / 2 - .1, .10), (hw + .1, L / 2 + .1, p["H"] + .08), .0175)
    M.B = B
    s = M.shell = cut_shell(name, p, B)
    side, front, rear = (lambda y, z: B.side(y, z)), (lambda x, z: B.front(x, z)), (lambda x, z: B.rear(x, z))
    T = dict(tol=.0019, nw=.009, gap=.005, depth=.013)
    M.add([s.panel(n, **T) for n in ("body", "door1", "door2", "bonnet", "boot")], "paint_body")
    M.add(s.panel("clad", **{**T, "tol": .003, "nw": .02}), "trim", c="#17181a")
    M.add(s.panel("under", tol=.006, lips=False), "trim", c="#0a0a0a")
    g = s.panel("glass", tol=.0015, nw=.02, lips=False)
    g.V -= g.N * .005
    M.add(g, "glass_body")
    # black window surrounds; bright line under the side glass on the saloon and suv
    for k, pl, m in (("ws2", front, 0), ("rw2", rear, 0), ("W1", side, 1), ("W2", side, 1), ("W3", side, 1)):
        if p.get(k):
            po = rp(p[k], .06 if k in ("ws2", "rw2") else .03)
            M.add((both if m else (lambda g: g))(gasket(po, pl, B, .024, .005, .05, tol=.0014)), "rubber")
            if k in ("ws2",):
                M.add(gasket(offset2(po, -.022), pl, B, .034, .002, .05, tol=.0014, lift=-.005), "trim_gloss", c="#060607")
    if not van:
        w1, w2 = A(p["W1"]), A(p["W2"])
        z0 = lambda y: np.interp(y, [w1[0, 0], w1[1, 0], w2[0, 0], w2[1, 0]], [w1[0, 1], w1[1, 1], w2[0, 1], w2[1, 1]]) - .016
        yy = np.linspace(w1[0, 0] - .03, w2[1, 0] + .04, 16)
        P = side(yy, z0(yy))
        M.add(both(strip(P, B.normal(P), .012, .006, tol=.001)), "metal_chrome")
        # gloss-black B pillar
        z = np.linspace(w1[1, 1] + .01, w1[2, 1] - .015, 4)
        P = side(np.interp(z, [w1[1, 1], w1[2, 1]], [(w1[1, 0] + w2[0, 0]) / 2, (w1[2, 0] + w2[-1, 0]) / 2]), z)
        M.add(both(strip(P, B.normal(P), .056, .004)), "trim_gloss", c="#070708")
    arches(M, B, [(p["WF"], RT, p["arch"]), (p["WR"], RT, p["arch"])], hw - .36, hw - .025, lipmat=None)
    # ---- lamps: dark housing with projector and light blade behind a clear cover
    hd = rp(p["head"], .03)
    g = s.panel("head", tol=.0012, lips=False)
    M.add(g, "glass_lamp")
    M.add(recess(g, .026), "trim_gloss", c="#1c1e21")
    M.add(both(gasket(hd, front, B, .012, .003, .05, tol=.001)), "trim_gloss", c="#0b0b0c")
    c = offset2(hd, -.028)
    cx, cz = hd[:, 0].mean(), hd[:, 1].mean()
    for dx, r in ((-.060, .042), (.080, .036)):
        q = front(cx + dx, cz + .012 + dx * .15)
        for sg in (1, -1):
            M.add(dome(r, .014, 14, 3).move(sg * q[0], q[1] + .006, q[2]), "emit_head")
            M.add(fixout(lathe([(r, .002), (r + .008, -.004), (r + .012, .03)], 14, "y"), 1).move(sg * q[0], q[1] + .006, q[2]), "metal_alu")
    lo_ = hd[(hd[:, 1] < cz)]
    lo_ = lo_[np.argsort(lo_[:, 0])]
    x = np.linspace(lo_[0, 0] + .02, lo_[-1, 0] - .03, 10)
    P = front(x, np.interp(x, lo_[:, 0], lo_[:, 1]) + .020)
    N = B.normal(P)
    g = both(strip(P - N * .012, N, .014, .008))
    g.UV[:] = .5
    M.add(g, "emit_head")
    q = front(p["head"][0][0] + .30, (p["intake"][0][1] + p["intake"][2][1]) / 2)
    # rear lamps: glowing blade, brake field, amber and clear segments
    tl = rp(p["tail"], .025)
    g = s.panel("tail", tol=.0012, lips=False)
    zs = [t[1] for t in p["tail"]]
    zlo, zhi = min(zs), max(zs)
    c = g.V[g.F].mean(1)
    M.add(g, "emit_tail")
    M.add(both(gasket(tl, rear, B, .012, .004, .05, tol=.001)), "trim_gloss", c="#0b0b0c")
    vert = (zhi - zlo) > .26
    tx = A(p["tail"])[:, 0]
    x0, x1 = tx.min() + .03, min(tx.max(), hw - .10) - .03
    for i, m in enumerate(("emit_brake", "emit_indicator", "emit_reverse")):
        if vert:
            zc = zhi - (zhi - zlo) * (.28 + .22 * i)
            xx = np.linspace(max(x0, x1 - .10), x1, 4)
            P = rear(xx, np.full(4, zc))
            w = (zhi - zlo) * .17
        else:
            a = x0 + (x1 - x0) * i / 3
            xx = np.linspace(a + .01, a + (x1 - x0) / 3 - .01, 4)
            P = rear(xx, np.full(4, zlo + (zhi - zlo) * .36))
            w = (zhi - zlo) * .30
        N = B.normal(P)
        M.add(both(strip(P, N, w, .006)), m)
    # ---- grille and lower intake
    for k, n, wd in (("grille", 5, .010), ("intake", 3, .010)):
        M.add(recess(s.panel(k, tol=.002, lips=False), .035), "trim", c="#050506")
        po = rp(p[k], .03 if k == "grille" else .04)
        from shapely.geometry import Polygon, LineString
        zz = np.linspace(po[:, 1].min(), po[:, 1].max(), n + 2)[1:-1]
        for z in zz:
            b = Polygon(po).intersection(LineString([(-2, z), (2, z)])).bounds
            x = np.linspace(b[0] + .004, b[2] - .004, 9)
            P = front(x, np.full_like(x, z))
            N = B.normal(P)
            M.add(sweep(P - N * .010, [(.006, -.02), (.005, .004), (-.005, .004), (-.006, -.02)], up=N, prof_closed=False, smooth=40), "trim_gloss", c="#1b1c1e")
        M.add(gasket(po, front, B, .018 if k == "grille" else .012, .008, .05, tol=.001), "metal_chrome" if k == "grille" else "trim_gloss", c=None if k == "grille" else "#0c0c0d")
    q = front(0, A(p["grille"])[:, 1].max() + .055)
    M.add(extrude(circle(.040, 20), .008, B.normal(q), (1, 0, 0), q - B.normal(q) * .002, .003), "metal_chrome")
    M.add(extrude(circle(.030, 20), .002, B.normal(q), (1, 0, 0), q + B.normal(q) * .006, .001), "trim_gloss", c="#101820")
    # ---- plates
    ims = {"plate_f": tex.plate(p["plate"]), "plate_r": tex.plate(p["plate"], True)}
    at, uv = tex.atlas(ims, 512)
    dec = None
    if van:
        dec, u2 = tex.atlas({"sign": van_sign(), "sign_r": van_sign(True)}, 1024, mode="RGBA")
        uv.update(u2)
    zi = A(p["intake"])[:, 1]
    zf = (zi.max() + A(p["grille"])[:, 1].min()) / 2 if not van else .600
    pf = front(0, zf)
    zr = p["boot"][0][1] + (.13 if name == "saloon" else .16) if not van else .470
    pr_ = rear(0, zr)
    nr = B.normal(pr_)
    plates(M, ((0, pf[1] - .010, zf), 0), ((0, pr_[1] + .008, zr), np.degrees(np.arctan2(nr[2], nr[1]))), uv, .52, .111)
    M.add(rbox(.56, .022, .020, .006, at=(0, rear(0, zr + .078)[1] + .006, zr + .078)), "trim_gloss", c="#0c0c0d")
    # rear diffuser and exhaust
    # ---- mirrors, handles, wipers
    w1 = A(p["W1"])
    ym, zm = w1[0, 0] + .10, w1[0, 1] + .055
    for sg in (1, -1):
        q = B.side(ym, zm - .02, sg)
        g = rbox(.20, .13, .135 if not van else .27, .045, 2)
        g.V[:, 1] *= 1 - .25 * np.abs(g.V[:, 0] / .10)
        renormal(g, 60)
        X = sg * (abs(q[0]) + .165)
        M.add(g.move(X, ym - .01, zm + .035), "paint_body" if not van else "trim", c=None if not van else "#121314")
        M.add(rbox(.12, .055, .035, .014, 1, at=(sg * (abs(q[0]) + .035), ym, zm - .02)), "trim_gloss", c="#0b0b0c")
        M.add(quad((X, ym + .0565, zm + .035), (-1, 0, 0), (0, 0, 1), .155, .095 if not van else .22, (0, 0, 1, 1)), "metal_chrome")
        hs = [(p["D1"][1][0] - .13, w1[1, 1] - .105)] + ([] if van else [(p["W2"][1][0] + .0, w1[1, 1] - .085)])
        if van:
            hs = [(-.80, 1.10), (-.48, 1.10)]
        for y0, z0 in hs:
            q = B.side(y0, z0, sg)
            M.add(rbox(.022, .17, .026, .010, 1, at=q + [sg * .012, 0, 0]), "paint_body" if not van else "trim_gloss", c=None if not van else "#111111")
    y0, z0, k, c = p["ws"]
    zb = A(p["ws2"])[0, 1] + .03
    fw = lambda x, z: B.front(x, z)
    wiper(M, fw, B, B.front(-.08, zb - .055) + [0, 0, .0], (-.04, zb), (-.58, zb + .035))
    wiper(M, fw, B, B.front(.52, zb - .045), (.56, zb + .01), (.06, zb + .03))
    if name == "suv":
        yy = np.linspace(-.35, 1.50, 14)
        for sg in (1, -1):
            P = B.top(sg * .60, yy)
            P = P + [0, 0, .035]
            M.add(tube(np.r_[[P[0] - [0, .06, .04]], P, [P[-1] + [0, .06, -.045]]], .013, 7), "metal_alu")
    if name in ("saloon", "hatch"):
        q = B.top(0, 1.0 if name == "saloon" else 1.15)
        M.add(extrude([(-.012, -.07), (.012, -.07), (.004, .06), (-.004, .06)], .050, (0, 0, 1), (1, 0, 0), q - [0, 0, .008], .006), "paint_body")
    if name in ("hatch", "suv"):
        x = np.linspace(-.52, .52, 9)
        P = B.rear(x, np.full_like(x, A(p["rw2"])[:, 1].max() + .045))
        M.add(sweep(P, [(-.05, -.02), (.0, -.03), (.03, -.01), (.020, .10), (-.005, .105)], up=(0, 1, -.12), smooth=60), "paint_body")
        q = B.rear(0, A(p["rw2"])[:, 1].max() + .012)
        M.add(rbox(.30, .02, .014, .004, at=q + [0, .055, .01]), "emit_brake")
        y = B.rear(.02, A(p["rw2"])[0, 1] + .02)
    if van:
        for sg in (1, -1):
            yy = A([.80, 2.40])
            u = uv["sign"]
            P = B.side(1.0 + 0 * yy, A([1.25, 2.05]), sg)
            up = unit(P[1] - P[0])
            c = B.side(.95, 1.66, sg)
            nn = B.normal(c)
            M.add(quad(c + nn * .010, (0, sg, 0), up, 3.0, .75, u), "trim_decal")
            for zz, w in ((.735, .045),):                                   # rubbing strip
                yy = np.linspace(-.66, 1.02, 10)
                Q = B.side(yy, np.full_like(yy, zz), sg)
                M.add(strip(Q, B.normal(Q), w, .014), "trim", c="#141516")
            yy = np.linspace(.66, 2.35, 8)
            Q = B.side(yy, np.full_like(yy, 1.215), sg)                      # sliding-door rail
            M.add(strip(Q, B.normal(Q), .035, .006), "trim", c="#0c0c0c")
        z = np.linspace(.57, 2.05, 10)
        P = rear(np.zeros(10), z)
        M.add(strip(P, B.normal(P), .010, .002), "trim", c="#030303")
        for sg in (1, -1):
            for zz in (.72, 1.3, 1.92):
                q = rear(sg * .85, zz)
                M.add(rbox(.07, .035, .06, .010, at=q + [0, .012, 0]), "trim", c="#111213")
        g = s.panel("dark", tol=.002, lips=False)
        g.V -= g.N * .004
        M.add(g, "trim_gloss", c="#07090b")
        M.add(both(gasket(VRW, rear, B, .024, .006, .05, tol=.0014)), "rubber")
        M.add(quad((0, rear(0, 1.17)[1] + .008, 1.17), (-1, 0, 0), (0, 0, 1), 1.10, .275, uv["sign_r"]), "trim_decal")
        q = rear(.06, .98)
        M.add(rbox(.05, .03, .16, .010, at=q + [0, .012, 0]), "trim_gloss", c="#0b0b0c")
        q = rear(0, 2.18)
        M.add(rbox(.24, .03, .025, .008, at=q + [0, .006, 0]), "emit_brake")
        for x0 in (-.5, .5):
            for y0 in (-.4, .8, 2.0):
                q = B.top(x0, y0)
                M.add(rbox(.04, .10, .02, .006, at=q + [0, 0, .004]), "trim", c="#141516")
    # ---- wheels
    n = 28
    tw = p["tw"]
    ty = tyre(RT, tw, p["rim"], n, 0)
    ns, sw, tws = p["spokes"]
    if van:
        rm = rim_steel(p["rim"], tw, tw * .38, 28, .055)
        parts = [(ty, "rubber", None), (rm, "trim_gloss", "#a9acaf"), (hubcap(.055, tw * .30, .018, 16), "trim_gloss", "#8d9093")]
    else:
        rm = rim_alloy(p["rim"], tw * .43, 28, ns, sw, twin=tws, depth=.035, back=-.03)
        parts = [(ty, "rubber", None), (rm, "trim_gloss", "#a4a8ad" if name != "suv" else "#6d7176"), (brake(p["rim"] * .72, .015, 20), "metal_alu", None), (brake(p["rim"] - .01, -.02, 20), "trim", "#0c0c0c")]
    put_wheels(M, parts, p["WF"], p["WR"], p["track"], p["track"], RT)
    cabin(M, p, B, van)
    for sg in (1, -1):
        q = front(cx, cz)
        M.empty("light_head_" + "LR"[sg < 0], (sg * cx, q[1] - .03, cz))
        q = rear(tx.mean(), (zlo + zhi) / 2)
        M.empty("light_tail_" + "LR"[sg < 0], (sg * q[0], q[1] + .03, q[2]))
    M.info = dict(length=L, width=p["W"], height=p["H"], wheelbase=p["WR"] - p["WF"], track=2 * p["track"], wheelRadius=RT, steeringAxis=[0, 0, 1])
    return M, {"trim_print": at, "emit_head": tex.head_lens(), **({"trim_decal": dec} if van else {})}


def van_sign(rear=False):
    W, H = (600, 150) if rear else (900, 225)
    im = Image.new("RGBA", (W, H), (226, 206, 146, 0))
    d = ImageDraw.Draw(im)
    g = (238, 214, 150)
    if rear:
        tex.text(d, (W / 2, 58), "Hartley & Wren", tex.fit(d, "Hartley & Wren", "playfair-display", 700, W * .8, 74), g)
        tex.text(d, (W / 2, 118), "hampers to your door", tex.font("cabin", 30, 400), (240, 236, 222), sp=2)
        return im
    from vlib.ads import _holly
    tex.text(d, (W / 2, 78), "Hartley & Wren", tex.fit(d, "Hartley & Wren", "playfair-display", 700, W * .72, 108), g)
    d.line([(W * .20, 138), (W * .80, 138)], fill=g, width=3)
    tex.text(d, (W / 2, 168), "CHRISTMAS HAMPERS  ·  FINE FOODS", tex.font("cabin-condensed", 34, 600), (240, 236, 222), sp=3)
    tex.text(d, (W / 2, 206), "14 Lambs Conduit Yard, London WC1", tex.font("cabin-condensed", 23, 400), (200, 206, 190), sp=1)
    _holly(d, 66, 100, 40), _holly(d, W - 66, 100, 40)
    return im


def cabin(M, p, B, van):
    I = "interior"
    hw = p["W"] / 2
    zmin = p["RT"] + .05
    cuts = [pside(rp(p[k], .03)) for k in ("W1", "W2", "W3") if k in p]
    zg = p["ws"][1] - .04
    cuts.append(pfront(rp(p["ws2"], .06), lambda P: (P[:, 1] < .3) & (P[:, 2] > zg)))
    if p["rw2"]:
        cuts.append(pfront(rp(p["rw2"], .06), lambda P: (P[:, 1] > .8) & (P[:, 2] > zg)))
    yb = p["bonnet"][3] + .12
    dw = 2 * hw - (.26 if not van else .50)
    ye = -.62 if van else (p["bench"][0] + .55)
    g = inner_skin(B, .035, cuts, zmin, h=.045, tol=.004, extra=lambda P: np.maximum(P[:, 2] - zg + .02, np.minimum(P[:, 1] - yb, ye - P[:, 1])))
    if van:
        g.F = g.F[(g.V[g.F].mean(1)[:, 1] < -.60)]
    g.C = np.where((g.V[:, 2] > zg + .06)[:, None], lin("#6d6c68"), lin("#1a1b1d"))
    M.add(g, "trim", I)
    y1 = ye
    M.add(rbox(2 * hw - .24, y1 - yb, .02, .004, at=(0, (y1 + yb) / 2, zmin + .02)), "trim", I, "#101012")
    if van:
        M.add(rbox(2 * hw - .30, .02, p["H"] - zmin - .20, .004, at=(0, -.62, (p["H"] + zmin) / 2 - .04)), "trim", I, "#1c1d1f")
    M.add(rbox(2 * hw - .24, .02, p["dash"][1] - zmin, .004, at=(0, yb, (p["dash"][1] + zmin) / 2)), "trim", I, "#101012")
    dy, dz = p["dash"]
    M.add([rbox(dw, .34, .17, .05, 1, at=(0, dy - .06, dz)), rbox(.40, .14, .09, .03, 1, at=(p["steer"][0], dy + .06, dz + .095)), rbox(.24, .9, .20, .04, 1, at=(0, dy + .50, zmin + .13))], "trim", I, "#17181a")
    M.add(rbox(.24, .012, .13, .008, at=(0, dy + .116, dz + .03)), "emit_dash", I)
    for x, y in p["seats"]:
        seat(M, x, y, p["seat_z"], .50, .48, .60, 14, "#1e1f22", seg=1)
    if p["bench"]:
        y, z = p["bench"]
        M.add([cushion(2 * hw - .52, .46, .15, .05, 1, (0, y - .12, p["seat_z"] + .02)), cushion(2 * hw - .52, .14, .56, .05, 1).rot("x", -20).move(0, y + .20, p["seat_z"] + .32)], "trim_gloss", I, "#1e1f22")
    sx, sz = p["steer"]
    lean = 62 if not van else 48
    pos = A([sx, dy + .24, sz + .02])
    tilt_node(M, "steering_wheel", pos, lean)
    a, b, c = steering(.185, .014, (0, 180, 270), .035, .06, 20)
    M.add([a, b, c], "trim_gloss", "steering_wheel", "#121315")
    dd = A([0, np.sin(np.radians(lean)), np.cos(np.radians(lean))])
    M.add(tube([pos - dd * .04, pos - dd * .22], .03, 8), "trim_gloss", I, "#121315")
    M.empty("cam_driver", p["eye"])
    M.empty("cam_passenger", (-p["eye"][0], p["eye"][1], p["eye"][2]))
    M.empty("door", (-hw - .45, p["eye"][1] - .1, 0))
    for i, (x, y) in enumerate(p["seats"]):
        M.empty("seat_driver" if x < 0 else "seat_passenger_1", (x, y, p["seat_z"] + .07))


if __name__ == "__main__":
    import time
    for name in sys.argv[2:] or list(SPEC):
        t = time.time()
        M, tx = build(name)
        print(name, {n: M.tris(n) for n in M.nodes}, M.tris(), round(time.time() - t, 1), flush=True)
        M.bake_ao(rays=64)
        M.write(os.path.join(sys.argv[1], name + "_raw.glb"), tx)
