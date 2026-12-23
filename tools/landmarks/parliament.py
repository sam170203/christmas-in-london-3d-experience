"""Palace of Westminster without the clock tower (elizabeth_tower.py). Origin: middle of the footprint; +Z = river front, +X = north. Plan, heights and roof shapes follow the open map (one half is mapped in detail, the other mirrors it); the bays, towers and spires are drawn here."""
import sys; sys.path.insert(0,'lib')
from pipe import *; from core import *; from classical import *; from gothic import *; from decor import *; import classical, core
mat('tri_portland_pw',(.60,.51,.365),.8); mat('tri_portland_pw2',(.50,.425,.305),.82); mat('tri_slate_pw',(.085,.092,.10),.5); mat('tri_granite_pw',(.30,.285,.26),.7); mat('tri_paving_pw',(.23,.22,.205),.75); mat('metal_pw_iron',(.09,.10,.11),.45,.6)
mat('gold_et',(.86,.58,.20),.30,1.); mat('emit_window',emit=(1,.60,.26),strength=1.0); mat('emit_window_dim',emit=(1,.55,.22),strength=.2); mat('emit_lamp',emit=(1,.76,.46),strength=9.)
S1,S2,SL,GR,GO,E1,E2,DK='tri_portland_pw','tri_portland_pw2','tri_slate_pw','tri_granite_pw','gold_et','emit_window','emit_window_dim','win_dark'
_b={}; gwin_full=gwin
def gwin(w,h,n=3,tiers=(.52,),m=S1,glass=E1,z=0.,dep=.42,kind='rect',mb=.17,hood=True,fr=.16):
    """window for a distant view: true recess, glazed lights laid on the tracery plane"""
    if lod(): return gwin_full(w,h,n,tiers,m,glass,z,dep,kind,mb,hood,fr)
    core.LOD=1; g=gwin_full(w,h,n,tiers,m,glass,-dep-.03,0,kind,mb,False,fr)[1]; core.LOD=0
    out=rect(-w/2,0,w/2,h) if kind=='rect' else arch_pts(w,h,'got',4,rise=w*.80)
    o=Bag([g,reveal(out,dep+.02,m,z)]); W=w-2*fr; lw=W/n
    for i in range(1,n): o+=bar((-W/2+lw*i,.1,z-dep+.06),(-W/2+lw*i,h*(.97 if kind=='rect' else .80),z-dep+.06),mb*.8,.14,m)
    if hood and kind!='rect': o+=around([(p[0],p[1]) for p in out[2:]],[(0,0),(0,.16),(.16,.05),(.16,0)],m,z)
    return (out,),o.part()
def tur(r,h,lant,sp):
    """corner turret for a distant view: shaft with strings, lantern band, spirelet"""
    k=('t',r,h,lant,sp,lod())
    if k in _b: return _b[k]
    p=plan(ngon(8 if not lod() else 5,r)); o=Bag(); o+=sweep([(0,0),(0,h)],p,S1,closed=True); f=2*r*np.tan(np.pi/8); y=h+lant
    o+=sweep([(0,h-.3),(.20,h),(.20,h+.25),(.03,h+.4),(.03,y),(.22,y+.15),(.22,y+.35),(-.06,y+.45),(-(r-.06),y+.45+sp)],p,S1,closed=True)
    if not lod():
        for q in (4.4,12.95,19.0): o+=sweep([(0,q),(.14,q+.12),(.14,q+.24),(0,q+.40)],p,S1,closed=True)
        for k_ in range(8): o+=flat(lancet(f*.55,lant*.75,0,h+.5,None,2),(),DK,r+.045).x(R(45*k_)); o+=flat(lancet(f*.5,5.2,0,h-6.3,None,2),(),S2,r+.02).x(R(45*k_))
        o+=finial(1.0,GO,5).at(0,y+.4+sp,0)
    _b[k]=o.part(); return _b[k]
