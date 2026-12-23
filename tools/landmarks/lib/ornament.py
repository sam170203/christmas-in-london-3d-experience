"""Shared ornaments: urns, clock dials, Gibbs surrounds, louvres, royal arms, garlands."""
from classical import *; import classical as CL
mat('paint_dial_blue',(.008,.012,.045),.35)
def crown(w,m,d=.012):
    o=Bag(); o+=panel([(-.5*w,0),(.5*w,0),(.52*w,.14*w),(-.52*w,.14*w)],d,m)
    for s in (-1,1): t=np.linspace(0,np.pi/2,6); o+=tube(np.column_stack([s*(.45*w)*np.cos(t)**.7,.14*w+.52*w*np.sin(t)*(1-.12*np.sin(2*t)),np.full(6,d*.6)]),.045*w,5,m)
    o+=tube([(0,.14*w,d*.6),(0,.66*w,d*.6)],.04*w,5,m); o+=sphere(.075*w,8,m).at(0,.74*w,d*.6); o+=panel([(-.03*w,.80*w),(.03*w,.80*w),(.03*w,.98*w),(-.03*w,.98*w)],d,m); o+=panel([(-.09*w,.86*w),(.09*w,.86*w),(.09*w,.92*w),(-.09*w,.92*w)],d,m); return o.part()
def urn(h,m,n=12):
    if CL.lod(): return lathe(np.array([(.17,0),(.09,.15),(.28,.55),(0,1.)])*h,6,m)
    return lathe(np.array([(.16,0),(.17,.05),(.09,.10),(.08,.18),(.22,.34),(.27,.52),(.25,.60),(.29,.63),(.29,.67),(.17,.72),(.10,.80),(.05,.86),(.08,.92),(0,1.)])*h,n,m)
def dial(r,face,gilt,hour=5,minute=22,n=36,nodes=False):
    """clock dial facing +Z, r = outer radius; returns (static, hour hand, minute hand)"""
    o=Bag(); a=np.linspace(0,2*np.pi,n+1)[:-1]; o+=flat(np.column_stack([r*np.cos(a),r*np.sin(a)]),(),face,0)
    ring=lambda r0,r1,z:lathe([(r0,0),(r0,z),(r1,z),(r1,0)][::-1],n,gilt).x(R(90,'x'))
    o+=ring(r*.96,r*1.04,r*.03); o+=ring(r*.64,r*.67,r*.012)
    for i in range(12 if CL.lod()==0 else 0):
        t=np.radians(-30*i); k={0:3,3:2,6:3,9:2}.get(i,1+(i%3)); b=slab(r*.045,r*.20,r*.012,gilt,0,r*.70,0); w=.065*r
        for j in range(k): o+=b.at((j-(k-1)/2)*w).x(R(np.degrees(t),'z'))
    for i in range(60):
        if i%5: o+=slab(r*.012,r*.035,r*.01,gilt,0,r*.915,0,sides='').x(R(-6*i,'z')) if CL.lod()==0 else Part()
    def hand(L,w): return panel([(-w*.5,-L*.22),(w*.5,-L*.22),(w*.35,0),(w*.75,L*.62),(0,L),(-w*.75,L*.62),(-w*.35,0)],r*.012,gilt,back=False)
    hh=hand(r*.55,r*.10).at(z=r*.02); mh=hand(r*.88,r*.07).at(z=r*.035); hub=lathe([(r*.05,0),(r*.05,r*.05),(0,r*.055)],10,gilt).x(R(90,'x')); o+=hub
    if nodes: return o.part(),hh,mh
    return o.part()+hh.x(R(-(hour%12+minute/60)*30,'z'))+mh.x(R(-minute*6,'z'))
