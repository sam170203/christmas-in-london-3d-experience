"""Classical architecture kit: mouldings, entablatures, columns with real capitals, pediments, balustrades, windows, rustication."""
import numpy as np
from core import *
import core
def lod(): return core.LOD
# ---------- materials shared by the monuments (linear colours)
mat('tri_portland',(.60,.555,.475),.82); mat('tri_portland_dark',(.40,.375,.33),.86); mat('tri_granite',(.33,.32,.315),.7); mat('tri_granite_pink',(.40,.30,.26),.6)
mat('tri_lead',(.20,.215,.235),.55,.25); mat('tri_slate',(.085,.095,.115),.6); mat('tri_brick',(.33,.23,.14),.85); mat('tri_brickred',(.30,.11,.07),.85); mat('tri_stucco',(.72,.68,.6),.8)
mat('tri_wood',(.20,.11,.055),.7); mat('metal_bronze',(.085,.066,.045),.42,.75); mat('metal_bronze_green',(.10,.15,.12),.55,.45); mat('gold_leaf',(.95,.62,.20),.28,1.)
mat('win_dark',(.012,.015,.02),.08); mat('paint_white',(.75,.74,.70),.4); mat('metal_dark',(.03,.03,.032),.45,.6); mat('emit_window',emit=(1,.62,.28),strength=2.2); mat('emit_window_dim',emit=(1,.55,.22),strength=.7)
# ---------- moulding profiles
DET=3     # segments per moulding curve; 2 for large buildings
def set_det(n):
    global DET; DET=n; core.TMIN=.09 if n<3 else 0.
def mould(*el,start=(0,0),n=None):
    """elements (kind,dx,dy): l line, ov ovolo, cv cavetto, cr cyma recta, cy cyma reversa, to torus(dy), sc scotia(dy,depth=dx)"""
    n=1 if core.LOD else (n or DET)
    x,y=start; P=[(x,y)]; t=np.linspace(0,np.pi/2,n+1)[1:]
    hv=lambda x,y,dx,dy:[(x+dx*np.sin(a),y+dy*(1-np.cos(a))) for a in t]; vh=lambda x,y,dx,dy:[(x+dx*(1-np.cos(a)),y+dy*np.sin(a)) for a in t]
    for e in el:
        k,dx,dy=e
        if k=='l': P.append((x+dx,y+dy))
        elif k=='ov': P+=hv(x,y,dx,dy)
        elif k=='cv': P+=vh(x,y,dx,dy)
        elif k=='cr': P+=hv(x,y,dx/2,dy/2)+vh(x+dx/2,y+dy/2,dx/2,dy/2)
        elif k=='cy': P+=vh(x,y,dx/2,dy/2)+hv(x+dx/2,y+dy/2,dx/2,dy/2)
        elif k=='to': P+=[(x+dy/2*np.sin(a),y+dy/2*(1-np.cos(a))) for a in np.linspace(0,np.pi,2*n+1)[1:]]; dx=0
        elif k=='sc': P+=[(x-dx*np.sin(a),y+dy/2*(1-np.cos(a))) for a in np.linspace(0,np.pi,2*n+1)[1:]]; dx=0
        x+=dx;y+=dy
    return np.array(P)
def scalep(p,sx,sy=None): return np.asarray(p)*np.array([sx,sx if sy is None else sy])
def _cornice(h,p):      # h height, p projection; bed moulds + corona + cyma
    return mould(('cy',.16*p,.13*h),('l',.03*p,0),('l',0,.13*h),('l',.03*p,0),('ov',.10*p,.12*h),('l',.42*p,0),('l',0,.22*h),('l',.03*p,0),('l',0,.04*h),('cr',.20*p,.27*h),('l',0,.09*h),('l',-p*.97,.06*h))
def cornice_prof(h,p):
    """cornice profile closed on top back to the wall"""
    q=np.asarray(_cornice(h,p)); return np.vstack([q,[(0,q[-1,1]+.004)]])
def architrave_prof(h,p=None):
    p=p or .16*h; return mould(('l',0,.24*h),('l',.2*p,0),('l',0,.28*h),('l',.2*p,0),('l',0,.30*h),('cy',.4*p,.11*h),('l',.2*p,0),('l',0,.07*h),('l',-p,0))
def dentils(path,closed,y,h,d,w,gap,m,o0=0.):
    """tooth course; front at offset o0+d from path"""
    if lod(): return Part()
    p=np.asarray(path,float); of=offs(p,1,closed)*o0; q=p+of; n=len(q); out=[]
    for i in range(n if closed else n-1):
        a,b=q[i],q[(i+1)%n]; L=np.linalg.norm(b-a); k=int((L+gap)/(w+gap)); 
        if k<1: continue
        t=(b-a)/L; nn=np.array([-t[1],t[0]]); s0=(L-(k*(w+gap)-gap))/2+w/2; one=slab(w,h,d,m,0,y,0,sides='LRB')
        for j in range(k): c=a+t*(s0+j*(w+gap)); out.append(one.x(frame((c[0],0,c[1]),(t[0],0,t[1]),(0,1,0),(nn[0],0,nn[1]))))
    return join(out)
