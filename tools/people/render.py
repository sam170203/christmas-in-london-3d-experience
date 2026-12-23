"""Cycles previews. Everything internal is Y up / +Z forward; Blender is Z up, so (x,y,z)->(x,-z,y)."""
import math, numpy as np, bpy

TB = lambda v: np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mesh_obj(name, v, f, mat=None, col=None, uv=None, normals=None, smooth=True, loc=(0, 0, 0)):
    """f: (n,3|4) int array; col: per-vertex linear RGB; uv: per-corner (n,k,2)"""
    me = bpy.data.meshes.new(name)
    vb = TB(np.asarray(v, float)) + np.array([loc[0], -loc[2], loc[1]])
    f = np.asarray(f); k = f.shape[1]
    if k == 4:
        deg = f[:, 2] == f[:, 3]
        faces = [list(q[:3]) if d else list(q) for q, d in zip(f.tolist(), deg)]
        me.from_pydata(vb.tolist(), [], faces)
    else:
        me.vertices.add(len(vb)); me.vertices.foreach_set('co', vb.astype(np.float32).ravel())
        me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel())
        me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype=np.int32))
        me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), smooth))
    if uv is not None and k == 3:
        l = me.uv_layers.new(name='uv'); l.data.foreach_set('uv', np.asarray(uv, np.float32).ravel())
    if col is not None:
        a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        c = np.ones((len(vb), 4), np.float32); c[:, :3] = col
        a.data.foreach_set('color', c.ravel())
    if normals is not None:
        me.normals_split_custom_set_from_vertices(TB(normals).tolist())
    me.validate(clean_customdata=False)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o


def material(name='m', color=(.5, .5, .5), rough=.75, vcol=False, tex=None, ntex=None, rtex=None, sheen=0., alpha=False, nstrength=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    if vcol:
        n = nt.nodes.new('ShaderNodeVertexColor'); n.layer_name = 'Col'; nt.links.new(n.outputs[0], b.inputs['Base Color'])
    if tex is not None:
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = image(name + 'c', tex, True)
        nt.links.new(n.outputs[0], b.inputs['Base Color'])
        if alpha: nt.links.new(n.outputs[1], b.inputs['Alpha'])
    if rtex is not None:
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = image(name + 'r', rtex, False); nt.links.new(n.outputs[0], b.inputs['Roughness'])
    if ntex is not None:
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = image(name + 'n', ntex, False)
        q = nt.nodes.new('ShaderNodeNormalMap'); q.inputs['Strength'].default_value = nstrength
        nt.links.new(n.outputs[0], q.inputs['Color']); nt.links.new(q.outputs[0], b.inputs['Normal'])
    return m


def image(name, a, srgb):
    """a: float (h,w,3|4), row 0 = v 0 (bottom)"""
    h, w = a.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=True, float_buffer=False)
    im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    p = np.ones((h, w, 4), np.float32); p[..., :a.shape[2]] = a
    im.pixels.foreach_set(p.ravel()); im.pack()
    return im


def light(kind, loc, target, energy, color, size=.5):
    d = bpy.data.lights.new('l', kind); d.energy = energy; d.color = color
    if kind == 'AREA': d.size = size
    o = bpy.data.objects.new('l', d); bpy.context.scene.collection.objects.link(o)
    _aim(o, loc, target); return o


def _aim(o, loc, target):
    from mathutils import Vector
    L, T = Vector((loc[0], -loc[2], loc[1])), Vector((target[0], -target[2], target[1]))
    o.location = L; o.rotation_euler = (T - L).to_track_quat('-Z', 'Y').to_euler()


def street_light(c=(0, 1, 0), k=1.):
    """warm key from a shop window, cool sky fill, warm rim"""
    c = np.array(c, float)
    light('AREA', c + [-1.8, 1.2, 2.4], c, 95 * k, (1, .74, .48), 1.2)
    light('AREA', c + [2.4, 1.6, 1.0], c, 34 * k, (1, .82, .62), .8)
    light('AREA', c + [.8, 2.2, -2.2], c, 60 * k, (1, .70, .42), .6)
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.10, .13, .20, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .9


def render(path, eye, target, size=(480, 720), fov=30, samples=24, threads=2):
    s = bpy.context.scene
    cd = bpy.data.cameras.new('c'); cd.sensor_fit = 'VERTICAL'; cd.angle_y = math.radians(fov)
    cam = bpy.data.objects.new('c', cd); s.collection.objects.link(cam); _aim(cam, eye, target); s.camera = cam
    s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = True
    s.cycles.max_bounces = 3; s.cycles.use_adaptive_sampling = True
    s.render.threads_mode = 'FIXED'; s.render.threads = threads
    s.render.resolution_x, s.render.resolution_y = size
    s.view_settings.view_transform = 'AgX'; s.render.image_settings.file_format = 'PNG'
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
