"""Fast look-dev renderer (Embree via numpy) for exported, uncompressed GLBs. Seconds instead of minutes.
usage: quick.py file.glb out.png cols view [view...] [--res=WxH] [--day] [--cabin] [--hide=node,node]
views as in preview.py: names, "px,py,pz:tx,ty,tz:lens", empty:<name>[:yaw:pitch:lens]"""
import sys, json, struct, io
import numpy as np
from PIL import Image
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
args = [a for a in sys.argv[1:] if not a.startswith("--")]
opt = {a.split("=")[0]: (a.split("=") + [""])[1] for a in sys.argv[1:] if a.startswith("--")}
raw = open(args[0], "rb").read()
n = struct.unpack("<I", raw[12:16])[0]
J = json.loads(raw[20:20 + n])
B = raw[28 + n:]
CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def acc(i):
    a = J["accessors"][i]
    v = J["bufferViews"][a["bufferView"]]
    return np.frombuffer(B, CT[a["componentType"]], a["count"] * NC[a["type"]], v["byteOffset"]).reshape(a["count"], -1)


def quat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


imgs = [np.asarray(Image.open(io.BytesIO(B[J["bufferViews"][i["bufferView"]]["byteOffset"]:][:J["bufferViews"][i["bufferView"]]["byteLength"]])).convert("RGBA"), np.float32) / 255 for i in J.get("images", [])]
VV, NN, UU, CC, FF, MM, LL, E, o = [], [], [], [], [], [], [], {}, 0
hide = (opt.get("--hide") or "").split(",")


def walk(i, R, t):
    global o
    nd = J["nodes"][i]
    if nd["name"] in hide:
        return
    R2 = R @ quat(nd["rotation"]) if "rotation" in nd else R
    t2 = R @ np.array(nd.get("translation", [0, 0, 0]), float) + t
    E[nd["name"]] = t2
    if "mesh" in nd:
        for p in J["meshes"][nd["mesh"]]["primitives"]:
            at = p["attributes"]
            v = acc(at["POSITION"]) @ R2.T + t2
            VV.append(v), NN.append(acc(at["NORMAL"]) @ R2.T)
            UU.append(acc(at["TEXCOORD_0"]) if "TEXCOORD_0" in at else np.zeros((len(v), 2)))
            CC.append(acc(at["COLOR_0"]) if "COLOR_0" in at else np.ones((len(v), 3)))
            LL.append(acc(at["_LIGHT"]) if "_LIGHT" in at else np.zeros((len(v), 3)))
            f = acc(p["indices"]).reshape(-1, 3).astype(np.int64)
            FF.append(f + o), MM.append(np.full(len(f), p["material"]))
            o += len(v)
    for c in nd.get("children", []):
        walk(c, R2, t2)


walk(J["scenes"][0]["nodes"][0], np.eye(3), np.zeros(3))
V, N, U, C, F, Mi, Lt = (np.concatenate(a) for a in (VV, NN, UU, CC, FF, MM, LL))
lo, hi = V.min(0), V.max(0)
sc = rtcore_scene.EmbreeScene()
TriangleMesh(sc, V[F].astype(np.float32))
mats = []
for m in J["materials"]:
    p = m["pbrMetallicRoughness"]
    mats.append(dict(n=m["name"], c=np.array(p["baseColorFactor"]), m=p["metallicFactor"], r=p["roughnessFactor"], t=p.get("baseColorTexture", {}).get("index"),
                     e=np.array(m.get("emissiveFactor", [0, 0, 0])) * m.get("extensions", {}).get("KHR_materials_emissive_strength", {}).get("emissiveStrength", 1),
                     et=m.get("emissiveTexture", {}).get("index"), blend=m.get("alphaMode") == "BLEND", mask=m.get("alphaCutoff"), ds=m.get("doubleSided")))
day = "--day" in opt


def env(d):
    """street at dusk: warm windows left and right, cold sky, wet dark ground"""
    x, y, z = d[:, 0], d[:, 1], d[:, 2]
    up = np.clip(y, 0, 1)[:, None]
    sky = (np.array([.50, .52, .62]) * (1 - up) + np.array([.16, .22, .38]) * up) * (1.5 if day else .75)
    az = np.arctan2(z, x)
    band = np.exp(-((y - .16) / .13) ** 2) * (np.sin(az * 9) > -.2) * (np.abs(x) > .28)
    warm = band[:, None] * np.array([1.0, .66, .36]) * (1.2 if day else 2.0)
    lamps = np.zeros(len(d))
    for a, e in ((.5, .5), (2.3, .55), (3.7, .5), (5.5, .6), (1.2, .9), (4.3, .95)):
        L = np.array([np.cos(a) * np.cos(e), np.sin(e), np.sin(a) * np.cos(e)])
        lamps += np.exp((d @ L - 1) * 900) * 9
    col = sky + warm + lamps[:, None] * np.array([1, .8, .55])
    g = np.array([.030, .031, .036]) + .22 * np.exp(-((y + .16) / .16) ** 2)[:, None] * np.array([1, .66, .4]) * (np.abs(x) > .2)[:, None]
    return np.where((y < 0)[:, None], g, col)


