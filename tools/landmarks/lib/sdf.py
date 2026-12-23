"""Small signed-distance sculpting kit: smooth unions of ellipsoids / tapered capsules / boxes, displaced, polygonised, decimated.
Shading normals come from the high-resolution field, so a 10k-triangle mesh keeps the carved detail."""
import numpy as np
from core import *
from skimage.measure import marching_cubes
def _n(v): return np.sqrt((v*v).sum(-1))
def ell(p,c,r,M=None):
    q=p-np.array(c,float); q=q@np.asarray(M) if M is not None else q; r=np.array(r,float); k0=_n(q/r); k1=_n(q/(r*r)); return k0*(k0-1)/np.maximum(k1,1e-9)
def cap2(p,a,b,ra,rb=None):
    a,b=np.array(a,float),np.array(b,float); rb=ra if rb is None else rb; d=b-a; h=np.clip(((p-a)@d)/(d@d),0,1); return _n(p-a-h[...,None]*d)-(ra+(rb-ra)*h)
def chain(p,pts,rs,k=.05):
    d=None
    for (a,b,r,s) in zip(pts,pts[1:],rs,rs[1:]): e=cap2(p,a,b,r,s); d=e if d is None else smin(d,e,k)
    return d
def rbox(p,c,h,r=.05,M=None):
    q=p-np.array(c,float); q=q@np.asarray(M) if M is not None else q; q=abs(q)-np.array(h,float)+r; return _n(np.maximum(q,0))+np.minimum(q.max(-1),0)-r
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def smax(a,b,k): return -smin(-a,-b,k)
def rotm(deg,ax): return R(deg,ax)[:3,:3]
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def noise3(p,seed=0):
    """cheap smooth value noise"""
    i=np.floor(p).astype(np.int64); f=p-i; f=f*f*(3-2*f); r=0
    for dx in (0,1):
        for dy in (0,1):
            for dz in (0,1):
                h=(i[...,0]+dx)*73856093^(i[...,1]+dy)*19349663^(i[...,2]+dz)*83492791^(seed*9176263); h=(h^(h>>13))*1274126177; v=((h^(h>>16))&0xffff)/65535.
                r=r+v*(f[...,0] if dx else 1-f[...,0])*(f[...,1] if dy else 1-f[...,1])*(f[...,2] if dz else 1-f[...,2])
    return r*2-1
def polygonise(f,lo,hi,h,margin=.12):
    lo,hi=np.array(lo,float),np.array(hi,float); n=np.ceil((hi-lo)/h).astype(int)+1; B=12; nb=np.ceil(n/B).astype(int); n=nb*B+1; D=np.ones(n,np.float32)
    c=np.stack(np.meshgrid(*[np.arange(k)*B+B/2 for k in nb],indexing='ij'),-1).reshape(-1,3); dc=f(lo+c*h); act=c[abs(dc)<B*h*.87+margin]; 
    s=c[dc<0]
    for b in s: i=(b-B/2).astype(int); D[i[0]:i[0]+B+1,i[1]:i[1]+B+1,i[2]:i[2]+B+1]=-1
    o=np.stack(np.meshgrid(*[np.arange(B+1)]*3,indexing='ij'),-1).reshape(-1,3)
    for k in range(0,len(act),128):
        a=(act[k:k+128]-B/2).astype(int); P=(a[:,None]+o[None]); d=f((lo+P*h).reshape(-1,3)).astype(np.float32); P=P.reshape(-1,3); D[P[:,0],P[:,1],P[:,2]]=d
    V,F,_,_=marching_cubes(D,0.); return lo+V*h,F[:,::-1]
def grad(f,V,e=.006):
    g=np.zeros_like(V)
    for i in range(3): d=np.zeros(3); d[i]=e; g[:,i]=f(V+d)-f(V-d)
    return g/np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-9)
def decimate(V,F,n,keep=None):
    import bpy
    me=bpy.data.meshes.new('d'); me.from_pydata(V.tolist(),[],F.tolist()); ob=bpy.data.objects.new('d',me); bpy.context.scene.collection.objects.link(ob)
    if len(F)>n:
        m=ob.modifiers.new('d','DECIMATE'); m.ratio=n/len(F); m.use_collapse_triangulate=True
        if keep is not None:
            g=ob.vertex_groups.new(name='k'); w=np.clip(keep(V),0,1)
            for q in range(0,11): 
                ix=np.where(np.round(w*10)==q)[0]
                if q and len(ix): g.add(ix.tolist(),q/10,'REPLACE')
            m.vertex_group='k'; m.vertex_group_factor=1.; m.invert_vertex_group=True
    dg=bpy.context.evaluated_depsgraph_get(); e=ob.evaluated_get(dg).to_mesh(); v=np.zeros(len(e.vertices)*3); e.vertices.foreach_get('co',v); e.calc_loop_triangles(); t=np.zeros(len(e.loop_triangles)*3,int); e.loop_triangles.foreach_get('vertices',t)
    bpy.data.objects.remove(ob); return v.reshape(-1,3),t.reshape(-1,3)
def sculpt(f,lo,hi,h,n,m,cut_below=None,nrm=True,e=.006,keep=None):
    V,F=polygonise(f,lo,hi,h); v,t=decimate(V,F,n,keep); 
    a,b,c=v[t[:,0]],v[t[:,1]],v[t[:,2]]; g=grad(f,(a+b+c)/3,e)
    if (np.cross(b-a,c-a)*g).sum()<0: t=t[:,::-1]
    if cut_below is not None: k=v[t][:,:,1].max(1)>cut_below; t=t[k]
    return from_tris(v,t,m,grad(f,v,e) if nrm else None)
