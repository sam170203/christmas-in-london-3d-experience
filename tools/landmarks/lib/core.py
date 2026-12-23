"""Geometry core: every primitive returns a Part whose surfaces already carry lightmap charts (metres).
Space = glTF space: Y up, metres, front +Z. Quads/tris in F (4th index -1 for a triangle)."""
import numpy as np, sys, os
SCR=os.environ.get('LM_SCRATCH','/tmp/christmas-in-london/landmarks')
sys.path.insert(0,SCR+'/py')
import mapbox_earcut as _ec
LOD=0
def set_lod(v):
    global LOD; LOD=v
def lod(): return LOD
MATS={}      # name -> dict(color=(r,g,b) linear, rough, metal, emit=(r,g,b), strength, alpha, tex)
_mi=[]
def mat(name,color=None,rough=.8,metal=0.,emit=None,strength=1.,alpha=1.,tex=None,double=False,vc=None):
    """vc = name of a base material: this one is exported as that base with its colour in COLOR_0 (many tints, one draw call)"""
    if name not in MATS:
        if color is None and emit is None: raise KeyError(name)
        MATS[name]=dict(color=color or (0,0,0),rough=rough,metal=metal,emit=emit,strength=strength,alpha=alpha,tex=tex,double=double,vc=vc); _mi.append(name)
    return _mi.index(name)
def mname(i): return _mi[i]
def _m(m): return m if isinstance(m,(int,np.integer)) else _mi.index(m)

class Part:
    __slots__=('V','UV','C','F','M','CW','T0','N')
    def __init__(s,V=None,UV=None,C=None,F=None,M=None,CW=None,T0=None,N=None):
        s.V=np.zeros((0,3)) if V is None else V; s.UV=np.zeros((0,2)) if UV is None else UV
        s.C=np.zeros(0,int) if C is None else C; s.F=np.zeros((0,4),int) if F is None else F
        s.M=np.zeros(0,int) if M is None else M; s.CW=np.zeros(0) if CW is None else CW
        s.T0=np.zeros((len(s.V),2)) if T0 is None else T0   # optional real texture coords
        s.N=np.full((len(s.V),3),np.nan) if N is None else N   # optional shading normals
    def copy(s): return Part(*(getattr(s,k).copy() for k in s.__slots__))
    @property
    def tris(s): return int((s.F[:,3]>=0).sum()+len(s.F))
    def x(s,M):           # affine 4x4 or 3x4
        M=np.asarray(M,float); r=s.copy(); r.V=s.V@M[:3,:3].T+M[:3,3]
        if len(s.N) and not np.isnan(s.N[:,0]).all(): N=s.N@np.linalg.inv(M[:3,:3]); r.N=N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
        if np.linalg.det(M[:3,:3])<0: r.flip_()
        sc=abs(np.linalg.det(M[:3,:3]))**(1/3)
        if abs(sc-1)>.01: r.UV=r.UV*sc
        return r
    def flip_(s):
        F=s.F; q=F[:,3]>=0; G=F.copy(); G[q]=F[q][:,[3,2,1,0]]; t=~q; G[t,0],G[t,2]=F[t,2],F[t,0]; s.F=G; return s
    def flip(s): return s.copy().flip_()
    def at(s,x=0,y=0,z=0,ry=0,s_=1.,rx=0,rz=0):
        return s.x(T(x,y,z)@R(ry,'y')@R(rx,'x')@R(rz,'z')@S(s_))
    def mirx(s): return s.x(np.diag([-1,1,1,1.]))
    def warp(s,f): r=s.copy(); r.V=np.asarray(f(r.V),float); return r
    def dens(s,w): r=s.copy(); r.CW=r.CW*w; return r
    def remat(s,a,b): r=s.copy(); r.M=np.where(r.M==_m(a),_m(b),r.M); return r
    def allmat(s,b): r=s.copy(); r.M[:]=_m(b); return r
    def part(s): return s
    def bounds(s): return s.V.min(0),s.V.max(0)
    def __add__(s,o): return join([s,o])
def join(ps):
    ps=[p for p in ps if p is not None and len(p.V)]
    if not ps: return Part()
    nv=np.cumsum([0]+[len(p.V) for p in ps]); nc=np.cumsum([0]+[len(p.CW) for p in ps])
    return Part(np.concatenate([p.V for p in ps]),np.concatenate([p.UV for p in ps]),
        np.concatenate([p.C+c for p,c in zip(ps,nc)]),
        np.concatenate([np.where(p.F>=0,p.F+v,-1) for p,v in zip(ps,nv)]),np.concatenate([p.M for p in ps]),
        np.concatenate([p.CW for p in ps]),np.concatenate([p.T0 for p in ps]),np.concatenate([p.N for p in ps]))