def smp(im, uv):
    h, w = im.shape[:2]
    x, y = (uv[:, 0] % 1) * w - .5, (uv[:, 1] % 1) * h - .5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    g = lambda a, b: im[b % h, a % w]
    return (g(x0, y0) * (1 - fx) + g(x0 + 1, y0) * fx) * (1 - fy) + (g(x0, y0 + 1) * (1 - fx) + g(x0 + 1, y0 + 1) * fx) * fy


def hit(O, D, tmax=1e6):
    r = sc.run(O.astype(np.float32), D.astype(np.float32), query="INTERSECT", output=1)
    return r["primID"], r["u"], r["v"], r["tfar"]


lamp = E.get("@", None)


def shade(O, D, depth, cam):
    out = np.zeros((len(O), 3))
    T = np.ones(len(O))
    live = np.arange(len(O))
    O, D = O.copy(), D.copy()
    for layer in range(9):
        if not len(live):
            break
        pid, u, v, t = hit(O, D)
        miss = pid < 0
        idx = live[miss]
        if len(idx):
            d = D[miss]
            c = env(d)
            gnd = d[:, 1] < -1e-3
            if gnd.any() and depth == 0:          # wet ground mirror
                p = O[miss][gnd] + d[gnd] * (-O[miss][gnd][:, 1:2] / d[gnd][:, 1:2])
                rd = d[gnd] * [1, -1, 1] + np.stack([np.sin(p[:, 0] * 9 + p[:, 2] * 3) * .02, 0 * p[:, 0], np.sin(p[:, 2] * 7) * .05], 1)
                rd /= np.linalg.norm(rd, axis=1, keepdims=True)
                fr = .06 + .94 * (1 - np.abs(d[gnd][:, 1:2])) ** 5
                c[gnd] = np.array([.035, .036, .04]) + shade(p + [0, .002, 0], rd, 1, cam) * fr * .8
            out[idx] += c * T[miss][:, None] if len(T) == len(O) else 0
        h = ~miss
        if not h.any():
            break
        O, D, live, T, pid, u, v, t = O[h], D[h], live[h], T[h], pid[h], u[h], v[h], t[h]
        f = F[pid]
        w = np.stack([1 - u - v, u, v], 1)
        P = O + D * t[:, None]
        nn = np.einsum("ij,ijk->ik", w, N[f])
        nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
        gn = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]])
        front = (gn * D).sum(1) < 0
        uv = np.einsum("ij,ijk->ik", w, U[f])
        vc = np.einsum("ij,ijk->ik", w, C[f])
        m = Mi[pid]
        a = np.ones(len(P))
        col = np.zeros((len(P), 3))
        for k in np.unique(m):
            q = m == k
            M = mats[k]
            base = np.repeat(M["c"][None, :3], q.sum(), 0) * vc[q]
            al = np.full(q.sum(), M["c"][3])
            if M["t"] is not None:
                s = smp(imgs[J["textures"][M["t"]]["source"]], uv[q])
                base = base * s[:, :3] ** 2.2
                if M["mask"]:
                    al = (s[:, 3] > M["mask"]).astype(float)
            em = M["e"]
            if M["et"] is not None:
                em = em * smp(imgs[J["textures"][M["et"]]["source"]], uv[q])[:, :3] ** 2.2
            n_ = nn[q].copy()
            fl = ~front[q]
            n_[fl & (np.array(bool(M["ds"])))] *= -1
            if not M["ds"]:
                al = np.where(fl, 0, al)           # back-face culling, as in the engine
            d = D[q]
            cs = np.clip(-(n_ * d).sum(1), 0, 1)
            F0 = .04 * (1 - M["m"]) + base * M["m"]
            fr = F0 + (np.maximum(1 - M["r"], F0) - F0) * ((1 - cs) ** 5)[:, None]
            rd = d - 2 * (d * n_).sum(1)[:, None] * n_
            if depth == 0 and M["r"] < .3 and not M["blend"]:
                p2, _, _, t2 = hit(P[q] + n_ * .004, rd)
                ev = env(rd)
                hh = p2 >= 0
                if hh.any():
                    M2 = Mi[p2[hh]]
                    ev[hh] = np.array([mats[i]["c"][:3] * .25 * (0 if mats[i]["m"] > .5 else 1) + mats[i]["e"] * .5 for i in range(len(mats))])[M2] * .6 + .02
            else:
                ev = env(rd) * (1 - .8 * M["r"]) + .10 * M["r"]
            sky = .5 + .5 * n_[:, 1:2]
            irr = (np.array([.42, .44, .55]) * sky + np.array([.12, .09, .06]) * (1 - sky)) * (1.6 if day else .55)
            for L, lc in (((.6, .55, .58), (1.0, .72, .45)), ((-.7, .5, .3), (1.0, .72, .45)), ((.3, .6, -.75), (.9, .7, .5)), ((-.5, .5, -.7), (.8, .65, .5))):
                irr = irr + np.clip(n_ @ np.array(L), 0, 1)[:, None] * np.array(lc) * (.7 if day else .42)
            if "--cabin" in opt:
                irr = irr + .55
            irr = irr * (1 - .75 * (Lt[f[q]].max((1, 2)) > 0))[:, None] + np.einsum("ij,ijk->ik", w[q], Lt[f[q]]) * 1.6
            c = base * (1 - M["m"]) * irr + fr * ev + em
            if M["blend"]:
                al = np.clip(al + fr.mean(1), 0, 1)
            col[q], a[q] = c, al
        out[live] += col * (a * T)[:, None]
        T = T * (1 - a)
        k = T > .01
        O, D, live, T = P[k] + D[k] * 1e-4, D[k], live[k], T[k]
    return out


