"""Pictures of a bus's lit interior, traced from the finished model, for the windows of its LODs."""
import numpy as np
from PIL import Image
from vlib.model import lin
from vlib.lod import STR, tex_mean


def pictures(M, tx, W=512, lamp=1.6):
    """-> (linear image / STR, {side: pixel rect}, (y0, y1, x1, ztop)); needs M.ao and M.light"""
    from embreex import rtcore_scene
    from embreex.mesh_construction import TriangleMesh
    y0, y1 = -M.info["length"] / 2 - .1, M.info["length"] / 2 + .1
    x1, zt = 1.35, M.info["height"] + .08
    V, C, F, o = [], [], [], 0
    for k, (g, m, n) in enumerate(M.parts):
        if m.startswith(("glass", "emit_blind")) or n.startswith(("wheel", "blind")):
            continue
        v, nn = M.world(g, n)
        d = M.mats[m]
        c = lin(d["c"]) * (np.ones((len(v), 3)) if g.C is None else g.C)
        t = tx.get(m)
        if t is not None and not m.startswith("emit"):
            c = np.repeat(tex_mean(t[0] if isinstance(t, tuple) else t, g.UV)[None], len(v), 0)
        if m.startswith("emit"):
            c = c * 0 + np.asarray(d["e"]) * min(d["s"], 6)
        elif k in M.light:
            c = c * M.ao[k][:, None] * M.light[k] * lamp * (.5 if d["m"] > .5 else 1)
        else:
            c = c * .015                                    # outside metalwork stays dark
        V.append(v), C.append(c), F.append(g.F + o)
        o += len(v)
    V, C, F = np.concatenate(V), np.concatenate(C), np.concatenate(F)
    sc = rtcore_scene.EmbreeScene()
    TriangleMesh(sc, V[F].astype(np.float32))

    def shoot(O, D):
        r = sc.run(O.reshape(-1, 3).astype(np.float32), D.reshape(-1, 3).astype(np.float32), output=1)
        i, u, v = np.asarray(r["primID"]), np.asarray(r["u"], float), np.asarray(r["v"], float)
        ok = i >= 0
        c = np.tile([.030, .028, .026], (len(i), 1))          # the street beyond the far windows
        w = np.stack([1 - u - v, u, v], 1)[ok]
        c[ok] = np.einsum("ij,ijk->ik", w, C[F[i[ok]]])
        return c
    ss = 3
    k = W / (y1 - y0)
    h = int(round(zt * k))
    wf = int(round(2 * x1 * k))

    def pic(w, axis, sign):
        """axis 0: seen from the side, u runs along y; axis 1: seen from the front or rear"""
        u, v = (np.arange(w * ss) + .5) / (w * ss), (np.arange(h * ss) + .5) / (h * ss)
        U, Z = np.meshgrid(u, zt * (1 - v))
        if axis == 0:
            y = y0 + (y1 - y0) * (U if sign > 0 else 1 - U)
            O = np.stack([np.full_like(y, sign * 1.6), y, Z], -1)
            D = np.broadcast_to([-sign, 0., -.10], O.shape)      # seen slightly from below, as from the pavement
        else:
            x = -x1 + 2 * x1 * (U if sign < 0 else 1 - U)
            O = np.stack([x, np.full_like(x, sign * (y1 + .3)), Z], -1)
            D = np.broadcast_to([0, -sign, -.02], O.shape)
        D = np.array(D, float)
        D[..., 2] *= -1
        c = np.minimum(shoot(O, D), 2.2).reshape(h, ss, w, ss, 3).mean((1, 3))
        return c * (1 - .6 * M.mats["glass_body"].get("a", .3))
    img = np.zeros((3 * h, W, 3))
    R = {}
    for i, (nm, sg) in enumerate((("left", 1), ("right", -1))):
        img[i * h:(i + 1) * h] = pic(W, 0, sg)
        R[nm] = (0, i * h, W, (i + 1) * h)
    for i, (nm, sg) in enumerate((("front", -1), ("rear", 1))):
        a = i * (wf + 4)
        img[2 * h:, a:a + wf] = pic(wf, 1, sg)
        R[nm] = (a, 2 * h, a + wf, 3 * h)
    x, y = 2 * (wf + 4), 2 * h
    for n in ("front", "side", "rear"):
        t = tx.get("emit_blind_" + n)
        if t is None:
            continue
        w = W - x
        hh = min(int(w * t[0].size[1] / t[0].size[0]), (h - 8) // 3)
        im = lin(np.asarray(t[0].convert("RGB").resize((w, hh), Image.LANCZOS)) / 255.)
        d = M.mats["emit_blind_" + n]
        img[y:y + hh, x:x + w] = im * np.asarray(d["e"]) * d["s"]
        R["blind_" + n] = (x, y, x + w, y + hh)
        y += hh + 4
    return np.clip(img / STR, 0, 1), R, (y0, y1, x1, zt)