def band(x0,x1,y0,y1,n,z=.05): 
    s=(x1-x0)/n; o=Bag([flat(rect(x0,y0,x1,y1),(),S1,z)])
    for i in range(n): o+=flat(lancet(s*.68,(y1-y0)*.82,x0+s*(i+.5),y0+(y1-y0)*.09,None,2),(),S2,z+.012)
    return o.part()
def bay(w,h,g,attic=False):
    """one bay between buttresses: basement light, tall principal window, upper window, carved bands"""
    k=(round(w,2),h,g,attic,lod())
    if k in _b: return _b[k]
    o=Bag(); H=[]; e=lambda i:(E1,DK,E2,DK,E1,E2)[(g*5+i*7)%6]
    def put(p,y): h_,q=p; nonlocal o; o+=q.at(0,y,0); H.extend([np.asarray(r)+[0,y] for r in h_])
    ww=w-2.0
    if lod():
        o+=flat(rect(-w/2,0,w/2,h),(),S1,0)
        for y,q,i in ((1.6,2.4,0),(5.4,5.6,1),(13.6,3.6,2)): o+=flat(rect(-ww/2+.2,y,ww/2-.2,y+q),(),e(i),.03)
        if attic: o+=flat(rect(-ww/2+.2,h-3.4,ww/2-.2,h-1.2),(),e(3),.03)
        o+=flat(rect(-w/2,h,w/2,h+1.2),(),S1,.12); _b[k]=o.part(); return _b[k]
    put(gwin(ww*.8,2.5,2,(),S1,e(0),hood=False,dep=.35),1.5); put(gwin(ww,5.8,3,(.46,),S1,e(1),kind='got',dep=.4),5.2); put(gwin(ww,3.7,3,(),S1,e(2),dep=.35),13.5)
    if attic: put(gwin(ww,2.4,3,(),S1,e(3),hood=False,dep=.35),h-3.6)
    o+=flat(rect(-w/2,0,w/2,h),H,S1,0); a=w/2-.45
    o+=band(-a,a,11.55,12.95,5); o+=band(-a,a,17.75,19.05,6)
    for y in (4.4,12.95,17.35,h-.55)+((19.3,) if attic else ()): o+=sweep(np.array(ST)*[1.1,1.]+[0,y],[(-w/2,0),(w/2,0)],S1)
    o+=flat(rect(-a,h,a,h+1.05),(),S1,.12); o+=join([flat(lancet(.42,.8,-a+2*a/5*(i+.5),h+.12,None,2),(),DK,.14) for i in range(5)]); o+=slab(w,.14,.30,S1,0,h+1.05,-.02); o+=pinnacle(.34,.7,1.0,S1).at(0,h+1.1,.10)
    _b[k]=o.part(); return _b[k]
def butt(h,sp=3.6,r=.62):
    """octagonal buttress with a spirelet"""
    k=('b',h,sp,r,lod())
    if k in _b: return _b[k]
    p=plan(ngon(8 if not lod() else 4,r)); o=Bag(); o+=sweep([(.16,0),(.16,1.2),(0,1.5),(0,h+1.9)] if not lod() else [(0,0),(0,h+1.9)],p,S1,closed=True)
    if not lod():
        for y in (4.4,12.95,17.35,h-.55): o+=sweep([(0,y),(.12,y+.12),(.12,y+.22),(0,y+.36)],p,S1,closed=True)
        o+=sweep([(0,h+1.6),(.13,h+1.8),(.13,h+1.95),(-.08,h+2.05)],p,S1,closed=True)
    o+=sweep([(-.06,h+1.9),(-(r-.05),h+1.9+sp)],p,S1,closed=True); o+=finial(.75,GO,5).at(0,h+1.85+sp,0) if not lod() else Part()
    _b[k]=o.part(); return _b[k]
def front(L,n,h,attic=False,seed=0,ends=(1,1)):
    """row of n bays, wall plane z=0, x -L/2..L/2"""
    o=Bag(); w=L/n
    for i in range(n): o+=bay(w,h,(i*7+seed)%4,attic).at(-L/2+w*(i+.5),0,0)
    for i in range(0 if ends[0] else 1,n+1 if ends[1] else n): o+=butt(h).at(-L/2+w*i,0,.12)
    return o.part()
