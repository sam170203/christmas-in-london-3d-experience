"""Lightmap baker on Embree: noise-free direct light from every floodlight (area-sampled shadows) + gathered bounces.
Units: outgoing radiance / albedo (same as a Cycles DIFFUSE bake without colour)."""
import numpy as np, math, time
from core import *
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
EPS=.006
def raster(uv,N):
    """texel -> (triangle, barycentric) for UV triangles in texel units"""
    lo=np.floor(uv.min(1)).astype(int); hi=np.maximum(np.ceil(uv.max(1)).astype(int),lo+1); w=hi-lo; n=w[:,0]*w[:,1]; tri=np.full(N*N,-1,np.int32); B=np.zeros((N*N,2),np.float32); best=np.full(N*N,1e9,np.float32)
    d=(uv[:,1,0]-uv[:,0,0])*(uv[:,2,1]-uv[:,0,1])-(uv[:,1,1]-uv[:,0,1])*(uv[:,2,0]-uv[:,0,0]); ok=np.abs(d)>1e-9; ids=np.where(ok)[0]; cs=np.cumsum(n[ids]); k0=0
    while k0<len(ids):
        base=cs[k0-1] if k0 else 0; k1=max(k0+1,int(np.searchsorted(cs,base+4_000_000))); I=ids[k0:k1]; k0=k1
        T=np.repeat(I,n[I]); off=np.arange(len(T))-np.repeat(np.concatenate([[0],np.cumsum(n[I])[:-1]]),n[I]); x=lo[T,0]+off%w[T,0]; y=lo[T,1]+off//w[T,0]; gx,gy=x+.5,y+.5; u=uv[T]
        b=((gx-u[:,0,0])*(u[:,2,1]-u[:,0,1])-(gy-u[:,0,1])*(u[:,2,0]-u[:,0,0]))/d[T]; c=((u[:,1,0]-u[:,0,0])*(gy-u[:,0,1])-(u[:,1,1]-u[:,0,1])*(gx-u[:,0,0]))/d[T]; a=1-b-c
        out=np.maximum(np.maximum(-a,-b),-c)*np.sqrt(abs(d[T])); k=(out<.71)&(x>=0)&(y>=0)&(x<N)&(y<N); T,x,y,b,c,out=T[k],x[k],y[k],b[k],c[k],out[k]
        o=np.argsort(-out); p=(y*N+x)[o]; bt=best[p]; g=out[o]<bt; p=p[g]; tri[p]=T[o][g]; B[p,0]=b[o][g]; B[p,1]=c[o][g]; best[p]=np.minimum(best[p],out[o][g])
    s=B.sum(1); B=np.clip(B,0,1); return tri,B