def modillions(path,closed,y,h,d,w,space,m,o0=0.):
    """scrolled brackets under the corona"""
    p=np.asarray(path,float); q=p+offs(p,1,closed)*o0; n=len(q); out=[]
    if lod(): return Part()
    s=np.array([(0,0),(0,-h),(.18*d,-h),(.32*d,-.72*h),(.6*d,-.45*h),(.86*d,-.62*h),(d,-.45*h),(d,0)]); one=panel(np.column_stack([s[:,0],s[:,1]])[::1],w,m,back=True).x(R(-90)).x(T(w/2,y,0))
    for i in range(n if closed else n-1):
        a,b=q[i],q[(i+1)%n]; L=np.linalg.norm(b-a); k=max(1,int(round(L/space))); t=(b-a)/L; nn=np.array([-t[1],t[0]])
        for j in range(k): c=a+t*(L*(j+.5)/k); out.append(one.x(frame((c[0],0,c[1]),(t[0],0,t[1]),(0,1,0),(nn[0],0,nn[1]))))
    return join(out)
def entablature(path,y,h,m,closed=False,caps=True,frieze=True,dent=True,mod=False,proj=None,mx=14.,mcor=None):
    """full entablature; path = face of the frieze/architrave in plan"""
    a,f,c=.30*h,.28*h,.42*h; p=proj or .92*c; o=Bag()
    o+=sweep(architrave_prof(a)+[0,y],path,m,closed,caps,mx=mx); o+=sweep([(0,y+a),(0,y+a+f)],path,m,closed,False,mx=mx); o+=sweep(cornice_prof(c,p)+[0,y+a+f],path,mcor or m,closed,caps,mx=mx)
    yb=y+a+f
    if dent: o+=dentils(path,closed,yb+.13*c,.13*c,.09*p,.11*c,.07*c,m,.18*p)
    if mod: o+=modillions(path,closed,yb+.38*c,.16*c,.36*p,.16*c,.55*c,m,.30*p)
    return o.part()
def pediment(w,y,h,ent_c,p,m,z=0.,tymp=None,depth=.35,mod=True):
    """triangular pediment on a front of width w (face plane z). ent_c = height of cornice, p = its projection.
    Raking cornice = horizontal cornice sheared. y = top of the horizontal cornice (bottom of tympanum); h = rise to apex of raking cornice underside"""
    o=Bag(); W=w/2+p; sl=h/(w/2+p*.6)
    tz=z-depth
    o+=flat([(-w/2-p*.2,y),(w/2+p*.2,y),(0,y+sl*(w/2+p*.2))],(),tymp or m,tz)
    prof=cornice_prof(ent_c*.8,p)
    for s in (1,-1):
        L=np.array([(-W,z),(0,z)]) if s==1 else np.array([(0,z),(W,z)])
        q=sweep(prof+[0,0],L,m,caps=False,mx=5.)
        if lod()==0:
            q=q+dentils(L,False,.13*ent_c*.8,.13*ent_c*.8,.09*p,.11*ent_c,.07*ent_c,m,.18*p)
            if mod: q=q+modillions(L,False,.38*ent_c*.8,.16*ent_c*.8,.34*p,.16*ent_c,.62*ent_c,m,.30*p)
        q=q+sweep([(-depth,0),(0,0)],L,m)    # soffit back to the tympanum
        def sh(V,sl=sl): V=V.copy(); V[:,1]+=y+(W-abs(V[:,0]))*sl; return V
        o+=q.warp(sh)
        # end return
        e=np.vstack([prof,[(-depth,prof[-1][1]),(-depth,0)]]); X=-W*s; pts=np.column_stack([np.full(len(e),X),e[:,1]+y,z+e[:,0]]); r,t=tri_fill([e]); f=np.column_stack([t,np.full(len(t),-1)])
        c=Part(pts,e-e.min(0),np.zeros(len(e),int),f,np.full(len(f),core._m(m)),np.array([1.])); n=np.cross(pts[t[0,1]]-pts[t[0,0]],pts[t[0,2]]-pts[t[0,0]])
        o+= c if n[0]*(-s)>0 else c.flip()
    return o.part()
def gable_roof(w,y,h,z0,z1,m,over=0.):   # ridge along z
    a=quad((-w/2-over,y,z1),(0,y+h,z1),(0,y+h,z0),(-w/2-over,y,z0),m).flip(); 
    a=quad((-w/2-over,y,z0),(-w/2-over,y,z1),(0,y+h,z1),(0,y+h,z0),m); return a+a.mirx()
