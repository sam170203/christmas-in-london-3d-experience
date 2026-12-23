"""Cycles previews of exported GLBs at dusk on a wet street.
usage: preview.py file.glb outdir view [view...] [--clay] [--res=WxH] [--spp=N] [--ev=X] [--sky=X] [--threads=N]
views: a name from V below, "px,py,pz:tx,ty,tz:lens[:label]" in glTF space, or empty:<name>[:yaw:pitch:lens]"""
import sys, os, math, random
import bpy
from mathutils import Vector
args = [a for a in sys.argv[1:] if not a.startswith("--")]
opt = {a.split("=")[0]: (a.split("=") + [""])[1] for a in sys.argv[1:] if a.startswith("--")}
glb, out, views = args[0], args[1], args[2:]
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=glb)
mesh = [o for o in S.objects if o.type == "MESH"]
pts = [o.matrix_world @ Vector(c) for o in mesh for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
L, W, H = hi.y - lo.y, hi.x - lo.x, hi.z - lo.z
clay = "--clay" in opt
for m in bpy.data.materials:
    if not m.use_nodes:
        continue
    b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not b:
        continue
    nt = m.node_tree
    if m.name.startswith(("emit", "glass")):
        continue
    at = nt.nodes.new("ShaderNodeVertexColor")
    at.layer_name = "Color"
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs[0].default_value = 1
    ln = b.inputs["Base Color"].links
    if ln:
        nt.links.new(ln[0].from_socket, mx.inputs[6])
    else:
        mx.inputs[6].default_value = b.inputs["Base Color"].default_value
    nt.links.new(at.outputs[0], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    if clay:
        for l in list(b.inputs["Base Color"].links):
            nt.links.remove(l)
        g = .05 if m.name.startswith(("rubber", "trim")) else .55
        b.inputs["Base Color"].default_value = (g, g, g, 1)
        b.inputs["Metallic"].default_value = 0
        b.inputs["Roughness"].default_value = .25


def mat(name, col, rough, emit=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*col, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def plane(name, c, sx, sy, rot, m):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-sx / 2, -sy / 2, 0), (sx / 2, -sy / 2, 0), (sx / 2, sy / 2, 0), (-sx / 2, sy / 2, 0)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new(name, me)
    o.location, o.rotation_euler = c, rot
    me.materials.append(m)
    S.collection.objects.link(o)
    return o


def lamp(p, col, e, size=.5):
    l = bpy.data.lights.new("a", "POINT")
    l.energy, l.color, l.shadow_soft_size = e, col, size
    o = bpy.data.objects.new("a", l)
    o.location = p
    S.collection.objects.link(o)


# wet asphalt: puddles come from a broad noise in roughness
gm = mat("asphalt", (.022, .023, .025), .3)
nt = gm.node_tree
b = nt.nodes["Principled BSDF"]
tc = nt.nodes.new("ShaderNodeTexCoord")
n1 = nt.nodes.new("ShaderNodeTexNoise")
n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value = .9, 4
n2 = nt.nodes.new("ShaderNodeTexNoise")
n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = 90, 3
r = nt.nodes.new("ShaderNodeMapRange")
for k, v in ((1, .42), (2, .62), (3, .06), (4, .45)):
    r.inputs[k].default_value = v
bp = nt.nodes.new("ShaderNodeBump")
bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .12, .01
nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
nt.links.new(n1.outputs[0], r.inputs[0])
nt.links.new(r.outputs[0], b.inputs["Roughness"])
nt.links.new(n2.outputs[0], bp.inputs["Height"])
nt.links.new(bp.outputs[0], b.inputs["Normal"])
plane("ground", (0, 0, 0), 80, 80, (0, 0, 0), gm)
# a street of lit shop windows on both sides, for the paint to reflect
random.seed(3)
warm = [mat("w%d" % i, c, .5, e) for i, (c, e) in enumerate(
    [((1, .62, .28), 1.6), ((1, .74, .45), 2.2), ((1, .5, .2), 1.3), ((.85, .85, 1), 1)])]
wall = mat("wall", (.10, .09, .08), .8)
for sx in (-1, 1):
    plane("wall", (sx * 11, 0, 7), 14, 60, (0, math.pi / 2, 0), wall)
    for k in range(-5, 6):
        plane("shop", (sx * 10.9, k * 5.2, 1.7), 2.3, 3.8, (0, math.pi / 2, 0), warm[random.randrange(4)])
        for u in (6, 9.4):
            if random.random() < .45:
                plane("win", (sx * 10.9, k * 5.2, u), 1.9, 1.2, (0, math.pi / 2, 0), warm[random.randrange(4)])
if clay:
    lamp((5, -6, 6), (1, 1, 1), 900, 1.5)
else:
    for p in ((6.5, -8, 5), (-6.5, 1, 5), (6.5, 9, 5), (-6.5, -14, 5), (-6.5, 14, 5)):
        lamp(p, (1, .76, .50), 900, .25)
w = bpy.data.worlds.new("w")
S.world = w
w.use_nodes = True
nt = w.node_tree
bg = nt.nodes["Background"]
tc = nt.nodes.new("ShaderNodeTexCoord")
sp = nt.nodes.new("ShaderNodeSeparateXYZ")
cr = nt.nodes.new("ShaderNodeValToRGB")
cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = .45, (.30, .22, .22, 1)
cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 1, (.05, .08, .17, 1)
e = cr.color_ramp.elements.new(.6)
e.color = (.13, .16, .27, 1)
mp = nt.nodes.new("ShaderNodeMapRange")
mp.inputs[1].default_value = -1
nt.links.new(tc.outputs["Generated"], sp.inputs[0])
nt.links.new(sp.outputs[2], mp.inputs[0])
nt.links.new(mp.outputs[0], cr.inputs[0])
nt.links.new(cr.outputs[0], bg.inputs[0])
bg.inputs[1].default_value = float(opt.get("--sky") or (1.6 if clay else 1.3))

S.render.engine = "CYCLES"
S.cycles.device = "CPU"
S.render.threads_mode = "FIXED"
S.render.threads = int(opt.get("--threads") or 2)
S.cycles.samples = int(opt.get("--spp") or 40)
S.cycles.use_denoising = True
S.cycles.denoiser = "OPENIMAGEDENOISE"
S.cycles.max_bounces, S.cycles.transparent_max_bounces = 6, 16
S.cycles.use_adaptive_sampling = True
S.cycles.sample_clamp_indirect = 4
S.render.resolution_x, S.render.resolution_y = (int(v) for v in (opt.get("--res") or "900x560").split("x"))
S.view_settings.view_transform = "AgX"
S.view_settings.look = "AgX - Medium High Contrast"
S.view_settings.exposure = float(opt.get("--ev") or 0)
S.render.image_settings.file_format = "PNG"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
S.collection.objects.link(cam)
S.camera = cam
cam.data.clip_start = .02


def g2b(p):
    return Vector((p[0], -p[2], p[1]))


R = max(L, 2.2 * H)
V = {  # glTF space: front +Z, vehicle's left +X
    "f34": ((W * .5 + R * .62, H * .55 + .35, L * .5 + R * .62), (0, H * .42, L * .08), 45),
    "f34r": ((-W * .5 - R * .62, H * .55 + .35, L * .5 + R * .62), (0, H * .42, L * .08), 45),
    "front": ((0, H * .5, L * .5 + R * 1.5), (0, H * .47, 0), 62),
    "rear": ((0, H * .5, -L * .5 - R * 1.5), (0, H * .47, 0), 62),
    "left": ((R * 2.1, H * .5, 0), (0, H * .46, 0), 62),
    "right": ((-R * 2.1, H * .5, 0), (0, H * .46, 0), 62),
    "r34": ((W * .5 + R * .62, H * .6 + .35, -L * .5 - R * .62), (0, H * .42, -L * .08), 45),
    "r34r": ((-W * .5 - R * .62, H * .6 + .35, -L * .5 - R * .62), (0, H * .42, -L * .08), 45),
    "top": ((0, H + R * 1.7, .01), (0, 0, 0), 50),
}
for i, v in enumerate(views):
    if v in V:
        p, t, f = V[v]
        p, t, nm = g2b(p), g2b(t), v
    elif v.startswith("empty:"):
        q = v.split(":")
        o = bpy.data.objects[q[1]]
        yaw = float(q[2]) if len(q) > 2 else 0
        pitch = float(q[3]) if len(q) > 3 else 0
        f = float(q[4]) if len(q) > 4 else 20
        p = o.matrix_world.translation.copy()
        y, pt = math.radians(yaw), math.radians(pitch)
        t = p + Vector((math.sin(y) * math.cos(pt), -math.cos(y) * math.cos(pt), math.sin(pt)))   # yaw + = left
        nm = q[1] + (f"_{int(yaw)}" if yaw else "")
    else:
        a = v.split(":")
        p, t, f = g2b([float(x) for x in a[0].split(",")]), g2b([float(x) for x in a[1].split(",")]), float(a[2])
        nm = a[3] if len(a) > 3 else "v%d" % i
    if v.startswith("empty:") and "--cabin" in opt:
        lamp(p + Vector((0, .25, .12)), (1, .8, .55), float(opt["--cabin"] or 6), .1)
    cam.location = p
    cam.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = f
    S.render.filepath = os.path.join(out, nm + ".png")
    bpy.ops.render.render(write_still=True)
