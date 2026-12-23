"""Gothic kit: Tudor arches, traceried windows, quatrefoil bands, blind panels, turrets, pinnacles, gables, battlements, cresting."""
import numpy as np
from core import *
from classical import *
from decor import octa
import core
def lod(): return core.LOD
ST=[(0,0),(.05,.05),(.24,.12),(.24,.20),(.06,.34),(0,.36)]      # string course (d,y)
HOOD=[(0,0),(0,.16),(.10,.16),(.17,.05),(.17,0)]
def tudor(w,h,rise,x=0,y=0,n=6,rho=.30):
    """closed outline of a four-centred opening, total height h (ccw from bottom left)"""
    if lod(): n=2
    r=rho*w if rho*w<rise*.95 else rise*.75; cx=w/2-r; sp=h-rise; f=lambda p:(cx+r*np.cos(p))*np.cos(p)-(rise-r*np.sin(p))*np.sin(p)     # tangent at p must hit the apex
    a,b=.05,np.pi/2
    for _ in range(50):
        c=(a+b)/2
        if f(a)*f(c)<=0: b=c
        else: a=c
    t=np.linspace(0,a,n+1); R_=[(cx+r*np.cos(q),sp+r*np.sin(q)) for q in t]
    return np.array([(x-w/2,y),(x+w/2,y)]+[(x+p,y+q) for p,q in R_]+[(x,y+h)]+[(x-p,y+q) for p,q in R_[::-1]])
def quatre(r,x=0,y=0,n=3,rot=0.):
    c=.5*r; rh=.52*r; t=np.linspace(-np.pi/4,np.pi/4,n+1)[:-1]; q=c*np.cos(t)+np.sqrt(rh*rh-(c*np.sin(t))**2); o=[]
    for k in range(4): a=t+k*np.pi/2+rot; o+=list(zip(x+q*np.cos(a),y+q*np.sin(a)))
    return np.array(o)
def lancet(w,h,x=0,y=0,rise=None,n=3): return arch_pts(w,h,'got',n,x,y,rise if rise else w*.62)
def pierce(outer,holes,m,z,d,back=None,wt=1.):
    """plate with recessed openings of depth d; back = material of the recess floor (None = open)"""
    if lod():
        o=flat(outer,(),m,z,wt); return o if back is None or back==m else o+join([flat(h,(),back,z+.02) for h in holes])
    o=Bag(); o+=flat(outer,holes,m,z,wt)
    for h in holes:
        o+=reveal(h,d,m,z)
        if back is not None: o+=flat(h,(),back,z-d,t0=True)
    return o.part()