# ---------- columns
def leaf(H,W,r0,r1,m,curl=.16,rows=0,cols=7,q=None):
    """acanthus leaf standing on the bell at radius r0(bottom)->r1(top), facing +Z: lobed outline, raised rib, tip rolled over"""
    q=core.LOD if q is None else q; n1,n2,cols=(9,5,7) if q==0 else (5,3,5) if q==.5 else (4,2,3) if q<1 else (2,1,3)
    rc=curl*H*.62; y1=H-rc; lean=.05*H; k=np.linspace(0,1,n1); a=np.linspace(np.pi,-np.pi*.28,n2+1)[1:]
    y=np.concatenate([y1*k,y1+rc*np.sin(a)]); r=np.concatenate([r0+(r1-r0)*k+lean*k**1.4,r1+lean+rc+rc*np.cos(a)]); s=np.concatenate([.72*k,.72+.28*np.arange(1,n2+1)/n2]); t=np.linspace(-1,1,cols); N=len(s)
    w=W*(.78+.24*np.sin(np.pi*np.clip(s/.75,0,1)))*np.where(s>.72,1-.62*np.clip((s-.72)/.28,0,1)**1.4,1.)
    if n1>=4: w=w*np.where(np.arange(N)%2==0,1.,.74)
    P=np.zeros((N,cols,3)); ab=abs(t); lob=np.where(np.arange(N)%2==0,1,-1)
    for i in range(N):
        P[i,:,0]=t*w[i]; f=1-.55*np.clip((s[i]-.72)/.28,0,1); z=.16*W*(1-ab)**.8*2-ab**2*W*.30+.02*H
        if cols>=7: z=z+np.where((np.arange(cols)%2==1),-.10*W,0)+ab*lob[i]*.05*W
        nz=1 if s[i]<=.72 else np.cos((s[i]-.72)/.28*np.pi*.62); ny=0 if s[i]<=.72 else np.sin((s[i]-.72)/.28*np.pi*.62)
        P[i,:,2]=r[i]+z*nz*f; P[i,:,1]=y[i]+z*ny*f-.045*H*ab**1.5*(s[i]>.15)*(s[i]<=.72)
    return grid(P,m)
def spiral(r0,turns,w,m,n=14,th=.18):
    """volute ribbon in XY plane, width w along z, starting at (0,0) going up-left and curling in; centre at (r0,0)... returned centred on eye"""
    if lod(): n=7
    a=np.linspace(0,turns*2*np.pi,n); r=r0*(1-.80*a/a[-1]); c=np.column_stack([r*np.cos(a),r*np.sin(a)]); th=r0*th*(1-.5*a/a[-1])
    d=np.column_stack([np.cos(a),np.sin(a)]); out=c+d*th[:,None]*.5; inn=c-d*th[:,None]*.5
    def ring(o,z): return np.column_stack([o,np.full(len(o),z)])
    P=np.stack([ring(out,-w/2),ring(out,w/2),ring(inn,w/2),ring(inn,-w/2),ring(out,-w/2)]); return grid(P,m)
def corinthian_cap(D,m,H=None,q=None):
    H=H or 1.14*D; R0=.42*D; o=Bag(); ab=.13*H
    bell=mould(('l',.0,.50*H),('cv',.09*D,.33*H),('l',.02*D,.02*H),('l',0,.02*H)); o+=lathe(bell+[R0,0] if (core.LOD or (q or 0)<.5) else np.array([(R0,0),(R0,.5*H),(R0+.04*D,.75*H),(R0+.11*D,.87*H)]),16,m)
    L1=leaf(.37*H,.135*D,R0+.01*D,R0+.03*D,m,.26,q=q); L2=leaf(.65*H,.135*D,R0,R0+.03*D,m,.17,q=q)
    for i in range(8): o+=L1.at(ry=45*i); o+=L2.at(ry=45*i+22.5)
    q=core.LOD if q is None else q
    if lod()==0:
        lo=q>=.5; v=spiral(.125*D,1.4 if lo else 1.6,.085*D,m,8 if lo else 13)      # corner volutes
        stem=[]
        for i in range(4):
            for s in (-1,1):
                M=R(45+90*i)@T(0,H-ab-.135*D,R0+.235*D)@R(-90+s*16,'y'); o+=v.x(M@np.diag([1,1,s,1.]) if s<0 else M)
                a0=np.radians(45+90*i-s*20); a1=np.radians(45+90*i-s*3); k=np.linspace(0,1,3 if lo else 5); th=a0+(a1-a0)*k; rr=R0+.03*D+(.20*D)*k**2; yy=.5*H+(H-ab-.03*D-.5*H)*np.sin(k*np.pi/2)
                o+=tube(np.column_stack([rr*np.sin(th),yy,rr*np.cos(th)]),np.linspace(.022*D,.035*D,len(k)),4 if lo else 5,m,caps=False)
        v2=spiral(.075*D,1.4,.05*D,m,9)
        for i in range(0 if lo else 4):
            for s in (-1,1): o+=v2.x(R(90*i)@T(s*.085*D,H-ab-.09*D,R0+.115*D)@np.diag([-s,1,1,1.]))
    # abacus: concave sides, cut corners
    n=(3 if q>=.5 else 5) if lod()==0 else 2; pts=[]; A=.70*D; cc=.06*D
    for i in range(4):
        c=np.radians(90*i); k=np.linspace(-1,1,n); x=k*(A-cc); z=A-cc*0-.15*D*(1-k**2); 
        # rotate so that i=0 faces front
        pts+= [(xx*np.cos(c)+zz*np.sin(c),-xx*np.sin(c)+zz*np.cos(c)) for xx,zz in zip(x,z)]
    pts=np.array(pts)*.93; o+=sweep(mould(('l',0,.35*ab),('l',.02*D,0),('l',0,.15*ab),('ov',.045*D,.5*ab))+[-.05*D,H-ab],plan(pts),m,closed=True); pp=plan(pts); o+=cap(pp+offs(pp,1,True)*.015*D,H,m); o+=cap(pp+offs(pp,1,True)*-.05*D,H-ab,m,down=True)
    if lod()==0:
        fl=lathe([(.075*D,0),(.085*D,.02*D),(.05*D,.05*D),(0,.06*D)] if not lo else [(.08*D,0),(0,.06*D)],8 if not lo else 6,m).x(R(90,'x'))
        for i in range(4): o+=fl.x(R(90*i)@T(0,H-ab*.45,.54*D))
    return o.part()