def side(p,x0,z0,x1,z1):
    """places a front on the line (x0,z0)->(x1,z1); the outside is on the right-hand side seen from above going along it"""
    a=math.degrees(math.atan2(-(z1-z0),x1-x0)); return p.x(R(a)).at((x0+x1)/2,0,(z0+z1)/2)
def block(x0,x1,z0,z1,h,rh,m=S2,ins=.6,top=0.12,walls=True):
    """plain mass with a hipped iron roof"""
    o=Bag(); cx,cz=(x0+x1)/2,(z0+z1)/2; w,d=x1-x0,z1-z0; o+=sweep([(0,0),(0,h)],plan(rectp(w,d,cx,cz)),m,closed=True) if walls else Part(); o+=cap(rectp(w,d,cx,cz),h,'tri_lead')
    a,b=w/2-ins,d/2-ins; r=min(a,b)*(1-top); q=lambda e,y:np.array([(cx-a+e,y,cz+b-e),(cx+a-e,y,cz+b-e),(cx+a-e,y,cz-b+e),(cx-a+e,y,cz-b+e)]); o+=loft([q(0,h+.02),q(r,h+rh)],SL,capt=False); o+=cap(rectp(2*(a-r),2*(b-r),cx,cz),h+rh,'tri_lead')
    if not lod() and rh>1: 
        for s in (-1,1): o+=bar((cx-a+r,h+rh+.12,cz+s*(b-r)),(cx+a-r,h+rh+.12,cz+s*(b-r)),.10,.30,'metal_pw_iron') if w>d else bar((cx+s*(a-r),h+rh+.12,cz-b+r),(cx+s*(a-r),h+rh+.12,cz+b-r),.10,.30,'metal_pw_iron')
    return o.part()
def tower(w,d,h,rh,n=(2,2),corner=(1.0,5.2),seed=0,faces='NSEW'):
    """pavilion tower with corner turrets and a steep crested roof, centred"""
    o=Bag(); 
    def face(W,k):
        f=Bag(); H=[]; b=W/k
        for i in range(k):
            for y,hh,q in ((1.5,2.5,0),(5.2,5.8,1),(13.5,3.7,2),(19.6,5.4,3)):
                g=(E1,DK,E2,E1,DK,E2,DK)[(i*3+q*5+seed+int(W))%7]
                if lod(): f+=flat(rect(-W/2+b*(i+.5)-b*.34,y,-W/2+b*(i+.5)+b*.34,y+hh),(),g,.03); continue
                p,r=gwin(b*.68,hh,2,(.5,) if hh>4 else (),S1,g,dep=.35,kind='got' if q==3 else 'rect'); f+=r.at(-W/2+b*(i+.5),y,0); H+=[np.asarray(t)+[-W/2+b*(i+.5),y] for t in p]
        f+=flat(rect(-W/2,0,W/2,h),H,S1,0)
        if not lod():
            for y in (4.4,12.95,17.35,19.0,h-.7): f+=sweep(np.array(ST)*[1.1,1.]+[0,y],[(-W/2,0),(W/2,0)],S1)
            f+=band(-W/2+.9,W/2-.9,11.55,12.95,4*k); f+=band(-W/2+.9,W/2-.9,h-2.0,h-.75,5*k)
        f+=battle([(-W/2,.15),(W/2,.15)],h-.1,S1,1.3,.3,.7,.5) if not lod() else flat(rect(-W/2,h,W/2,h+1.1),(),S1,.1)
        return f.part()
    fa=face(w-corner[0],n[0]); fb=face(d-corner[0],n[1])
    for c,p in (('E',fa.at(0,0,d/2)),('W',fa.x(R(180)).at(0,0,-d/2)),('N',fb.x(R(90)).at(w/2,0,0)),('S',fb.x(R(-90)).at(-w/2,0,0))):
        if c in faces: o+=p
    t=tur(corner[0],h,2.0,corner[1]-2.0)
    for sx in (-1,1):
        for sz in (-1,1): o+=t.at(sx*w/2,0,sz*d/2)
    o+=block(-w/2,w/2,-d/2,d/2,h,rh,walls=False,top=.42); return o.part()