def cam_ray(p, t, lens, W, H):
    p, t = np.array(p, float), np.array(t, float)
    f = t - p
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 1, 0])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    x = (np.arange(W) + .5) / W - .5
    y = (.5 - (np.arange(H) + .5) / H) * H / W
    X, Y = np.meshgrid(x, y)
    d = f * lens / 36 + X[..., None] * r + Y[..., None] * u
    d = d.reshape(-1, 3)
    return np.repeat(p[None], len(d), 0), d / np.linalg.norm(d, axis=1, keepdims=True)


W_, H_ = (int(v) for v in (opt.get("--res") or "760x500").split("x"))
L, Wd, Hh = hi[2] - lo[2], hi[0] - lo[0], hi[1] - lo[1]
R = max(L, 2.2 * Hh)
S = .62
VW = {"f34": ((Wd * .5 + R * S, Hh * .55 + .35, L * .5 + R * S), (0, Hh * .42, L * .08), 45), "f34r": ((-Wd * .5 - R * S, Hh * .55 + .35, L * .5 + R * S), (0, Hh * .42, L * .08), 45),
      "front": ((0, Hh * .5, L * .5 + R * 1.5), (0, Hh * .47, 0), 62), "rear": ((0, Hh * .5, -L * .5 - R * 1.5), (0, Hh * .47, 0), 62),
      "left": ((R * 2.1, Hh * .5, 0), (0, Hh * .46, 0), 62), "right": ((-R * 2.1, Hh * .5, 0), (0, Hh * .46, 0), 62),
      "r34": ((Wd * .5 + R * S, Hh * .6 + .35, -L * .5 - R * S), (0, Hh * .42, -L * .08), 45), "r34r": ((-Wd * .5 - R * S, Hh * .6 + .35, -L * .5 - R * S), (0, Hh * .42, -L * .08), 45),
      "top": ((0.01, Hh + R * 1.7, .01), (0, 0, 0), 50)}
ims = []
for v in args[3:]:
    if v in VW:
        p, t, f = VW[v]
    elif v.startswith("empty:"):
        q = v.split(":") + [""] * 4
        p = E[q[1]]
        yw, pt, f = np.radians(float(q[2] or 0)), np.radians(float(q[3] or 0)), float(q[4] or 20)
        t = p + [np.sin(yw) * np.cos(pt), np.sin(pt), np.cos(yw) * np.cos(pt)]
    else:
        a = v.split(":")
        p, t, f = [float(x) for x in a[0].split(",")], [float(x) for x in a[1].split(",")], float(a[2])
    k = 2
    O, D = cam_ray(p, t, f, W_ * k, H_ * k)
    c = np.concatenate([shade(O[i], D[i], 0, p) for i in np.array_split(np.arange(len(O)), max(1, len(O) // 120000))])
    c = c.reshape(H_ * k, W_ * k, 3).reshape(H_, k, W_, k, 3).mean((1, 3)) * 1.25
    c = c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14)            # filmic
    ims.append((np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))
cols = int(args[2])
while len(ims) % cols:
    ims.append(np.zeros_like(ims[0]))
Image.fromarray(np.concatenate([np.concatenate(ims[i:i + cols], 1) for i in range(0, len(ims), cols)])).save(args[1])
