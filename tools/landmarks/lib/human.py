"""Posable human for bronze figures. Base mesh, targets and weights: MakeHuman / MPFB assets (CC0).
pose = {bone: direction (x,y,z)} aims bones (parents first); twist = {bone: degrees about its own axis}."""
import numpy as np, json, gzip, os
from core import *
D=os.environ.get('LM_MPFB','/tmp/christmas-in-london/ext/mpfb2/src/mpfb/data'); _c={}
def _base():
    if 'b' in _c: return _c['b']
    V=[];F=[];g='';cube={}
    for l in open(D+'/3dobjs/base.obj'):
        t=l.split()
        if not t: continue
        if t[0]=='v': V.append([float(x) for x in t[1:4]])
        elif t[0]=='g': g=t[1]
        elif t[0]=='f':
            i=[int(x.split('/')[0])-1 for x in t[1:]]
            if g=='body': F.append(i if len(i)==4 else i+[-1])
            elif g.startswith('joint'): cube.setdefault(g,set()).update(i)
    _c['b']=(np.array(V),np.array(F),{k:sorted(v) for k,v in cube.items()}); return _c['b']
def target(V,name,w=1.):
    for l in gzip.open(f'{D}/targets/{name}.target.gz','rt'):
        t=l.split()
        if len(t)==4 and t[0]!='#': V[int(t[0])]+=np.array([float(x) for x in t[1:]])*w
def human(targets,pose,twist={},height=1.8,tris=5000,m='metal_bronze',extra=None):
    """returns Part standing with the lowest point at y=0; +Z is forward"""
    import bpy
    V,F,cube=_base(); V=V.copy()
    for n,w in targets: target(V,n,w)
    rig=json.load(open(D+'/rigs/standard/rig.game_engine.json')); W=json.load(open(D+'/rigs/standard/weights.game_engine.json'))['weights']
    J=lambda e:V[cube[e['cube_name']]].mean(0) if e.get('strategy')=='CUBE' and e['cube_name'] in cube else (V[e['vertex_index']] if e.get('strategy')=='VERTEX' else V[e['vertex_indices']].mean(0) if e.get('strategy')=='MEAN' else np.array([e['default_position'][0],e['default_position'][2],-e['default_position'][1]])*10)
    H={b:J(d['head']) for b,d in rig.items()}; Tl={b:J(d['tail']) for b,d in rig.items()}; M={}
    def rot(a,b):
        a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); v=np.cross(a,b); c=a@b
        if c<-.9999: return -np.eye(3)
        K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c)
    def axrot(k,a): k=k/np.linalg.norm(k); K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]); a=np.radians(a); return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
    def mat_(b):
        if b in M: return M[b]
        p=rig[b].get('parent'); P=mat_(p) if p else np.eye(4); Q=P.copy(); d=P[:3,:3]@(Tl[b]-H[b]); Rr=np.eye(3)
        if b in pose: Rr=rot(d,np.array(pose[b],float)); d=np.array(pose[b],float)
        if b in twist: Rr=axrot(d,twist[b])@Rr
        h=P[:3,:3]@H[b]+P[:3,3]; Q[:3,:3]=Rr@P[:3,:3]; Q[:3,3]=h-Q[:3,:3]@H[b]; M[b]=Q; return Q
    X=np.zeros_like(V); s=np.zeros(len(V))
    for b,ws in W.items():
        if b not in rig: continue
        Q=mat_(b); i=np.array([w[0] for w in ws],int); w=np.array([w[1] for w in ws]); X[i]+=w[:,None]*(V[i]@Q[:3,:3].T+Q[:3,3]); s[i]+=w
    X=np.where(s[:,None]>1e-6,X/np.maximum(s,1e-6)[:,None],V); u=np.unique(F[F>=0]); k=height/np.ptp(V[u][:,1]); y0=X[u][:,1].min(); X=(X-[0,y0,0])*k
    J2={b:((mat_(b)[:3,:3]@H[b]+mat_(b)[:3,3])-[0,y0,0])*k for b in rig}; J2.update({b+'_t':((mat_(b)[:3,:3]@Tl[b]+mat_(b)[:3,3])-[0,y0,0])*k for b in rig})
    mp=np.full(len(X),-1); mp[u]=np.arange(len(u)); me=bpy.data.meshes.new('h'); me.from_pydata(X[u].tolist(),[],[[int(mp[j]) for j in f if j>=0] for f in F]); me.update(); ob=bpy.data.objects.new('h',me); bpy.context.scene.collection.objects.link(ob)
    N=np.zeros(len(me.vertices)*3,np.float32); me.vertices.foreach_get('normal',N) if hasattr(me,'vertices') else None; N=N.reshape(-1,3); from scipy.spatial import cKDTree
    md=ob.modifiers.new('d','DECIMATE'); md.ratio=min(1,tris/(2*len(F))); dg=bpy.context.evaluated_depsgraph_get(); e=ob.evaluated_get(dg).to_mesh(); e.calc_loop_triangles(); v=np.zeros(len(e.vertices)*3,np.float32); e.vertices.foreach_get('co',v); v=v.reshape(-1,3); t=np.zeros(len(e.loop_triangles)*3,np.int32); e.loop_triangles.foreach_get('vertices',t); t=t.reshape(-1,3)
    _,i=cKDTree(X[u]).query(v,k=3); n=N[i].mean(1); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9); bpy.data.objects.remove(ob); return from_tris(v.astype(float),t,m,n),J2
def curl(pose,side,dirn,amount=.8,thumb=None):
    """close the fingers of a hand around something: dirn = palm normal"""
    pass