def spirelet(r,y0,y1,y2,n=8):
    """ventilation turret: open lantern and spire"""
    o=Bag(); p=plan(ngon(n,r)); o+=sweep([(.25,y0),(.25,y0+.4),(0,y0+.7),(0,y1)],p,S1,closed=True); f=2*r*np.tan(np.pi/n); one=flat(lancet(f*.55,(y1-y0)*.55,0,y0+(y1-y0)*.38,None,2),(),DK,r+.03)
    for k in range(n): o+=one.x(R(360/n*k))
    o+=sweep([(0,y1-.3),(.30,y1),(.30,y1+.2),(-.05,y1+.3)],p,S1,closed=True); o+=gablets(r+.05,f,1.3,S1,n).at(0,y1+.2,0); o+=spire(r,y2-y1,S1,n,3,.22,GO,1.6).at(0,y1+.2,0); return o.part()
def victoria():
    """square royal tower, 22 m wide, 98.5 m to the turret tips"""
    o=Bag(); w=9.6; ys=[0,6,20.5,37.5,56.5,76.5]
    def face(arch):
        f=Bag(); H=[]; b=2*w/3
        if arch:
            A=[arch_pts(9.0+2*e,16.0+e,'got',8,rise=7.0) for e in (0,.45,.9,1.35)]; H.append(A[3])
            for i in (3,2,1): f+=reveal(A[i],.45,S1,-(3-i)*.45,skip_bottom=True); ring=np.concatenate([A[i][1:],A[i][:1],A[i-1][:1],A[i-1][1:][::-1]]); f+=flat(ring if area2(ring)>0 else ring[::-1],(),S1,-(3-i)*.45-.45)
            f+=reveal(A[0],1.2,S1,-1.35,skip_bottom=True); f+=flat(A[0],(),DK,-2.5)
        else:
            for i in range(3): p,r=gwin(3.2,9.0,3,(.45,),S1,DK if i!=1 else E1,kind='got'); f+=r.at(-w+b*(i+.5),7.6,0); H+=[np.asarray(t)+[-w+b*(i+.5),7.6] for t in p]
        for q,(y,hh) in enumerate(((23.0,9.6),(41.0,12.4),(59.8,13.4))):
            for i in range(3):
                p,r=gwin(3.9,hh,4 if not lod() else 3,(.36,.62),S1,(E2,DK,E1,DK,E2,DK,E1,DK,E2)[q*3+i],kind='got',dep=.7,mb=.22,fr=.24); f+=r.at(-w+b*(i+.5),y,0); H+=[np.asarray(t)+[-w+b*(i+.5),y] for t in p]
        f+=flat(rect(-w,0,w,79.0),H,S1,0)
        for i in range(1,3): f+=slab(.8,56.0,.55,S1,-w+b*i,20.6,0); f+=pinnacle(.9,3.4,3.4,S1,GO).at(-w+b*i,79.0,.2)
        for y,hh in ((18.9,1.7),(35.0,2.3),(55.0,2.5),(75.0,2.3)): f+=band(-w,w,y,y+hh,18,.08); f+=sweep(np.array(ST)*[2.0,1.5]+[0,y+hh],[(-w,0),(w,0)],S1); f+=sweep(np.array(ST)*[1.5,1.2]+[0,y-.45],[(-w,0),(w,0)],S1)
        f+=pierce(rect(-w,79.0,w,81.2),[lancet(1.1,1.75,-w+2*w/12*(i+.5),79.2,None,2) for i in range(12)],S1,.15,.3,None if not lod() else DK); f+=slab(2*w,.22,.5,S1,0,81.2,-.1); return f.part()
    fa,fb=face(True),face(False)
    o+=fa.x(R(180)).at(0,0,-w-.9); o+=fa.x(R(-90)).at(-w-.9,0,0); o+=fb.at(0,0,w+.9); o+=fb.x(R(90)).at(w+.9,0,0)
    t=turret(2.15,ys+[80.5],S1,S1,6.6,8.2,.4,GO)
    for sx in (-1,1):
        for sz in (-1,1): o+=t.at(sx*(w+.3),0,sz*(w+.3)); o+=join([pinnacle(.7,3.2,3.6,S1,GO).at(0,80.6,0).at(sx*(w+.3)+2.1*math.cos(a),0,sz*(w+.3)+2.1*math.sin(a)) for a in ((np.arange(4)*2+1)*np.pi/4)]) if not lod() else Part()
    o+=block(-w-.6,w+.6,-w-.6,w+.6,80.4,8.0,walls=False,ins=1.6,top=.25); o+=lathe([(.30,88),(.22,100),(.10,118),(.28,118.2),(.28,118.6),(0,118.9)],8,'metal_pw_iron')
    o+=join([bar((sx*2.,88.3,sz*2.),(0,97,0),.2,.2,'metal_pw_iron') for sx in (-1,1) for sz in (-1,1)]) if not lod() else Part()
    return o.part()