def tuscan_cap(D,m):
    o=Bag(); r=.425*D; o+=lathe(mould(('l',0,.17*D),('l',.02*D,0),('l',0,.03*D),('ov',.095*D,.13*D),('l',0,.02*D))+[r,0],24,m); o+=box(1.18*D,.15*D,1.18*D,m,0,.35*D,0,bottom=True); return o.part(),.5*D
def ionic_cap(D,m):
    o=Bag(); r=.425*D; o+=lathe(mould(('l',0,.10*D),('ov',.07*D,.10*D),('l',0,.05*D))+[r,0],16,m)
    for s in (-1,1):
        o+=tube([(s*.47*D,.12*D,-.46*D),(s*.47*D,.12*D,-.2*D),(s*.47*D,.12*D,.2*D),(s*.47*D,.12*D,.46*D)],np.array([.2,.13,.13,.2])*D,10,m)
        if lod()==0:
            for f in (0,180): o+=spiral(.19*D,2.,.05*D,m,18).x(R(f)@T(s*.47*D,.12*D,.47*D)@np.diag([-s,1,1,1.]))
    o+=slab(.9*D,.12*D,.92*D,m,0,.18*D,-.46*D); o+=slab(.9*D,.12*D,.92*D,m,0,.18*D,-.46*D).x(R(180)); o+=box(1.06*D,.08*D,1.06*D,m,0,.30*D,0,bottom=True); return o.part(),.38*D
def attic_base(D,m,h=None,n=24):
    h=h or .5*D; o=Bag(); r=.5*D; a=mould(('l',.0,0),('to',0,.36*h),('l',-.05*D,0),('l',0,.04*h),('sc',.035*D,.17*h),('l',0,.04*h),('l',.015*D,0),('to',0,.22*h),('l',-.05*D,0),('l',0,.05*h),('l',-.02*D,0)); q=a+[r*1.0+.10*D-.02*D,.12*h/1.]
    k=(h-.12*h*1.0-.18*h*0)/a[-1][1] if False else 1; q[:,1]*=1; q=np.vstack([q,[(r,h)]]); o+=lathe(q,n if lod()==0 else 12,m); o+=box(1.36*D,.14*h+.02,1.36*D,m,bottom=False); return o.part(),h
def shaft(D,H,m,flutes=24,q=5,rows=3,top=.85,ent=1.7):
    """H shaft; entasis; flutes with rounded stops"""
    r0=D/2; f=lambda y: r0*(1-(1-top)*np.clip((y/H-.28)/.72,0,1)**ent)
    if not flutes or lod():
        n=28 if lod()==0 else 12; ys=np.linspace(0,H,6 if lod()==0 else 3); pr=[(f(0)+.035*D,0),(f(0)+.035*D,.02*D+.01),(f(0),.07*D)]+[(f(y),y) for y in ys[1:-1]]+[(f(H),H-.10*D),(f(H)+.03*D,H-.085*D),(f(H)+.03*D,H-.03*D),(f(H),H)]
        return lathe(pr,n,m)
    al=[-.36,-.2,0,.2,.36] if q==5 else [-.36,0,.36]; dp=[0,.80,1,.80,0] if q==5 else [0,1,0]
    st=2*np.pi/flutes; A=np.array([(i+a)*st for i in range(flutes) for a in al]+[2*np.pi+al[0]*st]); Dp=np.array(dp*flutes+[dp[0]])*.036*D*(24/flutes)
    e=.05*D; lo=DET<3; ys=[(.10*D,0),(.19*D,1)]+[(y,1) for y in np.linspace(.19*D,H-.24*D,rows+1)[1:-1]]+[(H-.24*D,1),(H-.14*D,0),(H-.10*D,0)] if lo else [(.10*D,0),(.13*D,0),(.16*D,.7),(.23*D,1)]+[(y,1) for y in np.linspace(.23*D,H-.27*D,rows+1)[1:-1]]+[(H-.27*D,1),(H-.2*D,.7),(H-.17*D,0),(H-.10*D,0)]
    P=np.zeros((len(ys),len(A),3))
    for i,(y,k) in enumerate(ys): r=f(y)-Dp*k; P[i,:,0]=r*np.sin(A);P[i,:,2]=r*np.cos(A);P[i,:,1]=y
    ns=18 if lo else 28
    if lo: return grid(P,m)+lathe([(f(0)+.035*D,0),(f(0)+.035*D,.035*D),(f(0),.10*D)],ns,m)+lathe([(f(H),H-.10*D),(f(H)+.035*D,H-.075*D),(f(H)+.035*D,H-.03*D),(f(H),H)],ns,m)
    b=lathe([(f(0)+.035*D,0),(f(0)+.035*D,.035*D),(f(0)+.01*D,.05*D),(f(0),.10*D)],28,m); t=lathe([(f(H),H-.10*D),(f(H)+.012*D,H-.085*D),(f(H)+.035*D,H-.07*D),(f(H)+.035*D,H-.035*D),(f(H)+.01*D,H-.02*D),(f(H),H)],28,m)
    return grid(P,m)+b+t