def bake(s,log,rays=(10,18),shadow=5,ground_col=(.07,.07,.075)):
    from pipe import MATS,mname
    P=s.P; N=s.light; lt=s.lt; rng=np.random.default_rng(3)
    uv=s.UVb[s.lv][lt]*N; X=P.V[s.lv][lt]; NN=s.cn[lt]; f0=np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]); f0/=np.maximum(np.linalg.norm(f0,axis=1,keepdims=True),1e-12)
    # 2x2 sub-samples per texel; keep the one that agrees best with the mean normal, so that slivers of mouldings do not win
    tri,B=raster(uv*2,2*N); q=lambda A:A.reshape((N,2,N,2)+A.shape[1:]).swapaxes(1,2).reshape((N*N,4)+A.shape[1:]); tri=q(tri); B=q(B); cov=np.where((tri>=0).any(1))[0]; T4=tri[cov]; F4=f0[np.maximum(T4,0)]*(T4>=0)[:,:,None]; sc4=np.where(T4>=0,(F4*F4.sum(1,keepdims=True)).sum(-1),-9); j=sc4.argmax(1); r_=np.arange(len(cov)); t=T4[r_,j]; b=B[cov][r_,j]; del tri,B,F4,T4,sc4; a=1-b.sum(1); W=np.column_stack([a,b])[:,:,None]
    pos=(X[t]*W).sum(1); nor=(NN[t]*W).sum(1); nor/=np.maximum(np.linalg.norm(nor,axis=1,keepdims=True),1e-9); fn=np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]); fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12); gn=fn[t]
    log('texels',len(cov)); own=np.zeros((N,N),np.int32)
    for i,(x,y,w,h) in enumerate(s.rect): own[y:y+h,x:x+w]=i+1
    # occluders
    pm=P.M[s.tp]; op=np.array([MATS[mname(m)]['alpha']>=1 for m in range(max(pm)+1)])[pm]; oid=np.where(op)[0]; G=[X[oid].astype(np.float32)]; nt=len(oid)
    gy=None
    if s.ground:
        gy=0. if isinstance(s.ground,bool) else s.ground; g=900.; G.append(np.array([[[-g,gy-.002,-g],[-g,gy-.002,g],[g,gy-.002,g]],[[-g,gy-.002,-g],[g,gy-.002,g],[g,gy-.002,-g]]],np.float32))
    if s.occl is not None: o=s.occl; G+= [o.V.astype(np.float32)[o.F[:,:3]],o.V.astype(np.float32)[o.F[o.F[:,3]>=0][:,[0,2,3]]]]
    sc=rtcs.EmbreeScene(); TriangleMesh(sc,np.concatenate(G).astype(np.float32)); alb=np.array([MATS[mname(m)]['color'] for m in range(max(pm)+1)])*1.; emi=np.array([np.array(MATS[mname(m)]['emit'] or (0,0,0))*min(MATS[mname(m)]['strength'],3.) for m in range(max(pm)+1)])
    def occl(o,d,tmax):
        r=np.zeros(len(o),bool)
        for k in range(0,len(o),1_000_000): D=sc.run(o[k:k+1_000_000].astype(np.float32),d[k:k+1_000_000].astype(np.float32),query='OCCLUDED',dists=tmax[k:k+1_000_000].astype(np.float32)); r[k:k+1_000_000]=D>=0 if D.dtype.kind=='i' else D<tmax[k:k+1_000_000]*.999
        return r
    def direct(p,n,gn,ns):
        out=np.zeros((len(p),3),np.float32); o=p+gn*EPS
        for k,ps,tg,pw,col,a_,b_,size in s.lights:
            ps=np.array(ps,float); L=ps-p; d2=(L*L).sum(1); d=np.sqrt(d2); l=L/d[:,None]; c=(n*l).sum(1); g=(gn*l).sum(1); 
            if k=='AREA':
                ax=np.array(tg)-ps; ax/=np.linalg.norm(ax); f=np.maximum(-(l@ax),0)*pw/(math.pi*math.pi)/np.maximum(d2,.04)
            else:
                f=pw/(4*math.pi**2)/np.maximum(d2,.01)
                if k=='SPOT':
                    ax=np.array(tg)-ps; ax/=np.linalg.norm(ax); cs=-(l@ax); ca=math.cos(math.radians(a_)/2); m=np.clip((cs-ca)/max((1-ca)*b_,1e-4),0,1); f=f*(m*m*(3-2*m))
            f=f*np.clip(c,0,1)*np.clip(g*8+.4,0,1); q=np.where((f>4e-4)&(g>-.02))[0]
            if not len(q): continue
            vis=np.zeros(len(q))
            if k=='AREA': up=np.array([0,1.,0]) if abs(ax[1])<.9 else np.array([1.,0,0]); u=np.cross(up,ax); u/=np.linalg.norm(u); v=np.cross(ax,u)
            for i in range(ns):
                if k=='AREA': j=ps+(rng.random((len(q),1))-.5)*a_*u+(rng.random((len(q),1))-.5)*b_*v
                else: j=rng.normal(size=(len(q),3)); j=ps+j/np.linalg.norm(j,axis=1,keepdims=True)*size*rng.random((len(q),1))**.5
                dr=j-o[q]; dl=np.linalg.norm(dr,axis=1); vis+=~occl(o[q],dr/dl[:,None],dl-.02)
            out[q]+=(f[q]*vis/ns)[:,None]*np.array(col)
        return out
    D=direct(pos,nor,gn,shadow).astype(np.float32); log('direct',D.mean())
    if gy is not None:
        gx=np.linspace(-120,120,241); GG=np.stack(np.meshgrid(gx,gx),-1).reshape(-1,2); gp=np.column_stack([GG[:,0],np.full(len(GG),gy),GG[:,1]]); up=np.tile([0,1.,0],(len(gp),1)); GD=direct(gp,up,up,2).reshape(241,241,3)
    # buried texels
    hit=np.zeros(len(pos)); K=12; o=pos+gn*.004
    for k in range(K): r=rng.normal(size=(len(o),3)); r/=np.linalg.norm(r,axis=1,keepdims=True); dr=gn+.9*r; dr/=np.linalg.norm(dr,axis=1,keepdims=True); hit+=occl(o,dr,np.full(len(o),.20))
    good=hit<K-1; img=np.zeros((N*N,3),np.float32); val=np.zeros(N*N,np.float32); val[cov]=good; own=own.ravel(); log('buried',round(1-good.mean(),3))
    neigh=lambda r:[(dy,dx) for dy in range(-r,r+1) for dx in range(-r,r+1)]
    def shift(A,dy,dx): return np.roll(A.reshape((N,N)+A.shape[1:]),(dy,dx),(0,1)).reshape(A.shape)
    def smooth(A,r,guide=None,sg=.3,sd=None):
        num=np.zeros_like(A); den=np.zeros(N*N,np.float32); sd=sd or r*.7
        for dy,dx in neigh(r):
            w=math.exp(-(dx*dx+dy*dy)/(2*sd*sd))*(shift(own,dy,dx)==own)*shift(val,dy,dx)
            if guide is not None: w=w*np.exp(-((shift(guide,dy,dx)-guide)/sg)**2)
            num+=shift(A,dy,dx)*w[:,None].astype(np.float32); den+=w.astype(np.float32)
        return np.where(den[:,None]>1e-6,num/np.maximum(den,1e-9)[:,None],A)
    dimg=np.zeros((N*N,3),np.float32); dimg[cov]=D; gd=np.log(smooth(dimg,1).max(1)+.03); dimg=smooth(dimg,2,gd,.35,1.1)
    ind=np.zeros((N*N,3),np.float32); uvo=uv[oid]; po=pm[oid]
    for it,K in enumerate(rays):
        src=dimg+ind; acc=np.zeros((len(pos),3),np.float32); h=np.where(abs(nor[:,1:2])<.9,np.array([[0,1.,0]]),np.array([[1.,0,0]])); u=np.cross(h,nor); u/=np.linalg.norm(u,axis=1,keepdims=True); v=np.cross(nor,u); o=(pos+gn*EPS).astype(np.float32)
        for k in range(K):
            u1=(k+rng.random(len(pos)))/K; ph=2*np.pi*rng.random(len(pos)); r=np.sqrt(u1); dr=(u*(r*np.cos(ph))[:,None]+v*(r*np.sin(ph))[:,None]+nor*np.sqrt(1-u1)[:,None]).astype(np.float32)
            for c0 in range(0,len(pos),1_000_000):
                sl=slice(c0,c0+1_000_000); q=sc.run(o[sl],dr[sl],output=1); pid=q['primID']; e=np.zeros((len(pid),3),np.float32); m=(pid>=0)&(pid<nt); 
                if m.any():
                    T=pid[m]; hu,hv=q['u'][m],q['v'][m]; w=np.column_stack([1-hu-hv,hu,hv])[:,:,None]; xy=(uvo[T]*w).sum(1).astype(int); xy=np.clip(xy,0,N-1); front=(fn[oid[T]]*dr[sl][m]).sum(1)<0; e[m]=((alb[po[T]]*src[xy[:,1]*N+xy[:,0]]+emi[po[T]])*front[:,None])
                if gy is not None:
                    m=(pid>=nt)&(pid<nt+2)
                    if m.any(): hp=o[sl][m]+dr[sl][m]*q['tfar'][m][:,None]; ix=np.round(hp[:,[0,2]]+120).astype(int); okk=((ix>=0)&(ix<241)).all(1); ix=np.clip(ix,0,240); e[m]=GD[ix[:,1],ix[:,0]]*np.array(ground_col)*okk[:,None]
                acc[sl]+=np.minimum(e,2.5)
        ind=np.zeros((N*N,3),np.float32); ind[cov]=acc/K; ind=smooth(ind,3,None,sd=2.2); 
        if it==len(rays)-1: ind=smooth(ind,3,None,sd=2.2)
        log('bounce',it,ind[cov].mean())
    A=dimg+ind
    # fill buried texels from the same chart, then dilate into gutters
    A=A*val[:,None]; 
    for _ in range(14):
        todo=(own>0)&(val==0)
        if not todo.any(): break
        num=np.zeros_like(A); den=np.zeros(N*N,np.float32)
        for dy,dx in neigh(2): w=((shift(own,dy,dx)==own)*shift(val,dy,dx)/(1+dy*dy+dx*dx)).astype(np.float32); num+=shift(A,dy,dx)*w[:,None]; den+=w
        k=todo&(den>1e-6); A[k]=num[k]/den[k][:,None]; val[k]=1
    from scipy import ndimage as nd
    A=A.reshape(N,N,3); idx=nd.distance_transform_edt(val.reshape(N,N)==0,return_distances=False,return_indices=True); return A[idx[0],idx[1]]