class Bag(list):
    def __iadd__(s,o):
        if isinstance(o,Part): s.append(o)
        else: s.extend(o)
        return s
    def part(s): return join(s)
    def at(s,*a,**k): return join(s).at(*a,**k)
    def x(s,M): return join(s).x(M)
    def warp(s,f): return join(s).warp(f)
    def mirx(s): return join(s).mirx()
    def dens(s,w): return join(s).dens(w)
def T(x=0,y=0,z=0): m=np.eye(4); m[:3,3]=(x,y,z); return m
def S(a,b=None,c=None): return np.diag([a,a if b is None else b,a if c is None else c,1.])
def R(deg,ax='y'):
    a=np.radians(deg); c,s=np.cos(a),np.sin(a); m=np.eye(4)
    if ax=='y': m[0,0]=c;m[0,2]=s;m[2,0]=-s;m[2,2]=c
    elif ax=='x': m[1,1]=c;m[1,2]=-s;m[2,1]=s;m[2,2]=c
    else: m[0,0]=c;m[0,1]=-s;m[1,0]=s;m[1,1]=c
    return m
def frame(o,a,b,c):      # columns a,b,c = images of x,y,z
    m=np.eye(4); m[:3,0]=a;m[:3,1]=b;m[:3,2]=c;m[:3,3]=o; return m
UP2OUT=np.array([[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1.]])   # plan prism (height y) -> panel in XY extruded to +Z
def instances(p,Ms): return join([p.x(M) for M in Ms])

MAXCH=26.   # longest chart side in metres before it is split
def grid(P,m,flip=False,wt=1.,maxch=None,t0=None):
    """P[i,j,3]; normal = dj x di."""
    P=np.asarray(P,float); a,b=P.shape[:2]; mc=maxch or MAXCH
    dj=np.linalg.norm(np.diff(P,axis=1),axis=2).mean(0); di=np.linalg.norm(np.diff(P,axis=0),axis=2).max(1)
    cu=np.concatenate([[0],np.cumsum(dj)]); cv=np.concatenate([[0],np.cumsum(di)])
    # split in j if too long
    if cu[-1]>mc and b>2:
        k=int(np.ceil(cu[-1]/mc)); cuts=[0]
        for q in range(1,k): 
            i=int(np.argmin(abs(cu-cu[-1]*q/k)))
            if i>cuts[-1] and i<b-1: cuts.append(i)
        cuts.append(b-1)
        if len(cuts)>2: return join([grid(P[:,c0:c1+1],m,flip,wt,1e9,None if t0 is None else t0[:,c0:c1+1]) for c0,c1 in zip(cuts,cuts[1:])])
    U,Vv=np.meshgrid(cu,cv); I=np.arange(a*b).reshape(a,b)
    F=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4)
    if flip: F=F[:,::-1]
    # drop degenerate quads -> triangles
    X=P.reshape(-1,3); e=np.linalg.norm(X[F]-X[np.roll(F,-1,1)],axis=2)<1e-6
    if e.any():
        G=[]
        for f,ee in zip(F,e):
            if ee.sum()==0: G.append(f)
            elif ee.sum()==1:
                k=int(np.argmax(ee)); g=[f[q] for q in range(4) if q!=k]; G.append(g+[-1])
        F=np.array(G,int).reshape(-1,4)
    return Part(X.copy(),np.stack([U,Vv],-1).reshape(-1,2),np.zeros(a*b,int),F,np.full(len(F),_m(m)),np.array([wt]),None if t0 is None else np.asarray(t0,float).reshape(-1,2))
def tri_fill(rings):
    pts=np.concatenate(rings); ends=np.cumsum([len(r) for r in rings]).astype(np.uint32)
    t=_ec.triangulate_float64(pts.astype(np.float64),ends).reshape(-1,3)
    p=pts[t]; ar=(p[:,1,0]-p[:,0,0])*(p[:,2,1]-p[:,0,1])-(p[:,1,1]-p[:,0,1])*(p[:,2,0]-p[:,0,0])
    t=t.copy(); n=ar<0; t[n]=t[n][:,::-1]; t=t[abs(ar)>1e-10]
    return pts,t
def flat(outer,holes=(),m=0,z=0.,wt=1.,t0=False):
    """polygon in XY facing +Z"""
    rings=[np.asarray(outer,float)]+[np.asarray(h,float) for h in holes]
    p,t=tri_fill(rings); V=np.column_stack([p,np.full(len(p),z)]); 
    return Part(V,p-p.min(0),np.zeros(len(p),int),np.column_stack([t,np.full(len(t),-1)]),np.full(len(t),_m(m)),np.array([wt]),(p-p.min(0))/np.maximum(np.ptp(p,0),1e-9) if t0 else None)