def column(order,D,H,m,flutes=0,q=3,base=True,rows=3,capm=None,capq=None):
    """complete column, base at y=0, total height H"""
    o=Bag(); hb=0
    if base:
        if order=='tuscan':
            hb=.5*D; o+=box(1.34*D,.22*D,1.34*D,m); o+=lathe(mould(('to',0,.20*D),('l',-.05*D,0),('l',0,.08*D),('l',-.02*D,0))+[.57*D,.22*D],24,m)
        else: b,hb=attic_base(D,m,n=18 if DET<3 else 24); o+=b
    if order=='corinthian': hc=1.14*D; c=corinthian_cap(D,capm or m,q=capq)
    elif order=='ionic': c,hc=ionic_cap(D,capm or m)
    else: c,hc=tuscan_cap(D,capm or m)
    o+=shaft(D,H-hb-hc,m,flutes,q,rows).at(y=hb); o+=c.at(y=H-hc); return o.part()
def pilaster(order,D,H,m,proj=None,flutes=0,q=.7):
    """flat pilaster on wall plane z=0 facing +Z"""
    p=proj or .16*D; o=Bag(); hb=.5*D; w=D*.92; pth=lambda e:[(-w/2-e,0),(-w/2-e,p+e),(w/2+e,p+e),(w/2+e,0)]
    b=mould(('l',0,.13*D),('l',-.01*D,0),('to',0,.15*D),('l',-.03*D,0),('l',0,.03*D),('cv',-.04*D,.06*D),('to',0,.09*D),('l',-.03*D,.03*D)); o+=sweep(np.vstack([b,[(0,hb)]])+[0,0] if False else np.column_stack([b[:,0]+.11*D,b[:,1]]),pth(0),m)
    hc=1.1*D if order=='corinthian' else .42*D; o+=sweep([(0,b[-1][1]),(0,H-hc)],pth(0),m,mx=6); 
    if order=='corinthian':
        o+=sweep(mould(('l',.03*D,0),('l',0,.04*D),('l',-.03*D,0),('l',0,hc*.5),('cv',.10*D,hc*.36))+[0,H-hc],pth(-.02*D),m)
        l1=leaf(.37*hc,.135*D,0,.02*D,m,.26,q=max(core.LOD,q)); l2=leaf(.64*hc,.135*D,0,.03*D,m,.17,q=max(core.LOD,q))
        for k in (-1,0,1): o+=l1.at(k*.30*D,H-hc,p-.02*D)
        for k in (-.5,.5,-1.5,1.5): o+=l2.at(k*.30*D*(1 if abs(k)<1 else .98),H-hc,p-.03*D)
        if lod()==0:
            v=spiral(.12*D,1.6,.10*D,m,12)
            for s in (-1,1): o+=v.x(T(s*.50*D,H-.27*D,p+.10*D)@R(s*-35)@np.diag([-s,1,1,1.])); 
    elif order=='ionic':
        if lod()==0:
            v=spiral(.17*D,1.8,.12*D,m,14)
            for s in (-1,1): o+=v.x(T(s*.44*D,H-.25*D,p+.04*D)@np.diag([-s,1,1,1.]))
        o+=sweep(mould(('l',.03*D,0),('l',0,.05*D),('ov',.06*D,.2*D))+[0,H-hc],pth(0),m)
    else: o+=sweep(mould(('l',.03*D,0),('l',0,.05*D),('l',-.03*D,0),('l',0,.12*D),('ov',.09*D,.11*D))+[0,H-hc],pth(0),m)
    ab=.13*hc if order=='corinthian' else .10*D; e=.10*D; o+=sweep([(-e,H-ab),(e*.6,H-ab),(e,H-ab*.4),(e,H),(-e,H)],pth(0),m); return o.part()
# ---------- balustrade
def baluster(h,r,m,n=6):
    if DET<3 and not core.LOD: return lathe([(r*.9,0),(r*.6,.13*h),(r*1.0,.34*h),(r*.48,.80*h),(r*.85,.90*h),(r*.8,h)],5,m)
    pr=[(r*.9,0),(r*.9,.10*h),(r*.6,.15*h),(r*1.0,.34*h),(r*.45,.78*h),(r*.8,.88*h),(r*.8,h)]
    return lathe(pr,n,m)
