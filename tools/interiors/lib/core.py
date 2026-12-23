"""Core of the window-diorama kit: scene set-up, geometry helpers, lights, ortho colour+depth render, export.

Set space (Blender, Z up): opening x -1.6..1.6, z 0..2.6; glass at y = 0; set runs back along +y to 2.4 m.
Everything is built from code so any window can be rebuilt from scratch.
"""
import math, os, random
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix, Euler

SCRATCH = os.environ.get('INTERIORS_SCRATCH', '/tmp/christmas-in-london/interiors')
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
TAU = math.tau
pi = math.pi


class Spec:
    """Opening being rendered (metres) and output size."""
    w, h, depth = 3.2, 2.6, 2.4
    rx, ry = 1024, 832


SPEC = Spec()


# ------------------------------------------------------------------ scene
def reset(seed=1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(seed)
    np.random.seed(seed)
    from . import mats
    mats._cache.clear()
    from . import props
    for m in props.MODULES:
        if hasattr(m, '_cache'):
            m._cache.clear()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.012, 0.014, 0.022, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
    return sc


def world(col, strength=1.0):
    n = bpy.context.scene.world.node_tree.nodes['Background']
    n.inputs[0].default_value = (*col, 1)
    n.inputs[1].default_value = strength


def link(ob):
    if ob.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(ob)
    return ob


def smooth(me, angle=None):
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), dtype=bool))
    if angle is not None:
        me.set_sharp_from_angle(angle=math.radians(angle))