def quad(a,b,c,d,m,wt=1.,t0=False):     # ccw seen from the front
    P=np.array([[a,b],[d,c]],float); return grid(P,m,wt=wt,t0=(np.array([[t0[0],t0[1]],[t0[3],t0[2]]],float) if isinstance(t0,(list,tuple)) else np.array([[(0,0),(1,0)],[(0,1),(1,1)]],float)) if t0 else None)
def area2(p): p=np.asarray(p); x,y=p[:,0],p[:,1]; return .5*np.sum(x*np.roll(y,-1)-np.roll(x,-1)*y)
def plan(p):      # orient plan polygon (x,z) so sweep normals point outward
    p=np.asarray(p,float); 
    if np.allclose(p[0],p[-1]): p=p[:-1]
    return p if area2(p)<0 else p[::-1]
def offs(path,d,closed):   # mitred offset vectors per vertex (unit miter * 1/cos)
    p=np.asarray(path,float); n=len(p)
    e=(np.roll(p,-1,0)-p) if closed else np.diff(p,axis=0)
    L=np.linalg.norm(e,axis=1,keepdims=True); e=e/np.maximum(L,1e-9); nn=np.column_stack([-e[:,1],e[:,0]])
    if closed: a,b=np.roll(nn,1,0),nn
    else: a=np.vstack([nn[:1],nn]); b=np.vstack([nn,nn[-1:]])
    m=a+b; c=np.maximum((m*b).sum(1),.25*2); return m/c[:,None]
def dens_path(path,closed,mx):
    p=np.asarray(path,float); q=np.vstack([p,p[:1]]) if closed else p; out=[]
    for a,b in zip(q,q[1:]):
        k=max(1,int(np.ceil(np.linalg.norm(b-a)/mx-1e-6))); out+= [a+(b-a)*i/k for i in range(k)]
    if not closed: out.append(q[-1])
    return np.array(out)
def sweep(prof,path,m,closed=False,caps=False,mx=14.,wt=1.,split_corners=True,maxch=None):
    """prof [(d,y)] bottom->top, d = outward; path plan [(x,z)] (outward = left of travel with z down)."""
    prof=np.asarray(prof,float); p=dens_path(path,closed,mx if LOD==0 else mx*2); o=offs(p,1,closed)
    if closed: p=np.vstack([p,p[:1]]); o=np.vstack([o,o[:1]])
    P=np.zeros((len(prof),len(p),3)); P[...,0]=p[None,:,0]+prof[:,0:1]*o[None,:,0]; P[...,2]=p[None,:,1]+prof[:,0:1]*o[None,:,1]; P[...,1]=prof[:,1:2]
    out=[grid(P,m,wt=wt,maxch=maxch)]
    if caps and not closed:
        for k,s in ((0,1),(-1,-1)):
            a=P[:,k]; 
            c2=np.column_stack([prof[:,0],prof[:,1]]); 
            if len(c2)<3: continue
            pr,t=tri_fill([c2]); 
            f=np.column_stack([t,np.full(len(t),-1)]); q=Part(a.copy(),c2-c2.min(0),np.zeros(len(a),int),f,np.full(len(f),_m(m)),np.array([wt]))
            # orientation: normal should be -travel at start
            d=(p[1]-p[0]) if k==0 else (p[-1]-p[-2]); d=np.array([d[0],0,d[1]])*(-1 if k==0 else 1)
            if len(f):
                n=np.cross(a[t[:,1]]-a[t[:,0]],a[t[:,2]]-a[t[:,0]]).sum(0)
                if n@d<0: q.flip_()
            out.append(q)
    return join(out)
def cap(poly,y,m,holes=(),down=False,wt=1.):   # horizontal polygon in plan (x,z)
    p=np.asarray(poly,float); fl=lambda r: np.column_stack([np.asarray(r,float)[:,0],-np.asarray(r,float)[:,1]])
    q=flat(fl(p),[fl(h) for h in holes],m,wt=wt); V=q.V; q.V=np.column_stack([V[:,0],np.full(len(V),y),-V[:,1]])
    return q.flip_() if down else q
