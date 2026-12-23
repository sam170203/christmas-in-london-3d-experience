"""Build vehicles: python3 build_all.py OUT [name ...]  -> OUT/<name>[.lod1|.lod2]_raw.glb and OUT/<name>.part.json"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: F401  (mathutils)
import numpy as np
from vlib.model import C2G, quat, lin

HERO = ("bus", "cab", "car")
TRAFFIC = ("saloon", "hatch", "suv", "van", "bus_modern")
PARKED = ("bicycle", "pedicab")
TARGET = {1: dict(bus=5000, bus_modern=4800), 2: dict(bus=680, bus_modern=660)}


def built(name):
    if name in HERO or name == "bus_modern":
        return __import__(name).build()
    if name in PARKED:
        return __import__("bikes").build(name)
    return __import__("traffic").build(name)


def g3(p):
    return [round(float(v), 4) for v in C2G @ np.asarray(p, float)]


def blinds(out):
    """spare destination blinds for the classic bus"""
    from vlib import tex
    os.makedirs(os.path.join(out, "blinds"), exist_ok=True)
    for num, dest, via in (("15", "TOWER HILL", ["TRAFALGAR SQUARE", "ST PAUL'S  BANK"]), ("9", "ALDWYCH", ["PICCADILLY", "TRAFALGAR SQUARE"]),
                           ("12", "OXFORD CIRCUS", ["WESTMINSTER", "PICCADILLY CIRCUS"]), ("159", "MARBLE ARCH", ["REGENT STREET", "OXFORD STREET"])):
        tex.blind(num, dest, via, 512, 128).save(os.path.join(out, "blinds", num + ".front.png"))
        tex.blind(num, dest, None, 384, 96).save(os.path.join(out, "blinds", num + ".side.png"))


def main(out, names):
    from lods import lod
    if "bus" in names:
        blinds(out)
    for name in names:
        t = time.time()
        M, tx = built(name)
        M.bake_ao(rays=64)
        win = None
        if getattr(M, "lights", None):
            M.bake_light(M.lights, (1, .74, .44) if name == "bus" else (1, .80, .56), gain=.34 if name == "bus" else .5)
            import windows
            win = windows.pictures(M, tx)
        M.write(os.path.join(out, name + "_raw.glb"), tx)
        tris = {"lod0": M.tris()}
        lods = {}
        for lv, dflt in ((1, 4200), (2, 600)):
            L = lod(name, M, tx, lv, TARGET[lv].get(name, dflt), win) if name not in PARKED else __import__("bikes").lod(name, M, tx, lv)
            L.write(os.path.join(out, f"{name}.lod{lv}_raw.glb"), L.img)
            tris[f"lod{lv}"] = L.tris()
            lods[lv] = sorted({m for _, m, _ in L.parts})
        w = {k: v for k, v in M.nodes.items() if k.startswith("wheel")}
        J = {k: round(float(v), 4) if not isinstance(v, list) else v for k, v in M.info.items() if k not in ("steeringAxis",)}
        if w:
            J["frontAxleZ"], J["rearAxleZ"] = g3(w["wheel_FL"][0])[2], g3(w["wheel_RL"][0])[2]
            J["wheels"] = {k: g3(v[0]) for k, v in w.items()}
        if "steering_wheel" in M.nodes:
            p, R = M.nodes["steering_wheel"]
            J["steeringWheel"] = dict(node="steering_wheel", position=g3(p), rotation=quat(C2G @ R @ C2G.T), localAxis=[0, 1, 0], axis=g3(R @ [0, 0, 1]))
        V = np.concatenate([M.world(g, n)[0] for g, m, n in M.parts if n == "body" and m.startswith(("paint", "trim", "metal"))])
        J["length"] = round(float(np.ptp(V[:, 1])), 3)
        J["points"] = {k: g3(p) for k, (p, R) in M.empties.items()}
        J["triangles"] = tris
        J["materials"] = dict(lod0=M.material_names, lod1=lods[1], lod2=lods[2])
        J["paint"] = M.mats["paint_body"]["c"] if "paint_body" in M.mats else None
        json.dump(J, open(os.path.join(out, name + ".part.json"), "w"))
        print(name, tris, lods, round(time.time() - t, 1), "s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or [*HERO, *TRAFFIC])