def mesh(name, verts, faces, mat=None, smooth_angle=40, uvs=None):
    """uvs: per-vertex (n,2) array."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(int(i) for i in f) for f in faces])
    me.update()
    if uvs is not None:
        uvs = np.asarray(uvs, dtype=np.float32)
        lay = me.uv_layers.new(name='UVMap')
        li = np.empty(len(me.loops), dtype=np.int32)
        me.loops.foreach_get('vertex_index', li)
        lay.data.foreach_set('uv', uvs[li].ravel())
    if smooth_angle is not None:
        smooth(me, smooth_angle)
    ob = bpy.data.objects.new(name, me)
    if mat is not None:
        for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
            me.materials.append(m)
    return link(ob)


def place(ob, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    ob.location = loc
    ob.rotation_euler = Euler([math.radians(a) for a in rot]) if not isinstance(rot, Euler) else rot
    ob.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    return ob


def dup(ob, loc=None, rot=None, scale=None, mat=None):
    """Linked duplicate, children included."""
    n = ob.copy()
    link(n)
    if mat is not None and n.data and hasattr(n.data, 'materials'):
        n.data = ob.data.copy()
        n.data.materials.clear()
        n.data.materials.append(mat)
    for c in ob.children:
        d = dup(c)
        d.parent = n
        d.matrix_parent_inverse = c.matrix_parent_inverse.copy()
    if loc is not None:
        n.location = loc
    if rot is not None:
        n.rotation_euler = [math.radians(a) for a in rot]
    if scale is not None:
        n.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    return n


def group(obs, name='grp', loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    e = bpy.data.objects.new(name, None)
    link(e)
    for o in obs:
        if o is None:
            continue
        if o.parent is None:
            o.parent = e
    return place(e, loc, rot, scale)


def hide(ob, on=True):
    """Hide an object tree (used for library masters)."""
    ob.hide_render = on
    for c in ob.children:
        hide(c, on)
    return ob


def nodepth(ob):
    """Leave out of the depth map (clear glass panes, falling snow, glows)."""
    ob['nodepth'] = 1
    for c in ob.children:
        nodepth(c)
    return ob


def backdrop():
    """Everything built so far is the empty set (walls, floor, drapes): it gets its own plate behind the props."""
    for ob in bpy.data.objects:
        ob['bd'] = 1


def remove(ob):
    bpy.data.objects.remove(ob, do_unlink=True)


# ------------------------------------------------------------------ geometry
def spline(pts, n=48, closed=False):
    """Catmull-Rom through points (any dimension)."""
    p = np.asarray(pts, float)
    if closed:
        p = np.vstack([p[-1], p, p[0], p[1]])
    else:
        p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    segs = len(p) - 3
    t = np.linspace(0, segs, n, endpoint=not closed)
    i = np.minimum(t.astype(int), segs - 1)
    f = (t - i)[:, None]
    a, b, c, d = p[i], p[i + 1], p[i + 2], p[i + 3]
    return 0.5 * ((2 * b) + (-a + c) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (-a + 3 * b - 3 * c + d) * f ** 3)


def grid_faces(nu, nv, wrap_u=False, wrap_v=False, off=0):
    """Verts are ordered [v][u]."""
    f = []
    for j in range(nv - (0 if wrap_v else 1)):
        for i in range(nu - (0 if wrap_u else 1)):
            a = j * nu + i
            b = j * nu + (i + 1) % nu
            c = ((j + 1) % nv) * nu + (i + 1) % nu
            d = ((j + 1) % nv) * nu + i
            f.append((a + off, b + off, c + off, d + off))
    return f


def lathe(profile, mat=None, seg=48, name='lathe', smooth_pts=0, angle=35, cap=False, squash=1.0, fn=None):
    """Revolve [(r,z),...] about Z. smooth_pts>0 resamples as a spline. fn(verts,theta,profile_index)->verts."""
    p = np.asarray(profile, float)
    if smooth_pts:
        p = spline(p, smooth_pts)
        p[:, 0] = np.maximum(p[:, 0], 0)
    th = np.linspace(0, TAU, seg, endpoint=False)
    V = np.stack([np.outer(p[:, 0], np.cos(th)), np.outer(p[:, 0], np.sin(th)) * squash,
                  np.repeat(p[:, 1][:, None], seg, 1)], -1)
    if fn is not None:
        V = fn(V, th, p)
    F = grid_faces(seg, len(p), wrap_u=True)
    V = V.reshape(-1, 3)
    if cap:
        F.append(tuple(reversed(range(seg))))
        F.append(tuple(range((len(p) - 1) * seg, len(p) * seg)))
    L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    uv = np.stack([np.tile(th / TAU, len(p)), np.repeat(L / max(L[-1], 1e-6), seg)], -1)
    return mesh(name, V, F, mat, angle, uv)


def rad(e, p):
    """Radial multiplier for lathe(fn=...): scales x and y by e, broadcast over the profile."""
    e = np.asarray(e, float)
    e = np.broadcast_to(e, (len(p), e.shape[-1]))
    return np.stack([e, e, np.ones_like(e)], -1)


def loft(rings, mat=None, name='loft', closed_ring=True, cap=True, angle=50, uvscale=None):
    R = np.asarray(rings, float)
    nv, nu = R.shape[:2]
    F = grid_faces(nu, nv, wrap_u=closed_ring)
    if cap and closed_ring:
        F.append(tuple(reversed(range(nu))))
        F.append(tuple(range((nv - 1) * nu, nv * nu)))
    uv = np.stack(np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)), -1).reshape(-1, 2)
    if uvscale:
        uv = uv * np.array(uvscale)
    return mesh(name, R.reshape(-1, 3), F, mat, angle, uv)


def sheet(fn, nu, nv, mat=None, name='sheet', thick=0.0, angle=180, wrap_u=False, uvscale=(1, 1), subsurf=0):
    """Parametric surface fn(U,V)->(x,y,z) arrays with U,V in 0..1."""
    u = np.linspace(0, 1, nu, endpoint=not wrap_u)
    v = np.linspace(0, 1, nv)
    U, W = np.meshgrid(u, v)
    x, y, z = fn(U, W)
    V = np.stack([np.broadcast_to(a, U.shape) for a in (x, y, z)], -1).reshape(-1, 3)
    uv = np.stack([U.ravel() * uvscale[0], W.ravel() * uvscale[1]], -1)
    ob = mesh(name, V, grid_faces(nu, nv, wrap_u=wrap_u), mat, angle, uv)
    if thick:
        m = ob.modifiers.new('s', 'SOLIDIFY')
        m.thickness = thick
        m.offset = 0
    if subsurf:
        m = ob.modifiers.new('ss', 'SUBSURF')
        m.levels = m.render_levels = subsurf
    return ob


def box(w, d, h, mat=None, bevel=0.004, seg=2, loc=(0, 0, 0), rot=(0, 0, 0), name='box', base=True, taper=1.0):
    """Bevelled box, origin at bottom centre (base=True)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        s = taper if v.co.z > 0 else 1.0
        v.co = Vector((v.co.x * w * s, v.co.y * d * s, v.co.z * h + (h / 2 if base else 0)))
    uvl = bm.loops.layers.uv.new('UVMap')
    if bevel > 0:
        b = min(bevel, min(w, d, h) * 0.45)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b, segments=seg, profile=0.5, affect='EDGES')
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            l[uvl].uv = (c.y, c.z) if ax == 0 else ((c.x, c.z) if ax == 1 else (c.x, c.y))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    smooth(me, 40)
    ob = bpy.data.objects.new(name, me)
    if mat:
        me.materials.append(mat)
    link(ob)
    return place(ob, loc, rot)