def balustrade(a,b,h,m,y=0.,space=.30,thick=.34,ped=True,every=None,pw=.62):
    """run between plan points a,b (x,z); pedestals at ends and every `every` metres"""
    a,b=np.array(a,float),np.array(b,float); L=np.linalg.norm(b-a); t=(b-a)/L; nn=np.array([-t[1],t[0]]); M=frame((a[0],y,a[1]),(t[0],0,t[1]),(0,1,0),(nn[0],0,nn[1])); o=Bag()
    bh,rh=.17*h,.15*h; k=max(1,int(round(L/every))) if every else 1; W=thick
    ring=lambda x0,x1,e:[(x0,W/2+e),(x1,W/2+e)]
    base=mould(('l',.05,0),('l',0,bh*.7),('cy',-.05,bh*.3)); rail=mould(('l',.0,0),('cy',.05,rh*.35),('l',0,rh*.4),('l',-.03,.25*rh))
    for s in (0,180):
        q=sweep(base,[(0,W/2),(L,W/2)],m)+sweep(rail+[0,h-rh],[(0,W/2),(L,W/2)],m); o+=q if s==0 else q.x(T(L)@R(180))
    o+=cap(rectp(L,W+.05,L/2,0),h,m); o+=cap(rectp(L,W-.02,L/2,0),h-rh,m,down=True); o+=cap(rectp(L,W,L/2,0),bh,m)
    if ped:
        P=prism(core_ch(rectp(pw,W+.16),.0),0,h-rh*1.05,m)+sweep(rail+[0.0,h-rh*1.05],plan(rectp(pw,W+.16)),m,closed=True)+cap(rectp(pw+.05,W+.2),h-rh*.05,m)
        for i in range(k+1): o+=P.at(x=L*i/k)
    if lod(): o+=quad((0,bh,0),(L,bh,0),(L,h-rh,0),(0,h-rh,0),m); o+=quad((L,bh,0),(0,bh,0),(0,h-rh,0),(L,h-rh,0),m)
    else:
        B=baluster(h-rh-bh,.085*min(1.2,h),m)
        for i in range(k):
            x0,x1=L*i/k+(pw/2 if ped else 0),L*(i+1)/k-(pw/2 if ped else 0); n=max(1,int((x1-x0)/space)); 
            for j in range(n): o+=B.at(x=x0+(x1-x0)*(j+.5)/n,y=bh)
    return o.part().x(M)
def core_ch(p,b):
    """chamfer polygon corners"""
    if not b or lod(): return np.asarray(p,float)
    p=np.asarray(p,float); o=[]
    for i in range(len(p)):
        a,c,e=p[i-1],p[i],p[(i+1)%len(p)]; u=(a-c)/np.linalg.norm(a-c); v=(e-c)/np.linalg.norm(e-c); o+=[c+u*b,c+v*b]
    return np.array(o)