def central():
    """octagonal lantern over the central lobby, 91 m"""
    o=Bag(); r=8.6; f=2*r*np.tan(np.pi/8); p=plan(ngon(8,r)); p0,q0=gwin(3.6,11.5,3,(.40,),S1,E2,kind='got',dep=.6); hs=[np.asarray(t)+[0,29.] for t in p0]; one=flat(rect(-f/2,16,f/2,44),hs,S1,r)+q0.at(0,29.,r)+quatband(-f/2,f/2,41.6,43.2,S1,4,.15,r+.06)+sweep(np.array(ST)*[1.8,1.5]+[0,43.2],[(-f/2,0),(f/2,0)],S1).at(0,0,r)+sweep(np.array(ST)*[1.4,1.2]+[0,27.4],[(-f/2,0),(f/2,0)],S1).at(0,0,r)+battle([(-f/2,r+.1),(f/2,r+.1)],44.2,S1,1.6,.35,.8,.6)
    for k in range(8): o+=one.x(R(45*k)); a=np.radians(45*k+22.5); R0=r/np.cos(np.pi/8); o+=pinnacle(1.3,31.0,7.0,S1,GO).x(R(45*k+22.5)).at(R0*np.sin(a),17,R0*np.cos(a))
    r2=5.6; f2=2*r2*np.tan(np.pi/8); p1,q1=gwin(2.4,9.4,2,(.45,),S1,DK,kind='got',dep=.5); hs=[np.asarray(t)+[0,48.5] for t in p1]; two=flat(rect(-f2/2,44,f2/2,61),hs,S1,r2)+q1.at(0,48.5,r2)+sweep(np.array(ST)*[1.6,1.4]+[0,60.2],[(-f2/2,0),(f2/2,0)],S1).at(0,0,r2)+panel([(-f2/2,0),(f2/2,0),(0,3.6)],.25,S1).at(0,60.8,r2-.1)
    for k in range(8): o+=two.x(R(45*k)); a=np.radians(45*k+22.5); R0=r2/np.cos(np.pi/8); o+=pinnacle(.8,18.0,4.6,S1,GO).x(R(45*k+22.5)).at(R0*np.sin(a),44,R0*np.cos(a)); a=np.radians(45*k+22.5); o+=bar((7.9*np.sin(a),46,7.9*np.cos(a)),(5.9*np.sin(a),54,5.9*np.cos(a)),.4,.7,S1) if not lod() else Part()
    o+=cap(p,44.4,'tri_lead'); o+=spire(5.3,27.5,S1,8,12,.42,GO,3.2).at(0,61,0)
    if not lod():
        for k in range(4): o+=(panel([(-.7,0),(.7,0),(.7,1.8),(0,3.2),(-.7,1.8)],.2,S1)+flat(lancet(.8,2.2,0,.1),(),DK,.22)+box(1.2,1.8,1.2,S1,0,0,-.6)).x(R(90*k)).at(4.0*np.sin(np.radians(90*k)),67.0,4.0*np.cos(np.radians(90*k)))
    return o.part()