def cyl(r, h, mat=None, bevel=0.003, seg=40, loc=(0, 0, 0), rot=(0, 0, 0), name='cyl', r2=None):
    r2 = r if r2 is None else r2
    b = min(bevel, r * 0.4, h * 0.4)
    p = [(0, 0), (r - b, 0), (r - b * 0.3, b * 0.3), (r, b), (r2, h - b), (r2 - b * 0.3, h - b * 0.3), (r2 - b, h), (0, h)]
    return place(lathe(p, mat, seg, name), loc, rot)


def ball(r, mat=None, loc=(0, 0, 0), seg=32, name='ball', scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(6, seg // 2), radius=r)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    smooth(me)
    ob = bpy.data.objects.new(name, me)
    if mat:
        me.materials.append(mat)
    link(ob)
    return place(ob, loc, (0, 0, 0), scale)


def tube(pts, r, mat=None, name='tube', cyclic=False, seg=6, radii=None, smooth_n=0):
    p = np.asarray(pts, float)
    if smooth_n:
        p = spline(p, smooth_n, cyclic)
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = max(1, seg // 2)
    cu.use_fill_caps = True
    s = cu.splines.new('POLY')
    s.points.add(len(p) - 1)
    s.points.foreach_set('co', np.hstack([p, np.ones((len(p), 1))]).ravel())
    if radii is not None:
        s.points.foreach_set('radius', np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(radii)), radii))
    s.use_cyclic_u = cyclic
    s.use_smooth = True
    ob = bpy.data.objects.new(name, cu)
    if mat:
        cu.materials.append(mat)
    return link(ob)


def tubes(paths, r, mat=None, name='tubes', seg=4, cyclic=False):
    """Many tubes in one curve object."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = max(1, seg // 2)
    cu.use_fill_caps = True
    for p in paths:
        p = np.asarray(p, float)
        s = cu.splines.new('POLY')
        s.points.add(len(p) - 1)
        s.points.foreach_set('co', np.hstack([p, np.ones((len(p), 1))]).ravel())
        s.use_smooth = True
        s.use_cyclic_u = cyclic
    ob = bpy.data.objects.new(name, cu)
    if mat:
        cu.materials.append(mat)
    return link(ob)


def shape(polys, depth=0.01, mat=None, bevel=0.0, name='shape', holes=(), plane='XZ', bev_seg=2):
    """Filled 2D outline(s) extruded; drawn in XZ (facing -Y) by default."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'
    cu.extrude = max(depth / 2 - bevel, 0)
    cu.bevel_depth = bevel
    cu.bevel_resolution = bev_seg
    for poly in list(polys) + list(holes):
        poly = np.asarray(poly, float)
        s = cu.splines.new('POLY')
        s.points.add(len(poly) - 1)
        s.points.foreach_set('co', np.hstack([poly, np.zeros((len(poly), 1)), np.ones((len(poly), 1))]).ravel())
        s.use_cyclic_u = True
    ob = bpy.data.objects.new(name, cu)
    if mat:
        cu.materials.append(mat)
    link(ob)
    if plane == 'XZ':
        ob.rotation_euler = (pi / 2, 0, 0)
    e = bpy.data.objects.new(name + '_g', None)
    link(e)
    ob.parent = e
    return e


_fonts = {}


def font(name, weight=400, style='normal'):
    """OFL fonts from @fontsource (woff2 -> ttf in scratch)."""
    key = (name, weight, style)
    if key in _fonts:
        return _fonts[key]
    out = f'{SCRATCH}/fonts/{name}-{weight}-{style}.ttf'
    if not os.path.exists(out):
        from fontTools.ttLib import TTFont
        os.makedirs(os.path.dirname(out), exist_ok=True)
        f = TTFont(f'{SCRATCH}/fonts_npm/node_modules/@fontsource/{name}/files/{name}-latin-{weight}-{style}.woff2')
        f.flavor = None
        f.save(out)
    _fonts[key] = out
    return out


def text(s, fnt, size=0.2, mat=None, extrude=0.004, bevel=0.0, align='CENTER', spacing=1.0, name='text', weight=400):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = s
    path = font(fnt, weight)
    ft = None
    for f in bpy.data.fonts:
        if f.filepath == path:
            ft = f
    cu.font = ft or bpy.data.fonts.load(path)
    cu.size = size
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.align_x = align
    cu.align_y = 'CENTER'
    cu.space_character = spacing
    ob = bpy.data.objects.new(name, cu)
    if mat:
        cu.materials.append(mat)
    link(ob)
    ob.rotation_euler = (pi / 2, 0, 0)
    e = bpy.data.objects.new(name + '_g', None)
    link(e)
    ob.parent = e
    return e


def to_mesh(ob):
    """Bake modifiers/curve to a plain mesh object."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    n = bpy.data.objects.new(ob.name + '_m', me)
    link(n)
    n.matrix_world = ob.matrix_world.copy()
    bpy.data.objects.remove(ob, do_unlink=True)
    return n


def join(obs, name='joined'):
    """Join mesh objects (materials kept). Curves are converted first. Parents are flattened."""
    bpy.context.view_layer.update()
    leaves = []

    def walk(o):
        if o.type in ('MESH', 'CURVE', 'FONT'):
            leaves.append(o)
        for c in o.children:
            walk(c)
    for o in obs:
        walk(o)
    dg = bpy.context.evaluated_depsgraph_get()
    V, F, MI, S, UV, mats, vo = [], [], [], [], [], [], 0
    for o in leaves:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
        n = len(me.vertices)
        if n == 0:
            continue
        co = np.empty(n * 3)
        me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)
        M = np.array(o.matrix_world)
        co = co @ M[:3, :3].T + M[:3, 3]
        mp = []
        for m in (me.materials if len(me.materials) else [None]):
            if m not in mats:
                mats.append(m)
            mp.append(mats.index(m))
        flip = np.linalg.det(M[:3, :3]) < 0
        uvl = me.uv_layers.active
        for p in me.polygons:
            vi = [v + vo for v in p.vertices]
            uv = [tuple(uvl.data[l].uv) for l in p.loop_indices] if uvl else [(0, 0)] * len(vi)
            if flip:
                vi, uv = vi[::-1], uv[::-1]
            F.append(vi)
            UV.extend(uv)
            MI.append(mp[min(p.material_index, len(mp) - 1)])
            S.append(p.use_smooth)
        V.append(co)
        vo += n
        bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.vstack(V).tolist(), [], F)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', np.array(MI, dtype=np.int32))
    me.polygons.foreach_set('use_smooth', np.array(S, dtype=bool))
    lay = me.uv_layers.new(name='UVMap')
    lay.data.foreach_set('uv', np.array(UV, dtype=np.float32).ravel())
    me.update()
    me.set_sharp_from_angle(angle=math.radians(40))
    ob = bpy.data.objects.new(name, me)

    def kill(o):
        for c in list(o.children):
            kill(c)
        bpy.data.objects.remove(o, do_unlink=True)
    for o in obs:
        kill(o)
    return link(ob)


def noise1(x, seed=0, octaves=3):
    """Smooth 1D noise, vectorised."""
    x = np.asarray(x, float)
    out = np.zeros_like(x)
    amp = 1.0
    for o in range(octaves):
        rs = np.random.RandomState(seed * 31 + o)
        t = rs.uniform(-1, 1, 1024)
        xi = np.floor(x).astype(int)
        f = x - xi
        f = f * f * (3 - 2 * f)
        out += amp * (t[xi % 1024] * (1 - f) + t[(xi + 1) % 1024] * f)
        x = x * 2.03 + 17.3
        amp *= 0.5
    return out


# ------------------------------------------------------------------ lights
def kelvin(k, wb=3700):
    """Blackbody tint as a camera balanced for `wb` sees it (linear, max 1)."""
    c = _bb(k) / _bb(wb)
    return tuple(float(x) for x in c / c.max())


def _bb(k):
    t = k / 100.0
    r = 255 if t <= 66 else 329.7 * (t - 60) ** -0.1332
    g = 99.47 * math.log(t) - 161.12 if t <= 66 else 288.1 * (t - 60) ** -0.0755
    b = 255 if t >= 66 else (0 if t <= 19 else 138.5 * math.log(t - 10) - 305.04)
    return np.clip(np.array([r, g, b]) / 255, 0.002, 1) ** 2.2


WARM = kelvin(2900)
CANDLE = kelvin(2100)
NEUTRAL = kelvin(3800)
COOL = kelvin(6500)


def aim(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


def spot(loc, target, power=60, col=WARM, angle=38, blend=0.6, r=0.02):
    l = bpy.data.lights.new('spot', 'SPOT')
    l.energy = power
    l.color = col
    l.spot_size = math.radians(angle)
    l.spot_blend = blend
    l.shadow_soft_size = r
    o = link(bpy.data.objects.new('spot', l))
    o.location = loc
    return aim(o, target)


def area(loc, target, size=(1, 1), power=20, col=WARM, spread=180):
    l = bpy.data.lights.new('area', 'AREA')
    l.energy = power
    l.color = col
    l.shape = 'RECTANGLE'
    l.size, l.size_y = size
    l.spread = math.radians(spread)
    o = link(bpy.data.objects.new('area', l))
    o.location = loc
    o.visible_camera = False
    return aim(o, target)


def point(loc, power=5, col=WARM, r=0.02):
    l = bpy.data.lights.new('pt', 'POINT')
    l.energy = power
    l.color = col
    l.shadow_soft_size = r
    o = link(bpy.data.objects.new('pt', l))
    o.location = loc
    o.visible_camera = False
    return o


# ------------------------------------------------------------------ render
def camera(spec=SPEC):
    cam = bpy.data.cameras.new('c')
    cam.type = 'ORTHO'
    cam.ortho_scale = max(spec.w, spec.h)
    cam.clip_start = 0.001
    cam.clip_end = 50
    o = link(bpy.data.objects.new('c', cam))
    o.location = (0, -0.001, spec.h / 2)
    o.rotation_euler = (pi / 2, 0, 0)
    bpy.context.scene.camera = o
    return o


def _read_exr(path):
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = 'Non-Color'
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1, :, :3].copy()


def render_color(path, spec=SPEC, samples=96, scale=1.0, threads=2, bounces=7):
    sc = bpy.context.scene
    c = sc.cycles
    c.device = 'CPU'
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.035
    c.adaptive_min_samples = max(16, samples // 4)
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.denoising_prefilter = 'ACCURATE'
    c.max_bounces = bounces
    c.diffuse_bounces = 2
    c.glossy_bounces = 3
    c.transmission_bounces = 7
    c.transparent_max_bounces = 24
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.sample_clamp_indirect = 4
    c.sample_clamp_direct = 0
    c.blur_glossy = 0.5
    c.use_light_tree = True
    c.pixel_filter_type = 'BLACKMAN_HARRIS'
    c.filter_width = 1.4
    c.seed = 3
    r = sc.render
    r.threads_mode = 'FIXED'
    r.threads = threads
    r.resolution_x = int(spec.rx * scale)
    r.resolution_y = int(spec.ry * scale)
    r.resolution_percentage = 100
    r.film_transparent = False
    r.use_persistent_data = False
    im = r.image_settings
    im.file_format = 'OPEN_EXR'
    im.color_depth = '16'
    im.color_mode = 'RGB'
    sc.view_settings.view_transform = 'Standard'
    camera(spec)
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    return _read_exr(path)


def bake_modifiers():
    """Copies of one mesh with the same modifiers become true instances (saves gigabytes in Cycles)."""
    sets = {}
    for o in bpy.data.objects:
        if o.type == 'MESH' and len(o.modifiers) and o.data.users > 1 and not o.hide_render:
            k = (o.data.name,) + tuple((m.type, round(getattr(m, 'width', 0), 5), getattr(m, 'segments', 0), round(getattr(m, 'thickness', 0), 5), getattr(m, 'levels', 0)) for m in o.modifiers)
            sets.setdefault(k, []).append(o)
    sets = {k: v for k, v in sets.items() if len(v) > 1}
    if not sets:
        return
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    new = {k: bpy.data.meshes.new_from_object(v[0].evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg) for k, v in sets.items()}
    for k, v in sets.items():
        for o in v:
            o.modifiers.clear()
            o.data = new[k]


def render_back(path, spec=SPEC, samples=48, scale=.5, threads=2):
    """Plate of the empty set. Props keep casting shadows and showing in reflections but the camera ignores them."""
    obs = [o for o in bpy.data.objects if o.type not in ('LIGHT', 'CAMERA', 'EMPTY') and not o.get('bd') and not o.hide_render]
    for o in obs:
        o.visible_camera = False
        o.visible_glossy = False
    bpy.data.objects.remove(bpy.context.scene.camera, do_unlink=True)
    a = render_color(path, spec, samples, scale, threads)
    for o in obs:
        o.visible_camera = True
        o.visible_glossy = True
    return a


def render_depth(path, spec=SPEC, scale=1.0, threads=2, rear=False):
    """1 spp pass, emission = y / depth, no filtering. Returns float array 0..1 (0 = glass)."""
    sc = bpy.context.scene
    m = bpy.data.materials.new('depth')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    g = nt.nodes.new('ShaderNodeNewGeometry')
    s = nt.nodes.new('ShaderNodeSeparateXYZ')
    d = nt.nodes.new('ShaderNodeMath')
    d.operation = 'DIVIDE'
    d.inputs[1].default_value = spec.depth
    e = nt.nodes.new('ShaderNodeEmission')
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(g.outputs['Position'], s.inputs[0])
    nt.links.new(s.outputs['Y'], d.inputs[0])
    nt.links.new(d.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], o.inputs[0])
    hidden = [ob for ob in bpy.data.objects if ob.get('nodepth') and not ob.hide_render]
    for ob in hidden:
        ob.hide_render = True
    lights = [ob for ob in bpy.data.objects if ob.type == 'LIGHT' and not ob.hide_render]
    for ob in lights:
        ob.hide_render = True
    sc.view_layers[0].material_override = m
    wn = sc.world.node_tree.nodes['Background']
    keep = (tuple(wn.inputs[0].default_value), wn.inputs[1].default_value)
    wn.inputs[0].default_value = (1, 1, 1, 1)
    wn.inputs[1].default_value = 1
    c = sc.cycles
    c.samples = 1
    c.use_adaptive_sampling = False
    c.use_denoising = False
    c.pixel_filter_type = 'BOX'
    c.filter_width = 0.01
    c.max_bounces = 0
    r = sc.render
    r.resolution_x = int(spec.rx * scale)
    r.resolution_y = int(spec.ry * scale)
    r.threads_mode = 'FIXED'
    r.threads = threads
    r.image_settings.file_format = 'OPEN_EXR'
    r.image_settings.color_depth = '16'
    r.filepath = path
    if sc.camera is None:
        camera(spec)
    if rear:                                # look from behind at the props alone: where do they end?
        for ob in bpy.data.objects:
            if ob.get('bd') and not ob.hide_render:
                ob.hide_render = True
                hidden.append(ob)
        cam = camera(spec)
        cam.location.y = spec.depth
        cam.rotation_euler = (pi / 2, 0, pi)
        wn.inputs[1].default_value = 0
    bpy.ops.render.render(write_still=True)
    sc.view_layers[0].material_override = None
    for ob in hidden + lights:
        ob.hide_render = False
    if rear:
        wn.inputs[0].default_value, wn.inputs[1].default_value = keep
        return np.clip(_read_exr(path)[:, ::-1, 0], 0, 1)
    wn.inputs[0].default_value = keep[0]
    wn.inputs[1].default_value = keep[1]
    return np.clip(_read_exr(path)[:, :, 0], 0, 1)