def cbox(w,h,d,m,x=0,y=0,z=0,b=.03,bottom=False): return prism(core_ch(rectp(w,d,x,z),b),y,y+h,m,b,bottom)
# ---------- openings
def arch_pts(w,h,kind='round',n=8,x=0,y=0,rise=None):
    """closed opening outline ccw (XY): starts bottom left. h = total height"""
    if lod(): n=max(3,n//2)
    if kind=='rect': return np.array([(x-w/2,y),(x+w/2,y),(x+w/2,y+h),(x-w/2,y+h)])
    if kind=='round': a=np.linspace(0,np.pi,2*n+1); c=[(x+w/2*np.cos(t),y+h-w/2+w/2*np.sin(t)) for t in a]
    elif kind=='seg':
        r=rise or w*.12; Rr=(w*w/4+r*r)/(2*r); a0=np.arcsin(w/2/Rr); a=np.linspace(a0,-a0,n+1); c=[(x+Rr*np.sin(t),y+h-Rr+Rr*np.cos(t)) for t in a]
    else:       # two-centred gothic; rise factor
        rs=rise or w*.87; k=(rs*rs-w*w/4)/w; Rr=w/2+k; c=[]
        a1=np.arctan2(rs,k); 
        for t in np.linspace(0,a1,n+1): c.append((x-k+Rr*np.cos(t),y+h-rs+Rr*np.sin(t)))
        for t in np.linspace(a1,0,n+1)[1:]: c.append((x+k-Rr*np.cos(t),y+h-rs+Rr*np.sin(t)))
    return np.array([(x-w/2,y),(x+w/2,y)]+c)
def reveal(poly,d,m,z=0.,skip_bottom=False,wt=1.):
    """inner faces of an opening from z back to z-d"""
    p=np.asarray(poly,float); q=np.vstack([p,p[:1]]); 
    if skip_bottom: q=q[1:]
    P=np.stack([np.column_stack([q,np.full(len(q),z)]),np.column_stack([q,np.full(len(q),z-d)])]); return grid(P[:, ::-1],m,wt=wt) if False else grid(P,m,flip=False,wt=wt)
def around(poly_open,prof,m,z=0.,caps=False,closed=False):
    """sweep a moulding round an opening. poly_open: points from right-bottom up, over, down to left-bottom. prof [(out from opening, off wall)]"""
    p=np.asarray(poly_open,float); path=np.column_stack([p[:,0],-p[:,1]]); q=sweep(prof,path,m,closed=closed,caps=caps); return q.x(T(0,0,z)@UP2OUT).flip()
def archi_prof(w,p): return [(0,0),(0,p*.5),(w*.5,p*.5),(w*.5,p*.7),(w*.85,p),(w,p),(w,0)] if DET<3 else mould(('l',0,p*.5),('l',w*.45,0),('l',0,p*.2),('l',w*.33,0),('cy',w*.12,p*.3),('l',w*.1,0),('l',0,-p))
def sash(w,h,m_frame,m_glass,nx=2,ny=4,z=0.,kind='rect',bar_=.035,fr=.07,depth=.05,rise=None):
    """window joinery filling an opening of width w height h at plane z (front). Glass 4 cm behind."""
    o=Bag(); out=arch_pts(w,h,kind,rise=rise); 
    if kind=='rect': inn=arch_pts(w-2*fr,h-2*fr,kind,y=fr)
    else: inn=arch_pts(w-2*fr,h-2*fr,kind,y=fr,rise=(rise or (w*.87 if kind=='got' else w*.12))*((w-2*fr)/w))
    o+=flat(out,[inn],m_frame,z); o+=flat(inn,(),m_glass,z-depth,t0=True); 
    if lod()==0:
        o+=reveal(inn,depth,m_frame,z)
        top=lambda x: h-fr if kind=='rect' else (h-w/2+np.sqrt(max((w/2-fr)**2-x*x,0)) if kind=='round' else h-fr-abs(x)*.6 if kind=='got' else h-fr)
        for i in range(1,nx): x=-w/2+w*i/nx; o+=slab(bar_,top(x)-fr,depth*.7,m_frame,x,fr,z-depth,sides='LR')
        for j in range(1,ny): 
            y=h*j/ny; hw=w/2-fr if kind!='round' or y<h-w/2 else np.sqrt(max((w/2-fr)**2-(y-(h-w/2))**2,0)); o+=slab(2*hw,bar_*(1.6 if j==ny//2 else 1),depth*.7,m_frame,0,y-bar_/2,z-depth,sides='TB')
    return o.part()
def hood(w,m,h=.35,p=.35,kind='tri',y=0.,z=0.,brackets=True):
    """window hood (cornice / pediment) of width w, base at y"""
    o=Bag(); W=[(-w/2,0),(-w/2,.06),(w/2,.06),(w/2,0)]; o+=sweep(cornice_prof(h*.55,p)+[0,y],W,m); 
    if kind=='tri': o+=pediment(w,y+h*.55,w*.19,h*.5,p,m,z=.06,depth=.05,mod=False)
    elif kind=='seg':
        n=8 if lod()==0 else 4; r=w*.16; Rr=((w/2+p)**2+r*r)/(2*r); a0=np.arcsin((w/2+p)/Rr); a=np.linspace(a0,-a0,n+1); pts=np.array([(Rr*np.sin(t),y+h*.55-Rr+r+Rr*np.cos(t)) for t in a]); pr=cornice_prof(h*.4,p)
        o+=flat(np.vstack([pts[::-1]]),(),m,.08) if False else flat(pts,(),m,.08); o+=sweep([(q[1],q[0]) for q in pr][::-1] if False else [(0,0),(0,p*.8),(h*.1,p*.8),(h*.1,p),(h*.3,p),(h*.3,0)],np.column_stack([pts[:,0],-pts[:,1]]),m).x(UP2OUT)
    if brackets and lod()==0:
        s=np.array([(0,0),(.2*p,0),(.35*p,.35),(.8*p,.62),(.85*p,.75),(0,.75)])*[1,h*1.3/.75]
        b=panel(s,.16,m,back=True).x(R(-90)).x(T(.08,y-h*1.3,0))
        for q in (-1,1): o+=b.at(x=q*(w/2-.12))
    return o.part().at(z=z)
def wall(x0,x1,y0,y1,holes,m,z=0.,depth=.35,rev=True,wt=1.):
    """facade sheet with openings (list of polygons ccw) and reveals"""
    o=Bag(); o+=flat([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],holes,m,z,wt)
    if rev and not (lod() and DET<3):
        for h in holes: o+=reveal(h,depth,m,z)
    return o.part()
def rustic(path,y0,y1,course,m,closed=False,g=.035,d=.03,mx=14.,caps=False):
    """banded rustication: V-grooved courses"""
    if lod(): return sweep([(0,y0),(0,y1)],path,m,closed,caps,mx)
    n=max(1,int(round((y1-y0)/course))); c=(y1-y0)/n; p=[]
    for i in range(n): a=y0+i*c; p+=[(-d,a),(0,a+g),(0,a+c-g*.2)] if i else [(0,a),(0,a+c-g*.2)]
    p.append((-d if False else 0,y1)); return sweep(p,path,m,closed,caps,mx)
def quoins(x,y0,y1,m,h=.5,w=(.55,.85),p=.05,side=1,z=0.):
    if lod(): return Part()
    n=int((y1-y0)/h); hh=(y1-y0)/n; o=Bag()
    for i in range(n): ww=w[i%2]; o+=slab(ww,hh-.03,p,m,x-side*ww/2,y0+i*hh,z)
    return o.part()
def steps(poly,n,rise,tread,m,y0=0.,bev=.015):
    """concentric steps; poly = top step outline (plan); grows outward"""
    p=plan(poly); o=Bag()
    for i in range(n):
        e=(n-1-i)*tread; q=p+offs(p,1,True)*e; b=bev if lod()==0 else 0
        o+=sweep([(0,y0+i*rise),(0,y0+(i+1)*rise-b),(-b,y0+(i+1)*rise)],q,m,closed=True)
        if i<n-1: r=p+offs(p,1,True)*(e-tread); q2=q-offs(p,1,True)*b; a=np.vstack([q2,q2[:1]]); c=np.vstack([r,r[:1]]); y=y0+(i+1)*rise; o+=grid(np.stack([np.column_stack([a[:,0],np.full(len(a),y),a[:,1]]),np.column_stack([c[:,0],np.full(len(c),y),c[:,1]])]),m)
        else: o+=cap(q-offs(p,1,True)*b,y0+n*rise,m)
    return o.part()
def flight(w,n,rise,tread,m,y0=0.,bev=.015):
    """straight flight, bottom riser at z=0, rising toward -Z, centred x"""
    pr=[(0,y0)]
    for i in range(n): 
        b=bev if lod()==0 else 0; pr+=[(-i*tread,y0+(i+1)*rise-b),(-i*tread-b,y0+(i+1)*rise)] if b else [(-i*tread,y0+(i+1)*rise)]; pr.append((-(i+1)*tread,y0+(i+1)*rise))
    P=np.zeros((len(pr),2,3)); P[:,0,0]=-w/2;P[:,1,0]=w/2;P[:,:,1]=np.array(pr)[:,1:2];P[:,:,2]=np.array(pr)[:,:1]; o=grid(P,m)
    poly=np.vstack([pr,[(-n*tread,y0)]]); s=flat(poly,(),m); a=s.x(R(-90)).at(x=w/2) if False else s.x(np.array([[0,0,1,w/2],[0,1,0,0],[1,0,0,0],[0,0,0,1.]])); b_=s.x(np.array([[0,0,-1,-w/2],[0,1,0,0],[1,0,0,0],[0,0,0,1.]]))
    for q,sg in ((a,1),(b_,-1)):
        v=q.V[q.F[:,:3]]; nx=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])[:,0].sum(); o=o+(q if nx*sg>0 else q.flip())
    return o

def rustic_wall(x0,x1,y0,y1,course,m,holes=(),z=0.,g=.035,d=.03,depth=.35):
    """channelled masonry facade facing +Z with rectangular holes (xa,xb,ya,yb) snapped to courses"""
    n=max(1,int(round((y1-y0)/course))); c=(y1-y0)/n; sn=lambda y:y0+round((y-y0)/c)*c; H=[(a,b,sn(e),sn(f)) for a,b,e,f in holes]; o=Bag()
    xs=sorted({x0,x1}|{h[0] for h in H}|{h[1] for h in H})
    for a,b in zip(xs,xs[1:]):
        ys=[y0]; 
        for h in sorted(H,key=lambda h:h[2]):
            if h[0]<=a+1e-6 and h[1]>=b-1e-6: ys+= [h[2],h[3]]
        ys.append(y1)
        for lo,hi in zip(ys[::2],ys[1::2]):
            if hi-lo<.02: continue
            k=int(round((hi-lo)/c)); p=[]
            if lod(): p=[(0,lo),(0,hi)]
            else:
                for i in range(k): q=lo+i*c; p+=[(-d,q),(0,q+g),(0,q+c)] if (i or lo>y0+.01) else [(0,q),(0,q+c)]
            o+=sweep(p,[(a,z),(b,z)],m)
    for a,b,e,f in (H if not lod() else ()): o+=reveal([(a,e),(b,e),(b,f),(a,f)],depth,m,z)
    return o.part(),H

# ---------- LOD1: replace every ornament by its silhouette (seen from > 80 m only)
def _lod1(name,simple):
    full=globals()[name]
    def g(*a,**k): return simple(*a,**k) if core.LOD else full(*a,**k)
    g.__doc__=full.__doc__; g.__name__=name; g.full=full; globals()[name]=g
def _col1(order,D,H,m,flutes=0,q=None,base=True,rows=None,capm=None,capq=None):
    k=1.1 if order=='corinthian' else .5; return lathe([(.66*D,0),(.64*D,.2*D),(.49*D,.42*D),(.43*D,H-k*D),(.60*D if k>1 else .55*D,H-.12*D),(.62*D,H)],8,m)
def _pil1(order,D,H,m,proj=None,flutes=0,q=.7):
    p=proj or .2*D; k=1.1*D if order=='corinthian' else .5*D; return slab(D,H-k,p,m,0,0,0,sides='LR')+slab(D*1.22,k,p*1.5,m,0,H-k,0,sides='LRB')
def _bal1(a,b,h,m,y=0.,space=.30,thick=.34,ped=True,every=None,pw=.62):
    a,b=np.array(a,float),np.array(b,float); t=(b-a)/np.linalg.norm(b-a); n=np.array([-t[1],t[0]])*thick/2; p=lambda c,s,yy:(c[0]+s*n[0],yy,c[1]+s*n[1])
    return quad(p(a,1,y),p(b,1,y),p(b,1,y+h),p(a,1,y+h),m)+quad(p(b,-1,y),p(a,-1,y),p(a,-1,y+h),p(b,-1,y+h),m)+quad(p(a,1,y+h),p(b,1,y+h),p(b,-1,y+h),p(a,-1,y+h),m)
def _ent1(path,y,h,m,closed=False,caps=True,frieze=True,dent=True,mod=False,proj=None,mx=14.,mcor=None):
    c=.42*h; p=proj or .92*c; return sweep([(0,y),(0,y+h-c),(p,y+h-.55*c),(p*1.05,y+h),(0,y+h+.004)],path,m,closed,caps)
def _hood1(w,m,h=.45,p=.35,kind='flat',y=0.,**k): return slab(w,h,p,m,0,y,0)
def _sash1(w,h,frame,glass,nx=2,ny=2,z=0.,kind='rect',**k): return flat(arch_pts(w,h,kind,3,0,0,k.get('rise')) if kind!='rect' else [(-w/2,0),(w/2,0),(w/2,h),(-w/2,h)],(),glass,z)
_lod1('column',_col1); _lod1('pilaster',_pil1); _lod1('balustrade',_bal1); _lod1('entablature',_ent1); _lod1('hood',_hood1); _lod1('sash',_sash1); _lod1('around',lambda *a,**k:Part()); _lod1('quoins',lambda *a,**k:Part())