def rect(x0,y0,x1,y1): return np.array([(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
def quatband(x0,x1,y0,y1,m,n=None,d=.10,z=.04,back=None):
    """frieze of quatrefoils in squares"""
    h=y1-y0; n=n or max(1,int(round((x1-x0)/(h*1.3)))); s=(x1-x0)/n
    if lod(): return flat(rect(x0,y0,x1,y1),(),m,z)
    return pierce(rect(x0,y0,x1,y1),[quatre(min(s,h)*.40,x0+s*(i+.5),(y0+y1)/2,rot=0) for i in range(n)],m,z,d,back or m)
def blind(x0,x1,y0,y1,m,n,d=.12,z=.03,back=None,mar=.12):
    """row of blind lancet panels"""
    s=(x1-x0)/n
    return pierce(rect(x0,y0,x1,y1),[lancet(s-mar,y1-y0-2*mar,x0+s*(i+.5),y0+mar) for i in range(n)],m,z,d,back or m)
def label(w,h,m,kind='sq',drop=.55,z=0.,e=.06):
    if lod(): return Part()
    if isinstance(kind,str): p=[(w/2+e,h-drop),(w/2+e,h+e),(-w/2-e,h+e),(-w/2-e,h-drop)]
    else: q=np.asarray(kind,float); p=[tuple(a) for a in q]
    return around(p,HOOD,m,z,caps=True)
def gwin(w,h,n=3,tiers=(.52,),m='tri_portland',glass='emit_window',z=0.,dep=.42,kind='rect',mb=.17,hood=True,fr=.16):
    """opening (list for the wall) and window: splayed jamb, mullions, transoms, pointed lights, glass, label. Base centred at origin."""
    if kind=='rect': out=rect(-w/2,0,w/2,h); inn=rect(-w/2+fr,fr*.8,w/2-fr,h-fr); top=lambda x:h-fr
    else:
        rs=w*.80; out=arch_pts(w,h,'got',5,rise=rs); inn=arch_pts(w-2*fr,h-1.8*fr,'got',5,0,fr*.8,rise=rs*(w-2*fr)/w); top=lambda x:h-rs-fr*.2
    W=w-2*fr; lw=(W-(n+1)*mb*.6)/n; ys=[inn[0][1]]+[h*t for t in tiers]+[None]; L=[]
    for i in range(n):
        cx=-W/2+mb*.6+lw/2+i*(lw+mb*.6)
        for a,b in zip(ys,ys[1:]):
            y0=a+mb*.45; y1=(b-mb*.45) if b else top(cx)-mb*.5
            L.append(lancet(lw,y1-y0,cx,y0,lw*.55,2))
    if kind!='rect':      # tracery in the head
        sp=h-rs; r=W*.20
        if n>=2: L.append(quatre(r,0,sp+rs*.40,3))
        if n>=3:
            for s in (-1,1): L.append(quatre(r*.52,s*W*.29,sp+rs*.17,2))
    if lod():
        g=Bag(); g+=flat(out,(),m,z+.03)
        for l in L: g+=flat(l,(),glass,z+.05)
        return (),g.part()
    o=Bag(); a=np.vstack([out,out[:1]]); b=np.vstack([inn,inn[:1]])
    o+=grid(np.stack([np.column_stack([a,np.full(len(a),z)]),np.column_stack([b,np.full(len(b),z-dep)])]),m)
    o+=flat(inn,L,m,z-dep)
    for l in L: o+=reveal(l,.13,m,z-dep)
    o+=flat(inn,(),glass,z-dep-.13,t0=True)
    if hood: o+=label(w,h,m,'sq' if kind=='rect' else [(p[0],p[1]) for p in out[2:]],z=z)
    return (out,),o.part()
def crockets(a,b,n,s,m,taper=.6):
    if lod(): return Part()
    a=np.array(a,float);b=np.array(b,float); return join([octa(s*(1-taper*(i+.5)/n),m).at(*(a+(b-a)*(i+.5)/n)) for i in range(n)])
def finial(h,m,n=8):
    if lod(): return lathe([(.07*h,0),(.13*h,.33*h),(.03*h,.55*h),(0,h)],6,m)      # lathe halves the sides again
    return lathe(np.array([(.0,-.02),(.09,0),(.05,.10),(.045,.22),(.15,.30),(.16,.36),(.05,.42),(.035,.62),(.09,.70),(.09,.76),(.025,.82),(0,1.)])*[h,h],n,m)
def cross(h,m): o=finial(h*.62,m,6); return o+bar((0,h*.5,0),(0,h,0),h*.05,h*.05,m,ends=True)+bar((-h*.16,h*.82,0),(h*.16,h*.82,0),h*.05,h*.05,m,ends=True)
def spire(r,h,m,n=8,crk=5,cs=.16,fin=None,fh=1.4):
    o=Bag(); p=plan(ngon(n,r)); o+=sweep([(0,0),(-(r-.05),h)],p,m,closed=True)
    if crk:
        for q in p: o+=crockets((q[0],.15,q[1]),(q[0]*.05,h,q[1]*.05),crk,cs,m)
    if fin: o+=finial(fh,fin).at(0,h-.05,0)
    return o.part()
def gablets(r,w,h,m,n=8):
    """little gable on each face"""
    if lod(): return Part()
    g=panel([(-w/2,0),(w/2,0),(0,h)],.14,m); return join([g.at(z=r-.10).x(R(360/n*k)) for k in range(n)])
def turret(r,ys,m,mb=None,lant=5.,sp=6.,corb=.28,gilt='gold_leaf',n=8,ax=None):
    """octagonal turret: ys = string levels bottom..corbel, blind panels per stage; lantern and crocketed spire on top"""
    mb=mb or m; o=Bag(); f=2*r*np.tan(np.pi/n); p=plan(ngon(n,r)); faces=range(n) if ax is None else ax
    if lod(): o+=sweep([(0,ys[0]),(0,ys[-1])],p,m,closed=True)
    else:
        for a,b in zip(ys,ys[1:]):
            k=max(1,int(round((b-a)/8.))); hh=(b-a)/k
            for j in range(k):
                y0=a+j*hh; one=pierce(rect(-f/2,y0,f/2,y0+hh),[lancet(f*.52,hh-1.5,0,y0+.75,None,2)],m,r,.09,mb)
                for q in faces: o+=one.x(R(360/n*q))
        for y in ys[1:-1]: o+=sweep([(0,y),(.20,y+.11),(.20,y+.20),(0,y+.36)],p,mb,closed=True)
    y=ys[-1]; o+=sweep([(0,y-.5),(corb*.45,y-.1),(corb,y+.25),(corb,y+.5),(.04,y+.7)],p,mb,closed=True); y+=.7; R2=r+.04; f2=2*R2*np.tan(np.pi/n); p2=plan(ngon(n,R2))
    if lod():
        o+=sweep([(0,y),(0,y+lant)],p2,m,closed=True)
        for q in range(n): o+=flat(lancet(f2*.5,lant*.72,0,y+.35),(),'win_dark',R2+.02).x(R(360/n*q))
    else:
        one=pierce(rect(-f2/2,y,f2/2,y+lant),[lancet(f2*.54,lant*.74,0,y+lant*.10,None,2)],mb,R2,.20,'win_dark')
        for q in range(n): o+=one.x(R(360/n*q))
    y+=lant; o+=sweep([(0,y),(.26,y+.22),(.26,y+.40),(-.05,y+.55)],p2,mb,closed=True); y+=.45; o+=gablets(R2+.05,f2*.96,1.35,mb,n).at(0,y,0)
    o+=spire(R2-.02,sp,m,n,4,.17,gilt,1.7).at(0,y,0); return o.part()
def pinnacle(s,h1,h2,m,fin=None):
    """square pinnacle"""
    sq=lambda a: plan(rectp(a,a)); o=Bag()
    if lod(): return box(s,h1,s,m)+sweep([(0,h1),(-s/2,h1+h2)],sq(s),m,closed=True)
    one=pierce(rect(-s/2,0,s/2,h1),[lancet(s*.5,h1-.5,0,.25,None,2)],m,s/2,.05,m)+panel([(-s/2-.05,h1),(s/2+.05,h1),(0,h1+s*.95)],.10,m).at(z=s/2-.05)
    for k in range(4): o+=one.x(R(90*k))
    o+=sweep([(0,h1-.12),(.09,h1-.05),(.09,h1),(0,h1+.06)],sq(s),m,closed=True); o+=sweep([(0,h1),(-s*.43+.02,h1+h2)],sq(s*.86),m,closed=True)
    for sx,sz in ((-1,-1),(1,-1),(1,1),(-1,1)): o+=crockets((sx*s*.43,h1+.2,sz*s*.43),(0,h1+h2,0),2,s*.16,m,.4)
    o+=lathe(np.array([(.05,0),(.16,.25),(.05,.42),(0,.9)])*s,5,fin or m).at(0,h1+h2-.10,0); return o.part()
def coping(w,y0,y1,m,dep=.5,crk=5,cs=.16,t=.20):
    """raking coping of a gable (shoulders y0, apex y1), wall plane z=0"""
    p=[(w/2+.05,y0),(0,y1),(-w/2-.05,y0)]; o=Bag(); o+=around(p,[(-.12,0),(-.12,.10),(t,.16),(t+.04,.04),(t+.04,-dep)],m,0,caps=False)
    for s in (-1,1): o+=crockets((s*(w/2+.05),y0+t+.10,-.05),(0,y1+t+.18,-.05),crk,cs,m,.2)
    return o.part()
def battle(path,y,m,h=1.15,th=.34,mer=.85,gap=.62,closed=False):
    """battlemented parapet along a plan path (outer face)"""
    o=Bag(); b=h*.52; o+=sweep([(0,y),(0,y+b),(-th,y+b),(-th,y)],path,m,closed)
    p=np.asarray(path,float); n=len(p)
    for i in range(n if closed else n-1):
        a,c=p[i],p[(i+1)%n]; L=np.linalg.norm(c-a); t=(c-a)/L; nn=np.array([-t[1],t[0]]); k=max(1,int(round((L+gap)/(mer+gap)))); q=(L-(k-1)*gap)/k
        for j in range(k):
            e=a+t*(j*(q+gap)+q/2)-nn*th/2; M=frame((e[0],y+b,e[1]),(t[0],0,t[1]),(0,1,0),(nn[0],0,nn[1])); o+=(box(q,h-b,th,m) if lod() else box(q,h-b-.08,th,m,top=False)+box(q+.06,.10,th+.12,m,0,h-b-.10,0,.03,bottom=True)).x(M)
    return o.part()
def cresting(L,h,m,step=.62):
    """iron cresting along X, base at y=0 (single sheets of a double-sided material)"""
    if lod(): return Part()
    n=max(1,int(L/step)); s=L/n; o=Bag(); o+=bar((-L/2,.05,0),(L/2,.05,0),.06,.10,m); o+=bar((-L/2,h*.42,0),(L/2,h*.42,0),.04,.05,m)
    P=np.array([(-.05,0),(.05,0),(.06,.30),(.20,.52),(.05,.60),(0,1.),(-.05,.60),(-.20,.52),(-.06,.30)])*[s*.9,h]
    for i in range(n): o+=flat(P,(),m).at(-L/2+s*(i+.5),0,0)
    return o.part()
def hipped(x,z,rx,rz,y0,y1,m,ml=None,hip=.10):
    """hipped roof: half sizes at the eaves, half sizes at the ridge"""
    B=[(-x,z),(x,z),(x,-z),(-x,-z)]; U=[(-rx,rz),(rx,rz),(rx,-rz),(-rx,-rz)]; o=Bag()
    for k in range(4):
        a,b=B[k],B[(k+1)%4]; c,d=U[(k+1)%4],U[k]; o+=quad((a[0],y0,a[1]),(b[0],y0,b[1]),(c[0],y1,c[1]),(d[0],y1,d[1]),m)
        if ml and not lod(): o+=bar((a[0],y0,a[1]),(d[0],y1,d[1]),hip*2,hip,ml)
    if rx>0 and rz>0: o+=cap(U,y1,ml or m)
    return o.part()