def prism(poly,y0,y1,m,bev=0.,bottom=False,top=True,holes=(),wt=1.,mx=14.,mtop=None):
    p=plan(poly); b=bev if LOD==0 else 0
    pr=[(0,y0),(0,y1)] if not b else [(0,y0),(0,y1-b),(-b*.3,y1-b*.3),(-b,y1)]
    out=[sweep(pr,p,m,closed=True,wt=wt,mx=mx)]
    if top:
        t=p+offs(p,1,True)*(-b) if b else p; out.append(cap(t,y1,mtop or m,holes,wt=wt))
    if bottom: out.append(cap(p,y0,m,holes,down=True,wt=wt))
    for h in holes: out.append(sweep([(0,y0),(0,y1)],plan(h)[::-1],m,closed=True,wt=wt,mx=mx))
    return join(out)
def rectp(w,d,cx=0,cz=0): return np.array([(cx-w/2,cz+d/2),(cx+w/2,cz+d/2),(cx+w/2,cz-d/2),(cx-w/2,cz-d/2)])
def box(w,h,d,m,x=0,y=0,z=0,bev=0.,bottom=False,top=True,wt=1.):
    """centred in x,z; base at y"""
    return prism(rectp(w,d,x,z),y,y+h,m,bev,bottom,top,wt=wt)
def slab(w,h,d,m,x=0,y=0,z=0,wt=1.,sides='LRTB'):
    """face plate against a wall: front at z+d, back open"""
    x0,x1,y0,y1=x-w/2,x+w/2,y,y+h; z1=z+d; o=[quad((x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1),m,wt)]
    if 'T' in sides: o.append(quad((x0,y1,z1),(x1,y1,z1),(x1,y1,z),(x0,y1,z),m,wt))
    if 'B' in sides: o.append(quad((x0,y0,z),(x1,y0,z),(x1,y0,z1),(x0,y0,z1),m,wt))
    if 'L' in sides: o.append(quad((x0,y0,z),(x0,y0,z1),(x0,y1,z1),(x0,y1,z),m,wt))
    if 'R' in sides: o.append(quad((x1,y0,z1),(x1,y0,z),(x1,y1,z),(x1,y1,z1),m,wt))
    return join(o)
def panel(poly,depth,m,holes=(),bev=0.,back=False,wt=1.):   # XY polygon extruded z 0..depth
    fl=lambda r: np.column_stack([np.asarray(r,float)[:,0],-np.asarray(r,float)[:,1]])
    return prism(fl(poly),0,depth,m,bev,bottom=back,holes=[fl(h) for h in holes],wt=wt).x(UP2OUT)
def lathe(prof,n,m,a0=0.,a1=360.,wt=1.,sy=1.):
    if LOD: n=max(6 if a1-a0>=359 else 3,int(n*.5))
    pr=np.asarray(prof,float); th=np.radians(np.linspace(a0,a1,n+1))
    P=np.zeros((len(pr),n+1,3)); P[...,0]=pr[:,:1]*np.sin(th); P[...,2]=pr[:,:1]*np.cos(th)*sy; P[...,1]=pr[:,1:2]
    return grid(P,m,wt=wt)
def ngon(n,r,rot=0.,flat_front=True):     # plan polygon with circumscribed flats
    a=np.radians(np.arange(n)*360/n+(180/n if flat_front else 0)+rot); return np.column_stack([r*np.sin(a),r*np.cos(a)])
def loft(rings,m,closed=True,capt=False,capb=False,wt=1.):
    """rings: list of [k,3] arrays bottom->top, ccw from above"""
    P=np.array(rings,float); 
    if closed: P=np.concatenate([P,P[:,:1]],1)
    o=[grid(P,m,wt=wt)]
    for f,r in ((capt,rings[-1]),(capb,rings[0])):
        if f:
            r=np.asarray(r,float); c=cap(r[:,[0,2]],0,m,down=(f is capb and not f is capt) if False else False,wt=wt)
            c.V[:,1]=r[:,1].mean() if np.ptp(r[:,1])<1e-6 else r[:,1]
            if r is rings[0]: c.flip_()
            o.append(c)
    return join(o)