def gibbs(w,h,m,kind='round',proj=.12,aw=.32,blocks=4,x=0,y=0,z=0,rise=None):
    """Gibbs surround: architrave broken by square blocks, stepped voussoirs and keystone; opening w x h"""
    o=Bag(); A=arch_pts(w,h,kind,7,x,y,rise); o+=around(list(A[1:])+[A[0]],archi_prof(aw,proj),m,z,caps=True); sp=h-(w/2 if kind=='round' else (rise or w*.12))
    if CL.lod(): return o.part()
    bh=sp/(2*blocks-1)
    for s in (-1,1):
        for i in range(blocks): o+=slab(aw+.10,bh*.96,proj+.07,m,x+s*(w/2+aw/2+.03),y+2*i*bh,z)
    if kind=='round': cy=y+sp; r0,r1=w/2,w/2+aw+.12; angs=[0,-1,1,-2,2]; st=30
    else: rs=rise or w*.12; Rr=(w*w/4+rs*rs)/(2*rs); cy=y+h-Rr; r0,r1=Rr,Rr+aw+.12; st=np.degrees(np.arcsin(w/2/Rr))*2/5; angs=[0,-1,1,-2,2]
    for i in angs:
        a=np.radians(90+i*st); da=np.radians(st*.25 if kind=='round' else st*.42); R1=r1+(.14 if i==0 else 0); R0=r0-(.02 if i else .05); P=[(x+R0*np.cos(a-da),cy+R0*np.sin(a-da)),(x+R1*np.cos(a-da),cy+R1*np.sin(a-da)),(x+R1*np.cos(a+da),cy+R1*np.sin(a+da)),(x+R0*np.cos(a+da),cy+R0*np.sin(a+da))]; o+=panel(P,proj+(.13 if i==0 else .07),m).at(z=z)
    return o.part()
def louvres(w,h,m,kind='round',n=9,z=0.,dark='win_dark'):
    o=Bag(); A=arch_pts(w,h,kind,7); o+=flat(A,(),dark,z-.30); 
    for i in range(n if CL.lod()==0 else 0):
        y=h*(i+.35)/n; hw=w/2 if y<h-w/2 or kind!='round' else np.sqrt(max(0,(w/2)**2-(y-(h-w/2))**2)); 
        if hw>.08: o+=quad((-hw,y-.10,z-.02),(hw,y-.10,z-.02),(hw,y+h/n*.72,z-.26),(-hw,y+h/n*.72,z-.26),m)
    return o.part()
def royal_arms(w,m,gilt='gold_leaf'):
    """relief group for a pediment: oval shield, crown, two rampant supporters; width w, base y=0, facing +Z"""
    o=Bag(); r=w*.13; a=np.linspace(0,2*np.pi,17)[:-1]
    if CL.lod(): return panel([(-r*2.2,0),(r*2.2,0),(r*1.2,2.2*r),(0,2.9*r),(-r*1.2,2.2*r)],r*.35,m)
    o+=panel(np.column_stack([r*.85*np.cos(a),r*1.05+r*np.sin(a)]),r*.35,m,bev=r*.12); o+=around(np.column_stack([r*.62*np.cos(a),r*1.05+r*.76*np.sin(a)]),[(0,r*.30),(0,r*.42),(r*.16,r*.42),(r*.16,r*.30)],gilt,closed=True); o+=slab(r*.08,r*1.4,r*.02,gilt,0,r*.35,r*.35,sides=''); o+=slab(r*1.15,r*.08,r*.02,gilt,0,r*1.0,r*.35,sides='')
    o+=crown(r*1.15,gilt,r*.2).at(0,r*2.05,r*.1)
    for s in (-1,1):
        f=lambda P:[(s*p[0]*r,p[1]*r,p[2]*r) for p in P]; n=6
        o+=tube(f([(2.0,.25,.25),(1.75,.9,.32),(1.35,1.5,.35),(1.15,1.85,.35)]),np.array([.30,.27,.30,.20])*r,n+1,m); o+=sphere(.24*r,8,m,sy=1.1).at(s*1.12*r,2.12*r,.40*r); o+=tube(f([(1.12,2.1,.4),(.90,2.02,.5)]),np.array([.16,.09])*r,n,m)
        o+=tube(f([(1.35,1.45,.4),(1.05,1.55,.5),(.85,1.35,.5)]),np.array([.13,.09,.09])*r,5,m); o+=tube(f([(1.45,1.2,.4),(1.12,1.1,.5),(.88,.95,.5)]),np.array([.13,.09,.09])*r,5,m); o+=tube(f([(1.95,.35,.3),(1.55,.35,.45),(1.35,.0,.4)]),np.array([.20,.13,.10])*r,5,m); o+=tube(f([(2.1,.35,.2),(2.35,.15,.3),(2.2,.0,.3)]),np.array([.20,.13,.10])*r,5,m); t=np.linspace(0,1,8); o+=tube(f([(2.15+.75*q,.4+1.2*np.sin(q*3.1)*q**.5,.2) for q in t]),.05*r,5,m)
    return o.part()
