"""Model assembly: materials, ambient occlusion, GLB writing, level-of-detail collapse."""
import io, json, struct
import numpy as np
from PIL import Image
from .geo import Geo, merge, unit, rotm, A

C2G = A([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)      # vehicle -> glTF axes


def lin(c):
    """'#rrggbb' or sRGB floats -> linear rgb"""
    if isinstance(c, str):
        c = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = A(c, float)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


# name: colour (sRGB), metallic, roughness, extras
BASE = {
    "paint_body": dict(c="#ffffff", m=0, r=.2),
    "metal_chrome": dict(c=(.93, .93, .94), m=1, r=.13),
    "metal_alu": dict(c=(.80, .80, .81), m=1, r=.38),
    "trim": dict(c=(1, 1, 1), m=0, r=.62, vc=True),            # colour lives in COLOR_0
    "trim_gloss": dict(c=(1, 1, 1), m=0, r=.28, vc=True),
    "rubber": dict(c=(.045, .045, .048), m=0, r=.82),
    "glass_body": dict(c=(.035, .045, .045), m=0, r=.04, a=.22, ds=True),
    "glass_lamp": dict(c=(.30, .32, .34), m=0, r=.04, a=.10, ds=True),
    "emit_head": dict(c=(.75, .75, .72), m=0, r=.15, e=(1, .90, .72), s=9),
    "emit_tail": dict(c=(.30, .015, .01), m=0, r=.2, e=(1, .035, .015), s=3.2),
    "emit_brake": dict(c=(.32, .015, .01), m=0, r=.2, e=(1, .03, .012), s=7),
    "emit_indicator": dict(c=(.55, .22, .02), m=0, r=.2, e=(1, .36, .03), s=6),
    "emit_interior": dict(c=(.9, .85, .75), m=0, r=.4, e=(1, .74, .42), s=5),
    "emit_sign": dict(c=(.9, .6, .1), m=0, r=.35, e=(1, .55, .08), s=3.5),
    "emit_fairy": dict(c=(.9, .8, .5), m=0, r=.3, e=(1, .62, .24), s=14),
    "emit_side": dict(c=(.7, .7, .66), m=0, r=.25, e=(1, .84, .6), s=2.0),
    "emit_dash": dict(c=(.7, .65, .5), m=0, r=.4, e=(1, .72, .38), s=1.0),
    "emit_dial": dict(c=(1, 1, 1), m=0, r=.35, e=(1, .80, .52), s=.8),
    "emit_reverse": dict(c=(.6, .6, .6), m=0, r=.2, e=(1, .95, .85), s=.02),
}


class Model:
    def __init__(s, name, mats=None):
        s.name = name
        s.mats = {k: dict(v) for k, v in BASE.items()}
        for k, v in (mats or {}).items():
            s.mats[k] = {**s.mats.get(k, dict(c=(1, 1, 1), m=0, r=.5)), **v}
        s.parts = []            # (geo, material, node)
        s.nodes = {}            # name -> (position, 3x3 rotation)
        s.empties = {}          # name -> (position, 3x3 rotation)
        s.info = {}

    def node(s, name, pos=(0, 0, 0), R=None):
        s.nodes[name] = (A(pos, float), np.eye(3) if R is None else A(R, float))

    def empty(s, name, pos, R=None):
        s.empties[name] = (A(pos, float), np.eye(3) if R is None else A(R, float))

    def add(s, g, mat, node="body", c=None):
        if g is None:
            return
        if isinstance(g, (list, tuple)):
            g = merge(g)
        if not len(g.F):
            return
        assert mat in s.mats, mat
        if node not in s.nodes:
            s.node(node)
        g = g.copy()
        if c is not None:
            g.color(lin(c))
        s.parts.append((g, mat, node))

    def tris(s, node=None):
        return sum(g.tris for g, m, n in s.parts if node is None or n == node)

    def world(s, g, node):
        p, R = s.nodes[node]
        return g.V @ R.T + p, g.N @ R.T

    # ------------------------------------------------------------ ambient occlusion
    def bake_ao(s, rays=96, R=.9, R_in=.5, ground=True, power=1.15, floor=.10):
        from embreex import rtcore_scene
        from embreex.mesh_construction import TriangleMesh
        i = np.arange(rays) + .5
        phi, r2 = i * np.pi * (3 - 5 ** .5), i / rays
        rr = np.sqrt(r2)
        D = np.stack([rr * np.cos(phi), rr * np.sin(phi), np.sqrt(1 - r2)], 1)

        def scene(parts, gnd):
            tri = []
            for g, m, n in parts:
                if m.startswith(("glass", "emit_fairy", "gold", "trim_print")):
                    continue
                V, _ = s.world(g, n)
                tri.append(V[g.F])
            if gnd:
                q = A([[-8, -8, 0], [8, -8, 0], [8, 8, 0], [-8, 8, 0]], float)
                tri.append(q[[[0, 1, 2], [0, 2, 3]]])
            sc = rtcore_scene.EmbreeScene()
            TriangleMesh(sc, np.concatenate(tri).astype(np.float32))
            return sc
        full = scene([p for p in s.parts if not p[2].startswith("wheel")], ground)
        full_w = scene(s.parts, ground)
        wheels = {}
        out = []
        for g, m, n in s.parts:
            if m.startswith(("glass", "emit")):
                out.append(np.ones(len(g.V)))
                continue
            wheel = n.startswith("wheel")
            if wheel:           # wheels spin: only self-occlusion may be baked
                if n not in wheels:
                    wheels[n] = scene([p for p in s.parts if p[2] == n], False)
                sc = wheels[n]
            else:
                sc = full if n == "interior" else full_w
            # big painted panels have few vertices: start their rays clear of thin trim, or its contact
            # shadow would smear across the whole panel
            off = .040 if m.startswith("paint") and not wheel else (.018 if m.startswith("floor") or (n == "interior" and g.tris > 500) else .003)
            rad = .35 if wheel else (R_in if n == "interior" else R)
            V, N = s.world(g, n)
            t = np.where(np.abs(N[:, 2:]) < .9, A([[0, 0, 1.]]), A([[1., 0, 0]]))
            T = unit(np.cross(t, N))
            B = np.cross(N, T)
            ao = np.zeros(len(V))
            for c in np.array_split(np.arange(len(V)), max(1, len(V) * rays // 2_000_000 + 1)):
                d = D[None, :, :1] * T[c, None] + D[None, :, 1:2] * B[c, None] + D[None, :, 2:] * N[c, None]
                o = np.broadcast_to((V[c] + N[c] * off)[:, None], d.shape)
                h = sc.run(o.reshape(-1, 3).astype(np.float32), d.reshape(-1, 3).astype(np.float32), query="DISTANCE")
                h = A(h, float).reshape(len(c), rays)
                w = np.clip(1 - h / rad, 0, 1)
                w[~np.isfinite(h) | (h > 1e6)] = 0
                ao[c] = 1 - w.mean(1)
            out.append(np.clip(ao ** power, floor, 1))
        s.ao = out
        return s

    def bake_light(s, lights, col, gain=.34, amb=.16, size=.05):
        """irradiance from the saloon's own lamps, per interior vertex -> _LIGHT (linear RGB, 0..1).
        Runtime: outgoing += baseColor * COLOR_0 * _LIGHT * lightScale * on"""
        from embreex import rtcore_scene
        from embreex.mesh_construction import TriangleMesh
        tri = [s.world(g, n)[0][g.F] for g, m, n in s.parts if not m.startswith(("glass", "emit", "metal", "gold"))]
        sc = rtcore_scene.EmbreeScene()
        TriangleMesh(sc, np.concatenate(tri).astype(np.float32))
        L = A([l[0] for l in lights], float)
        I = A([l[1] for l in lights], float)
        s.light = {}
        for k, (g, m, n) in enumerate(s.parts):
            if n not in ("interior", "steering_wheel") or m.startswith(("glass", "emit")):
                continue
            V, N = s.world(g, n)
            e = np.zeros(len(V))
            for l, i in zip(L, I):
                d = l - V
                r2 = (d ** 2).sum(1)
                r = np.sqrt(r2)
                near = np.flatnonzero(r < 4.5)
                if not len(near):
                    continue
                u = d[near] / r[near, None]
                c = (N[near] * u).sum(1)
                q = near[c > 0]
                u, c = u[c > 0], c[c > 0]
                if not len(q):
                    continue
                h = sc.run((V[q] + N[q] * .012).astype(np.float32), u.astype(np.float32), query="DISTANCE")
                vis = ~(A(h) < r[q] - .09)
                e[q] += i * vis * c / (r2[q] + size)
            # soft bounce: how many lamps share this space, by height band
            b = np.zeros(len(V))
            for l, i in zip(L, I):
                dz = np.abs(l[2] - V[:, 2])
                b += i * (dz < 2.0) * (l[2] > V[:, 2] - .15) / (1.2 + ((l - V)[:, :2] ** 2).sum(1))
            ao = s.ao[k] if hasattr(s, "ao") else 1
            s.light[k] = np.clip(gain * e + amb * b * ao, 0, 1)[:, None] * A(col, float)
        return s

    # ------------------------------------------------------------ writer
    def write(s, path, textures=None):
        """textures: {material: PIL image or (image, emissive image)}"""
        textures = textures or {}
        buf, views, accs = bytearray(), [], []

        def view(b, target=None):
            while len(buf) % 4:
                buf.append(0)
            v = dict(buffer=0, byteOffset=len(buf), byteLength=len(b))
            if target:
                v["target"] = target
            buf.extend(b)
            views.append(v)
            return len(views) - 1

        def acc(a, typ, ct, target=None, mm=False):
            d = dict(bufferView=view(a.tobytes(), target), componentType=ct, count=len(a) if typ != "SCALAR" else a.size, type=typ)
            if mm:
                d["min"], d["max"] = a.min(0).tolist(), a.max(0).tolist()
            accs.append(d)
            return len(accs) - 1
        mats, midx, images, texs, tkey = [], {}, [], [], {}

        def tex(img, mime="image/png"):
            if id(img) not in tkey:
                b = io.BytesIO()
                img.save(b, "PNG")
                images.append(dict(bufferView=view(b.getvalue()), mimeType=mime))
                texs.append(dict(source=len(images) - 1, sampler=0))
                tkey[id(img)] = len(texs) - 1
            return dict(index=tkey[id(img)])
        used_ext = set()

        def material(m, lit=False):
            # Interiors with _LIGHT get materials of their own ("trim_cabin" beside "trim"): a runtime that patches
            # one copy per material must never meet the same material on a mesh without the attribute.
            key = m + "_cabin" if lit and not m.startswith(("emit", "glass")) else m
            if key in midx:
                return midx[key]
            d = s.mats[m]
            pbr = dict(baseColorFactor=[*np.round(lin(d["c"]), 5).tolist(), d.get("a", 1.0)],
                       metallicFactor=float(d["m"]), roughnessFactor=float(d["r"]))
            o = dict(name=key, pbrMetallicRoughness=pbr)
            t = textures.get(m)
            if t is not None:
                base, em = t if isinstance(t, tuple) else (t, None)
                if base is not None:
                    pbr["baseColorTexture"] = tex(base)
                if em is not None:
                    o["emissiveTexture"] = tex(em)
            if "e" in d:
                o["emissiveFactor"] = [float(x) for x in d["e"]]
                o["extensions"] = dict(KHR_materials_emissive_strength=dict(emissiveStrength=float(d["s"])))
                used_ext.add("KHR_materials_emissive_strength")
            if d.get("a", 1) < 1:
                o["alphaMode"] = "BLEND"
            elif d.get("mask"):
                o["alphaMode"], o["alphaCutoff"] = "MASK", d["mask"]
            if d.get("ds"):
                o["doubleSided"] = True
            mats.append(o)
            midx[key] = len(mats) - 1
            return midx[key]
        nodes, meshes, roots = [], [], []
        for n in list(s.nodes):
            pos, R = s.nodes[n]
            by = {}
            for k, (g, m, nn) in enumerate(s.parts):
                if nn == n:
                    by.setdefault(m, []).append(k)
            if not by:
                continue
            prims = []
            lit = hasattr(s, "light") and n in ("interior", "steering_wheel")
            for m in sorted(by, key=lambda m: (m.startswith("glass"), m)):
                gs = []
                for k in by[m]:
                    g = s.parts[k][0].copy()
                    c = np.ones((len(g.V), 3)) if g.C is None else g.C
                    g.C = c * (s.ao[k][:, None] if hasattr(s, "ao") else 1)
                    gs.append(g)
                g = merge(gs)
                V, N = (g.V @ C2G.T).astype(np.float32), (unit(g.N) @ C2G.T).astype(np.float32)
                at = dict(POSITION=acc(V, "VEC3", 5126, 34962, True), NORMAL=acc(N, "VEC3", 5126, 34962))
                if m in textures or s.mats[m].get("uv"):
                    at["TEXCOORD_0"] = acc(g.UV.astype(np.float32), "VEC2", 5126, 34962)
                if not m.startswith(("emit", "glass")):
                    at["COLOR_0"] = acc(np.clip(g.C, 0, 1).astype(np.float32), "VEC3", 5126, 34962)
                    if lit:
                        at["_LIGHT"] = acc(np.concatenate([s.light[k] for k in by[m]]).astype(np.float32), "VEC3", 5126, 34962)
                I = g.F.astype(np.uint32).ravel()
                prims.append(dict(attributes=at, indices=acc(I, "SCALAR", 5125, 34963), material=material(m, lit)))
            meshes.append(dict(name=n, primitives=prims))
            # the mesh hangs under the named pivot, so quantisation never touches the pivot's own transform
            nodes.append(dict(name=n + "_mesh", mesh=len(meshes) - 1))
            nd = dict(name=n, children=[len(nodes) - 1])
            p = C2G @ pos
            if np.abs(p).max() > 0:
                nd["translation"] = np.round(p, 6).tolist()
            if not np.allclose(R, np.eye(3)):
                nd["rotation"] = quat(C2G @ R @ C2G.T)
            nodes.append(nd)
            roots.append(len(nodes) - 1)
        s.material_names = sorted(midx)
        for n, (pos, R) in s.empties.items():
            nd = dict(name=n, translation=np.round(C2G @ pos, 5).tolist())
            if not np.allclose(R, np.eye(3)):
                nd["rotation"] = quat(C2G @ R @ C2G.T)
            nodes.append(nd)
            roots.append(len(nodes) - 1)
        nodes.append(dict(name=s.name, children=roots))
        J = dict(asset=dict(version="2.0", generator="christmas-in-london tools/vehicles"), scene=0,
                 scenes=[dict(nodes=[len(nodes) - 1])], nodes=nodes, meshes=meshes, materials=mats, accessors=accs,
                 bufferViews=views, buffers=[dict(byteLength=len(buf))])
        if used_ext:
            J["extensionsUsed"] = sorted(used_ext)
        if images:
            J.update(images=images, textures=texs, samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)])
        while len(buf) % 4:
            buf.append(0)
        J["buffers"][0]["byteLength"] = len(buf)
        js = json.dumps(J, separators=(",", ":")).encode()
        js += b" " * (-len(js) % 4)
        with open(path, "wb") as f:
            f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(js) + 8 + len(buf)))
            f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
            f.write(struct.pack("<II", len(buf), 0x004E4942) + bytes(buf))


def quat(R):
    from mathutils import Matrix
    q = Matrix(R.tolist()).to_quaternion()
    return [round(float(v), 7) for v in (q.x, q.y, q.z, q.w)]