TMIN=0.   # thinner tubes vanish in LOD1
def tube(pts,r,n,m,closed=False,caps=True,wt=1.,up=(0,1,0)):
    """round bar along 3D polyline; r scalar or per-point"""
    p=np.asarray(pts,float); k=len(p); r=np.broadcast_to(np.asarray(r,float),(k,))
    if LOD:
        n=max(3,n//2)
        if r.max()<TMIN: return Part()
    if closed: t=np.roll(p,-1,0)-np.roll(p,1,0)
    else: t=np.gradient(p,axis=0) if k>2 else np.repeat((p[1]-p[0])[None],k,0)
    t=t/np.maximum(np.linalg.norm(t,axis=1,keepdims=True),1e-9)
    u=np.array(up,float); 
    if abs(u@t[0])>.95: u=np.array([1.,0,0]) if abs(t[0][0])<.9 else np.array([0,0,1.])
    P=np.zeros((k,n+1,3)); a=u-t[0]*(u@t[0]); a/=np.linalg.norm(a)
    th=np.linspace(0,2*np.pi,n+1)
    for i in range(k):
        a=a-t[i]*(a@t[i]); a/=max(np.linalg.norm(a),1e-9); b=np.cross(t[i],a)
        P[i]=p[i]+r[i]*(np.cos(th)[:,None]*a+np.sin(th)[:,None]*b)
    if closed: P=np.concatenate([P,P[:1]],0)
    o=[grid(np.transpose(P,(1,0,2))[::-1] if False else P,m,wt=wt)]
    if caps and not closed:
        for i,s in ((0,-1),(k-1,1)):
            if r[i]<1e-4: continue
            ring=P[i][:-1]; f=[[0,j,j+1,-1] for j in range(1,n-1)]; f=np.array(f,int)
            q=Part(ring.copy(),np.column_stack([np.cos(th[:-1]),np.sin(th[:-1])])*r[i]+r[i],np.zeros(n,int),f,np.full(len(f),_m(m)),np.array([wt]))
            nrm=np.cross(ring[1]-ring[0],ring[2]-ring[0])
            if nrm@(t[i]*s)<0: q.flip_()
            o.append(q)
    return join(o)
def bar(a,b,w,h,m,up=(0,1,0),wt=1.,ends=False):
    """rectangular bar from a to b (w sideways, h along up)"""
    a,b=np.array(a,float),np.array(b,float); t=b-a; L=np.linalg.norm(t); t/=L; u=np.array(up,float); 
    if abs(u@t)>.98: u=np.array([0,0,1.])
    s=np.cross(t,u); s/=np.linalg.norm(s); u=np.cross(s,t)
    M=frame(a,s,t,-u if False else np.cross(s,t)); return prism(rectp(w,h),0,L,m,bottom=ends,top=ends,wt=wt).x(M)
def sphere(r,n,m,rows=None,wt=1.,sy=1.):
    k=rows or max(4,n//2); 
    if LOD: k=max(3,k//2+1)
    a=np.linspace(-np.pi/2,np.pi/2,k+1); return lathe(np.column_stack([r*np.cos(a),r*sy*np.sin(a)]),n,m,wt=wt)
def from_tris(V,F,m,N=None,wt=1.):
    """organic mesh; charts by normal clustering + connected components (planar projection)"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    V=np.asarray(V,float); F=np.asarray(F,int); a,b,c=V[F[:,0]],V[F[:,1]],V[F[:,2]]; n=np.cross(b-a,c-a); ar=np.linalg.norm(n,axis=1,keepdims=True); n/=np.maximum(ar,1e-12)
    D=np.array([(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)],float); lab=np.argmax(n@D.T,1)
    E=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); fid=np.tile(np.arange(len(F)),3); key=E[:,0]*len(V)+E[:,1]; o=np.argsort(key); k=key[o]; f=fid[o]
    s=np.where(k[1:]==k[:-1])[0]; A,B=f[s],f[s+1]
    for _ in range(6):     # majority smoothing of labels
        cnt=np.zeros((len(F),6)); np.add.at(cnt,(A,lab[B]),1); np.add.at(cnt,(B,lab[A]),1); cnt[np.arange(len(F)),lab]+=1.1
        ok=(n@D.T)>.25; cnt[~ok]=-1; lab=np.argmax(cnt,1)
    same=lab[A]==lab[B]; g=coo_matrix((np.ones(same.sum()),(A[same],B[same])),shape=(len(F),)*2); nc,cc=connected_components(g,directed=False)
    # split vertices per chart
    key=(cc[:,None]*len(V)+F).ravel(); u,inv=np.unique(key,return_inverse=True); vid=u%len(V); ch=u//len(V); NF=inv.reshape(-1,3); lb=np.zeros(nc,int); lb[cc]=lab
    X=V[vid]; l=lb[ch]; ax=np.where(l<2,2,0); ay=np.where((l==2)|(l==3),2,1); UV=np.column_stack([X[np.arange(len(X)),ax],X[np.arange(len(X)),ay]])
    mn=np.full((nc,2),1e9); np.minimum.at(mn,ch,UV); UV-=mn[ch]
    return Part(X,UV,ch,np.column_stack([NF,np.full(len(NF),-1)]),np.full(len(NF),_m(m)),np.full(nc,wt),None,None if N is None else np.asarray(N,float)[vid])