def hall():
    """Westminster Hall: long medieval hall with its great slate roof; centred, long axis X, north gable at +X"""
    o=Bag(); L,W=75.,21.; o+=sweep([(0,0),(0,14)],plan(rectp(L-2.6,W)),S2,closed=True)
    n=1; o+=quad((-L/2,13.7,W/2+.6),(L/2,13.7,W/2+.6),(L/2,28,0),(-L/2,28,0),SL); o+=quad((L/2,13.7,-W/2-.6),(-L/2,13.7,-W/2-.6),(-L/2,28,0),(L/2,28,0),SL)
    for s in (-1,1):
        H=[]; g=Bag(); p,r=gwin(7.4,13.5,7 if not lod() else 3,(.34,.56),S1,E1 if s>0 else E2,kind='got',dep=.9,mb=.2); g+=r.at(0,7.0,0); H=[np.asarray(t)+[0,7.0] for t in p]; g+=flat([(-W/2,0),(W/2,0),(W/2,14),(0,28.6),(-W/2,14)],H,S1,0); g+=coping(W,14.2,28.6,S1,.6,9,.3); g+=pinnacle(1.0,1.4,3.6,S1,GO).at(0,28.8,-.3)
        if s>0 and not lod(): d=arch_pts(3.6,5.6,'got',5); g+=flat(d,(),'tri_wood',.05); g+=around([tuple(q) for q in d[1:]]+[tuple(d[0])],[(0,0),(0,.3),(.35,.4),(.6,.15),(.6,0)],S1,0); g+=band(-W/2+1.,-2.6,1.2,5.6,6); g+=band(2.6,W/2-1.,1.2,5.6,6)
        o+=g.x(R(90*s)).at(s*L/2,0,0)
    for z in (-1,1): o+=tower(6.4,6.4,21,1.2,(1,1),(.7,3.0),3).at(L/2-1.0,0,z*(W/2+3.0))
    if not lod():
        for i in range(7): x=-L/2+5.4+10.7*i; o+=(slab(1.2,9.5,2.4,S1)+flat(lancet(3.4,6.0,5.3,5.6,None,3),(),E1 if i%3==0 else DK,.05)).x(R(180)).at(x,0,-W/2)
    return o.part()
def terrace():
    o=Bag(); x0,x1=-98.,110.; z=47.6
    o+=quad((x0,.0,z),(x1,.0,z),(x1,.0,37.),(x0,.0,37.),'tri_paving_pw'); pr=[(.9,-7.5),(.35,-1.2),(.35,-.9),(.10,-.6),(0,-.2),(0,.95),(.14,1.0),(.14,1.2),(-.45,1.2),(-.45,1.0),(-.32,.95),(-.32,0)]
    o+=sweep(pr,[(x0,z),(x1,z)],GR)
    for a,b in ((110.,140.),(-128.,-98.)): o+=sweep([(.9,-7.5),(.35,-1.2),(.35,-.9),(.10,-.6),(0,-.2),(0,.9)],[(a,z+1.4),(b,z+1.4)],GR)
    n=20; lamp=lathe([(.16,1.2),(.16,1.5),(.07,1.8),(.06,3.5),(.12,3.6)],6,'metal_pw_iron')+lathe([(.10,3.6),(.21,4.15),(.22,4.2)],6,'emit_lamp')+lathe([(.24,4.2),(.12,4.45),(0,4.7)],6,'metal_pw_iron')
    if lod(): lamp=box(.34,.6,.34,'emit_lamp',0,3.6,0)
    for i in range(n): o+=lamp.at(x0+(x1-x0)*(i+.5)/n,0,z-.15)
    return o.part()
