import bpy, numpy as np, core
from core import *
_f={}
def text(s,h,m,font='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',depth=0.,align='CENTER',w=None,track=1.):
    """flat (or extruded) lettering in XY facing +Z; h = cap height; centred at origin; optional max width w; left out of distant versions"""
    if core.LOD: return Part()
    c=bpy.data.curves.new('t','FONT'); c.body=s; c.size=h/.73; c.align_x=align; c.resolution_u=2; c.extrude=depth/2; c.space_character=track
    if font: c.font=_f.setdefault(font,bpy.data.fonts.load(font,check_existing=True)) if font not in _f or _f[font].users>=0 else _f[font]
    o=bpy.data.objects.new('t',c); bpy.context.scene.collection.objects.link(o); dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg); me=e.to_mesh(); me.calc_loop_triangles()
    V=np.array([v.co[:] for v in me.vertices]); F=np.array([t.vertices[:] for t in me.loop_triangles],int).reshape(-1,3); e.to_mesh_clear(); bpy.data.objects.remove(o)
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])[:,2]
    if depth==0: F[n<0]=F[n<0][:,::-1]
    V[:,1]-=h/2; V[:,2]+=depth/2
    if w and np.ptp(V[:,0])>w: V[:,0]*=w/np.ptp(V[:,0])
    p=Part(V,V[:,:2]-V[:,:2].min(0),np.zeros(len(V),int),np.column_stack([F,np.full(len(F),-1)]),np.full(len(F),core_m(m)),np.array([1.])); return p
import core
def core_m(m): return core._m(m)
def reset_fonts(): _f.clear()