def build(m):
    set_det(2); _b.clear(); o=Bag(); h=20.0
    def add(nm,p): log(nm,p.tris); m.add(p,'body')
    # river front: two wings, a higher centre between two towers, end pavilions
    q=Bag(); q+=front(68,13,h,seed=1).at(-64,0,37.); q+=front(66,12,h,seed=2).at(77,0,37.); q+=front(63.5,12,23.6,True,3).at(7,0,37.2)
    q+=block(-98,-30,15,37,h,4.2,walls=False); q+=block(44,110,15,37,h,4.2,walls=False); q+=block(-25,39,14,37.2,23.6,4.6,walls=False); q+=side(front(23,4,23.6,True,1,(0,0)),39,37,39,14) if False else quad((39,20,37),(39,20,14),(39,23.6,14),(39,23.6,37),S2); q+=quad((-25,20,14),(-25,20,37),(-25,23.6,37),(-25,23.6,14),S2)
    t=tower(6.6,8.6,30.5,6.2,(1,1),(.85,5.4),1); q+=t.at(-27.6,0,34.2); q+=t.at(41.6,0,34.2); add('river',q.part())
    q=Bag(); t=tower(8.6,11.0,28.2,5.6,(2,2),(.98,6.4),2)
    for xs in ((114.7,135.4),(-102.7,-122.4)):
        for x in xs: q+=t.at(x,0,42.6)
        a,b=min(xs)+4.3,max(xs)-4.3; q+=front(b-a,2,22.0,True,4,(0,0)).at((a+b)/2,0,47.3); q+=block(a,b,37,47.3,22.,4.,walls=False)
    add('pavilions',q.part())
    # other fronts
    q=Bag(); q+=side(front(47,9,h,seed=1),139.6,37,139.6,-10); q+=side(front(44,8,h,seed=2),-127,-7,-127,37); q+=side(front(51,10,h,seed=0),145.5,-22.3,94.5,-22.3); q+=side(front(104,19,h,seed=3),-.5,-50,-104.5,-50); q+=side(front(20,4,h,seed=1,ends=(0,1)),-105,-50,-105,-30); q+=side(front(27,5,h,seed=2),0,-22.5,0,-49.5); q+=side(front(13.3,2,h,seed=2,ends=(0,1)),146,-9,146,-22.3); add('fronts',q.part())
    q=Bag()      # masses and roofs behind
    for b in ((110,139.6,22,37,h,4.2),(122,139.6,-10,22,h,4.2),(94,146,-22.3,-9,h,4.2),(-127,-81,21,37,h,4.2),(-127,-118,-7,21,h,3.6),(-105,0,-50,-34,h,4.2),(-105,-81,-34,-4,h,4.2),(0,15,-50,-22,15,4)): q+=block(b[0]+.75,b[1]-.75,b[2]+.75,b[3]-.75,*b[4:])
    for b in ((-81,-36,-20,-2,24.5,4.4),(48.5,90,-19,-1.6,24.5,4.4),(-36,48.5,-21,0,17,3.0),(-84,-71,0,14,18,2.0),(-37,-21.5,0,14,18,2),(-5,17,0,14,19,2),(34,49,0,14,18,2),(86,96,-22,22,h,3.0),(-13,14,-34,-20,16,3.4),(17,48,-46,-22,15,3)): q+=block(*b)
    q+=block(15.5,30,-48,-20,16,6.5); q+=tower(9.5,5,24,2.5,(2,1),(.7,3.4),2,'NSW').at(-52.5,0,-51.6); add('masses',q.part())
    a=2.9; q=hall().x(R(-a)).at(53,0,-61.5); add('hall',q)
    q=Bag(); q+=box(5,38.-20,5,S1,91.6,19,12.2); q+=spirelet(1.9,36.8,43.5,50).at(91.6,0,12.2); q+=join([pinnacle(.7,2.0,2.2,S1).at(91.6+sx*2.3,37,12.2+sz*2.3) for sx in (-1,1) for sz in (-1,1)])
    for x,z in ((113.2,24.6),(-100,26),(-76,24.6),(70,24.6)): q+=spirelet(1.55,22.5,32.0,38.5).at(x,0,z)
    for x,z in ((92.7,.5),(-86,1),(-32,-10),(44,-10),(-60,-42),(-18,-42)): q+=spirelet(1.3,21,28.,33.5).at(x,0,z)
    add('spirelets',q.part()); add('central',central().at(6,0,3)); add('victoria',victoria().at(-116.2,0,-18.6)); add('terrace',terrace())
    # floodlighting
    for x in np.arange(-94,110,8.2):
        c=-30<x<44; m.flood((x,.5,45.8),(x,9.5,37.),1.0,2500,100,.8,.4); m.flood((x,1.0,46.6),(x,24 if c else 20,37.),.55,2600,60,.8,.4)
    for x in (112,118,125,132,138,-100,-107,-112,-118,-125): m.flood((x,-.5,57),(x,14,48),1.05,2500,90,.8,.4)
    for x in (-27.6,41.6): m.flood((x,24.2,43),(x,29,38.4),.9,2800,110)
    for x in (114.7,135.4,-102.7,-122.4): m.flood((x,20.6,56),(x,31,48),.7,2800,80)
    for z in np.arange(-6,38,8.): m.flood((149,.5,z),(139.6,10,z),.95,2500,100,.8,.4); m.flood((-137,.5,z),(-127,10,z),.95,2500,100,.8,.4)
    for x in np.arange(98,146,8.): m.flood((x,.5,-31),(x,10,-22.3),.95,2500,100,.8,.4)
    for x in np.arange(-101,0,8.4): m.flood((x,.5,-60),(x,10,-50),.95,2500,100,.8,.4)
    m.flood((106,.5,-57),(91,12,-59.5),1.0,2500,95,.8,.5)
    for i in range(4):
        a=math.radians(90*i); u=np.array([math.sin(a),math.cos(a)]); v=np.array([u[1],-u[0]]); C=np.array([-116.2,-18.6]); P=lambda r,s,y:(C[0]+u[0]*r+v[0]*s,y,C[1]+u[1]*r+v[1]*s); g=21 if i in(0,1) else .8
        for s in (-1,1): m.flood(P(27,s*9,g),P(10.5,s*5,32),1.05,2600,70,.8,.5); m.flood(P(34,s*9,g),P(10.5,s*4,62),1.1,2600,42,.8,.5)
        if g<2: m.flood(P(20,0,.8),P(10.5,0,9),.9,2500,90)
        m.flood(P(14,0,82.5),P(9,0,92),.45,3600,120)
    for k in range(8): a=np.radians(45*k); m.flood((6+17*np.sin(a),24.5,3+17*np.cos(a)),(6+8*np.sin(a),37,3+8*np.cos(a)),.95,2600,75); m.flood((6+8*np.sin(a),45.5,3+8*np.cos(a)),(6+4.6*np.sin(a),60,3+4.6*np.cos(a)),.95,2800,85); m.flood((6+15*np.sin(a),44,3+15*np.cos(a)),(6+2.6*np.sin(a),76,3+2.6*np.cos(a)),.8,3400,45)
if __name__=='__main__':
    r=lambda a,b,c,d,n,h:dict(name=n,poly=[[a,c],[b,c],[b,d],[a,d]],height=h)
    c=[r(-128,140.6,-8,48.4,'palace',25),r(-105.8,.8,-50.9,-8,'west range',25),r(-128,-104,-31,-8,'victoria tower',100),r(94,146,-23.3,-8,'north link',24),r(0,96,-48,-8,'halls',20),r(14,96,-80,-48,'westminster hall',28)]
    run('parliament',build,[((330,3,280),(20,24,20),58),((30,1.7,110),(30,14,37),75),((150,1.7,90),(118,16,40),72),((-190,1.7,-110),(-110,42,-18),66),((60,30,75),(6,50,3),52),((150,1.7,-95),(80,12,-50),70),((20,150,240),(0,0,0),62)],world=(700.9,0,1193.7),yaw=83.2,light=(2048,1024),rays=(6,12),ground=-5.0,far={'*':.4,'err':.35},near={'*':.5,'err':.09},
     meta=dict(title='Palace of Westminster',collision=c,viewpoints=[dict(pos=[330,3,280],look=[20,24,20])],note='The clock tower is a separate model (elizabeth_tower). Terrace at y=0, river wall face at z=47.6.'))
