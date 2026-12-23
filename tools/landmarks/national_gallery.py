"""National Gallery, main (south) front. Plan offsets from OSM building + building parts, mirrored about the portico axis."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'lib'))
from pipe import *; from classical import *
P='tri_portland'; LD='tri_lead'; mat('tri_portland_clean',(.64,.595,.505),.8); mat('win_blind',(.13,.125,.115),.22); mat('glass_roof',(.05,.06,.07),.15); mat('tri_paving',(.36,.35,.33),.75)
F0,FC,YE,YP=3.2,13.2,15.35,16.7      # podium floor, column top, entablature top, parapet top
def bay(cx,w,z,upper=True,lit=0,ground=True):
    """returns rustic hole + upper opening"""
    return (cx-.62,cx+.62,.8,2.4)
def facade(x0,x1,z,n,o,rng,pil=False,door=None):
    s=(x1-x0)/n; cs=[x0+s*(i+.5) for i in range(n)]; h=[(c-.62,c+.62,.8,2.4) for c in cs]; r,H=rustic_wall(x0,x1,.35,F0,.40,P,h,z,depth=.30); o+=r
    for c,(a,b,e,f) in zip(cs,H): o+=sash(1.24,f-e,'paint_white','emit_window' if rng.random()<.35 else 'win_dark',2,2,fr=.05).at(c,e,z-.22)
    ow,oh,oy=1.62,3.7,5.55; ops=[arch_pts(ow,oh,'rect',x=c,y=oy) for c in cs]; o+=wall(x0,x1,F0,FC,ops,P,z,.32)
    for c in cs:
        o+=sash(ow,oh,'paint_white','win_blind' if rng.random()<.6 else 'win_dark',3,4,fr=.07).at(c,oy,z-.24); o+=around([(c+ow/2,oy),(c+ow/2,oy+oh),(c-ow/2,oy+oh),(c-ow/2,oy)],archi_prof(.30,.10),P,z,caps=True); o+=hood(ow+.9,P,.50,.36,'flat',oy+oh+.42).at(c,0,z)
        o+=slab(ow+.62,.42,.05,P,c,oy+oh,z,sides='LR') if False else Part(); o+=slab(ow+.75,.16,.20,P,c,oy-.16,z); 
        o+=around([(c+ow/2+.15,oy-1.25),(c+ow/2+.15,oy-.32),(c-ow/2-.15,oy-.32),(c-ow/2-.15,oy-1.25)],mould(('l',0,.05),('l',.10,0),('l',0,-.05)),P,z,closed=True)
        # sunk panel above
        o+=around([(c+ow/2+.1,11.0),(c+ow/2+.1,12.2),(c-ow/2-.1,12.2),(c-ow/2-.1,11.0)],mould(('l',0,.045),('l',.09,0),('l',0,-.045)),P,z,closed=True)
    if pil:
        for x in [x0+.55+i*(x1-x0-1.1)/n for i in range(n+1)]: o+=pilaster('corinthian',.98,FC-F0-.35,P,.20).at(x,F0+.35,z)
def cupola(m):
    o=Bag(); o+=prism(ngon(8,2.35),YE,YE+1.7,P,.03); o+=sweep(cornice_prof(.30,.22)+[0,YE+1.45],plan(ngon(8,2.35)),P,closed=True); y=YE+1.7; Rr=1.75; a=ngon(8,Rr); e=a
    pl=plan(a)
    for i in range(8):
        p,q=pl[i],pl[(i+1)%8]; w=np.linalg.norm(q-p); t=(q-p)/w; nn=np.array([-t[1],t[0]]); M=frame(((p+q)[0]/2,y,(p+q)[1]/2),(t[0],0,t[1]),(0,1,0),(nn[0],0,nn[1])); hh=arch_pts(.72,2.0,'round',5,0,.35); W=wall(-w/2,w/2,0,3.0,[hh],P,0,.18); W=W+flat(hh,(),'win_dark',-.18)+around(list(hh[1:])+[hh[0]],archi_prof(.14,.05),P,0); o+=W.x(M)
        o+=pilaster('tuscan',.26,3.0,P,.10).x(frame((p[0]*1.0,y,p[1]*1.0),(np.cos(np.arctan2(p[0],p[1])),0,-np.sin(np.arctan2(p[0],p[1]))),(0,1,0),(p[0]/np.linalg.norm(p),0,p[1]/np.linalg.norm(p))))
    o+=sweep(cornice_prof(.42,.30)+[0,y+3.0],pl,P,closed=True); o+=cap(pl,y+3.0,P,down=False); y2=y+3.42; a=np.linspace(0,np.pi/2,9); o+=lathe(np.column_stack([1.78*np.cos(a),y2+1.75*np.sin(a)]),16,LD); 
    for k in range(8): t=np.linspace(0,np.pi/2*.94,6); o+=tube(np.column_stack([0*t,y2+1.78*np.sin(t),1.80*np.cos(t)]),.045,4,LD,caps=False).x(R(45*k+22.5))
    o+=lathe(np.array([(.30,-.12),(.34,.0),(.22,.08),(.20,.35),(.28,.42),(.10,.55),(.16,.75),(.05,.95),(.02,1.5),(0,1.55)])+[0,y2+1.75],10,LD); return o.part()
def build(m):
    set_det(2)
    rng=np.random.default_rng(5); h=Bag(); L=lod()
    zs=[(10.35,16.6,-3.9,2),(16.6,25.6,-6.35,3),(38.0,47.0,-6.35,3),(47.0,56.4,-4.6,3),(56.4,70.7,-9.9,5)]
    for a,b,z,n in zs: facade(a,b,z,n,h,rng,pil=(a==47.0))
    # returns between planes
    def ret(x,z0,z1,o):   # wall facing +X at x from z0(front) back to z1
        w=z0-z1; r,_=rustic_wall(-w/2,w/2,.35,F0,.40,P); q=r+quad((-w/2,F0,0),(w/2,F0,0),(w/2,FC,0),(-w/2,FC,0),P); o+=q.x(frame((x,0,(z0+z1)/2),(0,0,-1),(0,1,0),(1,0,0)))
    def retl(x,z0,z1,o): b=Bag(); ret(-x,z0,z1,b); o+=b.part().mirx()
    ret(16.6,-3.9,-6.35,h); retl(25.6,-3.1,-6.35,h); ret(38.0,-3.1,-6.35,h); retl(47.0,-4.6,-6.35,h); ret(56.4,-4.6,-9.9,h); ret(70.7,-9.9,-26.4,h)
    # secondary pavilions: podium with central passage, four free columns
    x0,x1,zf=25.6,38.0,-3.1; c=31.8; r,_=rustic_wall(x0,x1,.35,F0,.40,P,[(c-1.75,c+1.75,.35,2.75)],zf,depth=2.6); h+=r; h+=quad((c-1.75,.0,zf-2.6),(c+1.75,.0,zf-2.6),(c+1.75,2.75,zf-2.6),(c-1.75,2.75,zf-2.6),'win_dark'); 
    h+=sash(3.5,2.4,'metal_dark','emit_window',5,2,fr=.09).at(c,.35,zf-2.3); h+=cap(rectp(x1-x0,3.3,c,zf-1.65),F0,P); h+=sweep([(0,0),(0,.35),(-.06,.38)],[(x0,zf+.08),(c-1.75,zf+.08)],P); h+=sweep([(0,0),(0,.35),(-.06,.38)],[(c+1.75,zf+.08),(x1,zf+.08)],P)
    zb=-6.0; ops=[arch_pts(2.2,5.2,'round',7,c,F0+.3)]+[arch_pts(1.0,2.6,'round',5,c+s*4.05,F0+1.6) for s in (-1,1)]; h+=wall(x0,x1,F0,FC,ops,P,zb,.4); h+=sash(2.2,5.2,'paint_white','emit_window',4,5,kind='round').at(c,F0+.3,zb-.3); h+=around(list(ops[0][1:])+[ops[0][0]],archi_prof(.32,.10),P,zb); 
    for s in (-1,1): h+=flat(ops[1 if s<0 else 2],(),P,zb-.4); h+=around(list(ops[1 if s<0 else 2][1:])+[ops[1 if s<0 else 2][0]],archi_prof(.18,.07),P,zb)
    col=column('corinthian',1.0,FC-F0,P,24,3,rows=2,capq=.7)
    for d in (-5.4,-2.75,2.75,5.4): h+=col.at(c+d,F0,zf-.80)
    for s,xx in ((1,x0),(-1,x1)): h+=quad((xx,F0,zf-3.2 if s>0 else zf-.3),(xx,F0,zf-.3 if s>0 else zf-3.2),(xx,FC,zf-.3 if s>0 else zf-3.2),(xx,FC,zf-3.2 if s>0 else zf-.3),P) if False else Part()
    h+=cap(rectp(x1-x0,3.0,c,zf-1.5),FC,P,down=True); 
    for i in range(3): h+=balustrade((c+[-4.6,-2.0,3.4][i],zf-.55),(c+[-3.5,2.0,4.6][i],zf-.55),.95,P,F0,ped=False,space=.33)
    # plinth course and string course along the wing outline
    out=[(10.35,-3.9),(16.6,-3.9),(16.6,-6.35),(25.6,-6.35),(25.6,-3.1),(38.0,-3.1),(38.0,-6.35),(47.0,-6.35),(47.0,-4.6),(56.4,-4.6),(56.4,-9.9),(70.7,-9.9),(70.7,-26.4)]
    h+=sweep([(.08,0),(.08,.30),(0,.36)],[q for q in out[:4]],P); h+=sweep([(.08,0),(.08,.30),(0,.36)],out[6:],P)
    h+=sweep(mould(('cy',.09,.09),('l',.02,0),('l',0,.13),('l',-.03,.03),('l',0,.03),('l',-.08,.05))+[0,F0-.05],out,P); h+=entablature(out,FC,YE-FC,P,caps=True)
    # parapet: balustrades with solid pedestals
    h+=sweep([(-.12,YE-.02),(-.12,YE+.18),(-.5,YE+.18)],out,P)
    pin=np.array(out); segs=[(0,1,2),(2,3,3),(4,5,4),(6,7,3),(8,9,3),(10,11,5)]
    for a,b,k in segs:
        A,B=pin[a],pin[b]; h+=balustrade((A[0]+.42,A[1]-.36),(B[0]-.42,B[1]-.36),YP-YE-.12,P,YE+.12,space=.40,every=(B[0]-A[0])/k)
    for a,b in ((4,3),(8,7),(9,10),(11,12)):
        A,B=pin[a],pin[b]; s=1 if a in(1,5,9,11) else -1; x=A[0]-.36*s; h+=balustrade((x,A[1]-.75),(x,B[1]-.1),YP-YE-.12,P,YE+.12,space=.55 if a==11 else .42,every=4.2 if a==11 else 3.2)
    h+=cupola(m).at(51.7,0,-9.4)
    # roofs behind the parapet
    h+=cap([(10.35,-4.2),(16.3,-4.2),(16.3,-6.7),(25.9,-6.7),(25.9,-3.4),(37.7,-3.4),(37.7,-6.7),(47.3,-6.7),(47.3,-4.9),(56.1,-4.9),(56.1,-10.2),(70.4,-10.2),(70.4,-26.4),(10.35,-26.4)],YE+.02,LD,wt=.4)
    for a,b,z0,z1 in ((18,45,-11,-22),(58,69,-14,-24)):
        rg=(z0+z1)/2; q=[(a,YE,z0),(b,YE,z0),(b-3,YE+3.0,rg),(a+3,YE+3.0,rg)]; h+=quad(*q,'glass_roof',.4); h+=quad((b,YE,z1),(a,YE,z1),(a+3,YE+3,rg),(b-3,YE+3,rg),'glass_roof',.4); h+=grid(np.array([[(b,YE,z0),(b,YE,z1)],[(b-3,YE+3,rg),(b-3,YE+3,rg)]],float),'glass_roof'); h+=grid(np.array([[(a,YE,z1),(a,YE,z0)],[(a+3,YE+3,rg),(a+3,YE+3,rg)]],float),'glass_roof')
        for k in range(1,int((b-a)/3)): 
            x=a+3*k; 
            if a+3<=x<=b-3: h+=bar((x,YE+.02,z0),(x,YE+3.02,rg),.10,.08,LD,wt=.4)
    if True: h+=cap([(0,-3.7),(10.4,-3.7),(10.4,-26.4),(0,-26.4)],YE+.015,LD,wt=.4)
    # stairs to the portico, parallel to the front, behind a parapet
    n=18; fl=flight(5.0,n,F0/n,.32,P).x(R(-90)).x(T(0,0,0)); sx=10.55+n*.32; h+=fl.x(np.diag([1,1,1,1.])).at(0,0,0).x(T(sx,0,0)) if False else flight(5.0,n,F0/n,.32,P).x(R(90)).x(T(sx,0,.10))
    zw=4.2; h+=prism([(10.35,2.6),(10.35,zw),(17.3,zw),(17.3,2.6)],0,.35,P,.02); r,_=rustic_wall(10.35,17.2,.35,F0,.40,P,z=zw-.04); h+=r; h+=quad((17.2,.35,zw-.04),(17.2,.35,2.64),(17.2,F0,2.64),(17.2,F0,zw-.04),P); h+=quad((17.2,.0,2.64),(10.35,0,2.64),(10.35,F0,2.64),(17.2,F0,2.64),P); h+=cap(rectp(6.85,1.56,13.77,3.38),F0,P)
    h+=sweep(mould(('l',.07,0),('l',0,.14),('l',-.07,.04))+[0,F0-.12],[(10.35,zw-.04),(17.2,zw-.04),(17.2,2.64)],P); h+=balustrade((10.6,3.4),(16.9,3.4),1.05,P,F0+.05,space=.34,every=3.1); h+=prism(rectp(.9,.9,16.8,3.4),F0+.05,F0+1.2,P,.03)
    for s in (0,1): h+=Part()
    H=h.part(); m.add(H); m.add(H.mirx())
    # ---- central portico
    o=Bag(); W=10.35; r,_=rustic_wall(-W,W,.35,F0,.40,P,[(-1.3,1.3,.35,2.75)]+[(x-.6,x+.6,.8,2.4) for x in (-8.1,-5.4,5.4,8.1)],4.2,depth=.4); o+=r; o+=sweep([(.08,0),(.08,.30),(0,.36)],[(-W,4.2),(-1.5,4.2)],P); o+=sweep([(.08,0),(.08,.30),(0,.36)],[(1.5,4.2),(W,4.2)],P)
    for x in (-8.1,-5.4,5.4,8.1): o+=sash(1.2,1.6,'paint_white','emit_window',2,2).at(x,.8,3.9)
    o+=sash(2.6,2.4,'metal_dark','emit_window',4,2,fr=.08).at(0,.35,3.85); o+=sweep(mould(('l',.10,0),('l',0,.16),('l',-.05,.05),('l',-.25,.0))+[0,F0-.16],[(-W,4.2),(W,4.2)],P); o+=cap(rectp(2*W,8.3,0,.05),F0+.05,'tri_paving')
    o+=prism(rectp(2*W-.35,.9,0,3.65),F0+.05,F0+.16,P,.01)
    cx=[1.355+2.71*i for i in range(4)]; col=column('corinthian',1.0,FC-F0-.16,P,24,3,rows=2,capq=.5)
    for x in cx:
        for s in (-1,1): o+=col.at(s*x,F0+.16,3.62)
    for s in (-1,1):
        o+=col.at(s*cx[3],F0+.16,.45); o+=pilaster('corinthian',1.0,FC-F0-.16,P,.22).at(s*cx[3],F0+.16,-3.9); o+=pilaster('corinthian',1.0,FC-F0-.16,P,.22).at(s*cx[2]*.98,F0+.16,-3.9)
    for i in range(7): x=(i-3)*2.71; o+=balustrade((x-.80,3.75),(x+.80,3.75),.95,P,F0+.16,ped=False,space=.32,thick=.26)
    # rear wall of the portico with doors
    ops=[arch_pts(2.4,5.6,'rect',x=0,y=F0+.05)]+[arch_pts(1.7,4.2,'rect',x=s*4.1,y=F0+.05) for s in (-1,1)]+[arch_pts(1.5,1.9,'rect',x=x,y=10.1) for x in (-4.1,0,4.1)]; o+=wall(-W,W,F0,FC,ops,P,-3.9,.45); o+=quad((-W,FC,-3.9),(W,FC,-3.9),(W,YE-.6,-3.9),(-W,YE-.6,-3.9),P)
    for q,(w,hh,x,y) in enumerate([(2.4,5.6,0,F0+.05),(1.7,4.2,-4.1,F0+.05),(1.7,4.2,4.1,F0+.05),(1.5,1.9,-4.1,10.1),(1.5,1.9,0,10.1),(1.5,1.9,4.1,10.1)]):
        o+=sash(w,hh,'tri_wood' if q<3 else 'paint_white','emit_window',2 if q<3 else 3,4 if q<3 else 2,fr=.12).at(x,y,-4.2); o+=around([(x+w/2,y),(x+w/2,y+hh),(x-w/2,y+hh),(x-w/2,y)],archi_prof(.34,.12),P,-3.9,caps=True); 
        if q<3: o+=hood(w+1.,P,.5,.4,'tri' if q==0 else 'flat',y+hh+.45).at(x,0,-3.9)
    pth=[(-W+.35,-3.9),(-W+.35,4.12),(W-.35,4.12),(W-.35,-3.9)]; o+=entablature(pth,FC,YE-FC,P,mod=True,mx=6); ip=[(-W+1.35,-3.9),(-W+1.35,3.12),(W-1.35,3.12),(W-1.35,-3.9)][::-1]; o+=sweep([(0,FC),(0,YE-.6)],ip,P); o+=cap([(-W+.35,4.12),(W-.35,4.12),(W-.35,3.12),(-W+.35,3.12)],FC,P,down=True)
    for s in (-1,1): o+=cap(rectp(1.,7.02,s*(W-.85),-.39),FC,P,down=True)
    o+=cap(rectp(2*W-2.7,7.02,0,-.39),YE-.6,P,down=True)
    for i in range(1,7): x=(i-3.5)*2.71; o+=box(.45,.5,7.0,P,x,YE-1.1,-.39,bottom=True)
    cc=.42*(YE-FC); o+=pediment(2*W-.7,YE,2.55,cc,.92*cc,P,4.12,depth=.55); o+=gable_roof(2*W-.2,YE-.05,2.95,-11.5,4.3,LD); o+=flat([(-W+.1,YE-.05),(W-.1,YE-.05),(0,YE+2.9)][::1],(),P,-11.5).flip()
    # wall above, attic behind and dome
    o+=prism(rectp(12.4,11.4,0,-6.4),YE,YE+3.1,P,.04); o+=sweep(cornice_prof(.45,.32)+[0,YE+2.75],plan(rectp(12.4,11.4,0,-6.4)),P,closed=True); y=YE+3.1; D=Bag()
    n=16; Rr=4.75; D+=lathe([(Rr+.25,0),(Rr+.25,.5),(Rr,.6),(Rr,3.3)],32,P); 
    for k in range(n):
        D+=pilaster('tuscan',.42,2.7,P,.12).at(0,.6,Rr-.03).x(R(360/n*(k+.5))); wq=arch_pts(.85,1.7,'round',5,0,1.0); D+=flat(wq,(),'win_dark',Rr+.03).x(R(360/n*k)); D+=around(list(wq[1:])+[wq[0]],archi_prof(.16,.08),P,Rr-.02).x(R(360/n*k))
    D+=lathe(cornice_prof(.55,.42)+[Rr,3.3],32,P); a=np.linspace(0,np.pi/2*.93,12); D+=lathe(np.column_stack([(Rr+.12)*np.cos(a),3.85+3.55*np.sin(a)]),32,LD)
    for k in range(16): t=np.linspace(0,np.pi/2*.92,8); D+=tube(np.column_stack([0*t,3.87+3.57*np.sin(t),(Rr+.14)*np.cos(t)]),.06,4,LD,caps=False).x(R(22.5*k))
    D+=lathe(np.array([(.75,-.1),(.80,.1),(.62,.18),(.60,1.25),(.78,1.33),(.80,1.45),(.62,1.6),(.40,1.95),(.12,2.15),(.16,2.35),(.05,2.5),(.03,3.2),(0,3.25)])+[0,7.35],16,LD)
    for k in range(8): D+=flat(arch_pts(.26,.85,'round',3,0,.25),(),'emit_window',.615).x(R(45*k)).at(y=7.35)
    o+=D.at(0,y,-6.4); m.add(o.part())
    # remainder of the block behind (from the footprint), plain ashlar with cornice and roof-lights
    bk=[(-70.7,-26.4),(70.7,-26.4),(66.0,-27),(63.0,-58),(46,-108),(-38,-108),(-38,-92),(-68,-92)]; bk=[(-70.7,-26.4),(-70.7,-60),(-68,-92),(-38,-92),(-38,-108),(40,-108),(60,-60),(63,-27),(70.7,-26.4)][::-1]
    b=Bag(); pl=plan(bk); b+=sweep([(0,0),(0,FC)],pl,P,closed=True,wt=.45); b+=sweep(cornice_prof(1.1,.8)+[0,FC],pl,P,closed=True,wt=.5); b+=sweep([(0,FC+1.1),(0,YE+.7),(-.5,YE+.7)],pl,P,closed=True,wt=.45); b+=cap(pl,YE,LD,wt=.25)
    for z0 in (-36,-56,-76):
        for a in (-60,-20,20):
            c_=a+18; d_=9; q=[(a,YE,z0),(a+33,YE,z0),(a+28,YE+3.4,z0-d_/1),(a+5,YE+3.4,z0-d_)]
            if a==20 and z0==-76: continue
            b+=quad(*q,'glass_roof',.3); b+=quad((a+33,YE,z0-2*d_),(a,YE,z0-2*d_),(a+5,YE+3.4,z0-d_),(a+28,YE+3.4,z0-d_),'glass_roof',.3)
            for xx,s in ((a,-1),(a+33,1)): t=[(xx,YE,z0),(xx,YE,z0-2*d_)][::s]; b+=grid(np.array([t,[(xx-s*5,YE+3.4,z0-d_)]*2],float),'glass_roof',wt=.3)
    for i in range(len(pl)):
        A,B=pl[i],pl[(i+1)%len(pl)]; Lg=np.linalg.norm(B-A); t=(B-A)/Lg; nn=np.array([-t[1],t[0]])
        if A[1]>-27 and B[1]>-27: continue
        for k in range(int(Lg//6.5)):
            c_=A+t*(6.5*(k+.5)+(Lg%6.5)/2); M=frame((c_[0],0,c_[1]),(t[0],0,t[1]),(0,1,0),(nn[0],0,nn[1])); w_=arch_pts(1.7,2.6,'rect',y=1.2); b+=(flat(w_,(),'emit_window_dim' if (k*7+i)%5==0 else 'win_dark',.02)+around([(.85,1.2),(.85,3.8),(-.85,3.8),(-.85,1.2)],[(0,.02),(0,.10),(.22,.10),(.22,0)],P,0)+around([(1.6,5.6),(1.6,11.6),(-1.6,11.6),(-1.6,5.6)],[(0,0),(0,.08),(.16,.08),(.16,0)],P,0,closed=True)).x(M)
    m.add(b.part())
    # north terrace balustrade of the square (separate node, at grade because the world is flat)
    t=Bag()
    for s in (-1,1):
        t+=prism(rectp(26.0,.62,s*(13.4+13.0),27.9),0,.35,'tri_granite',.02); t+=balustrade((s*(13.4 if s>0 else 39.4),27.9),(s*(39.4 if s>0 else 13.4),27.9),.95,'tri_granite',.35,space=.42,every=3.25,thick=.36); t+=prism(rectp(1.25,1.25,s*13.0,27.9),0,1.55,'tri_granite',.03); t+=lathe([(.45,0),(.48,.08),(.30,.2),(.42,.55),(.52,.72),(.50,.80),(.0,.92)],14,'tri_granite').at(s*13.0,1.55,27.9)
    m.add(t.part(),'terrace')
    # floodlights: ground uplighters along the wings, stronger wash in the portico, dome rim
    for s in (-1,1):
        for x,z,k in ((13.4,-.9,.8),(18.6,-3.4,.8),(23.4,-3.4,.8),(40.2,-3.4,.8),(44.8,-3.4,.8),(49.4,-1.2,.85),(54.2,-1.2,.85),(60,-6.6,.6),(66.5,-6.6,.6)): m.flood((s*x,.3,z),(s*x,9,z-3),k,2700,110,.9,.2)
        for x in (28,31.8,35.6): m.flood((s*x,.3,1.6),(s*x,9.5,-3.3),.85,2700,80,.9,.2)
        for x in (27.6,31.8,36.): m.point((s*x,12.2,-4.6),220,K[2700],.25); m.point((s*x,F0+.4,-5.1),160,K[2700],.2)
        m.flood((s*46.5,YE+.3,-7.2),(s*51.7,20,-9.4),1.1,3000,70); m.flood((s*56.0,YE+.3,-6.),(s*51.7,20,-9.4),.9,3000,70)
        m.flood((s*7.,18.6,3.0),(s*1.5,22.4,-5),.7,3000,70); m.flood((s*8.6,YE+3.2,-7),(s*3,22.6,-6.4),.8,3000,80)
        for x in (4,12): m.flood((s*x,6.5,30),(s*x*.75,11,4),.62,3000,55)
    for i in range(7): x=(i-3)*2.71; m.point((x,F0+.6,-1.8),260,K[2700],.2); m.point((x,12.0,-.6),150,K[2700],.3)
    for x in (-5,0,5): m.flood((x,YE-.0,8.5) if False else (x*1.8,.3,8.6),(x*1.4,10,4),.55,2700,95,.9,.2)
if __name__=='__main__':
    th=np.radians(15.1); u=np.array([np.cos(th),-np.sin(th)]); w=np.array([442.6,160.0])+1.47*u
    run('national_gallery',build,[((-6,1.7,58),(0,9,0),92),((13,1.7,24),(3,9,2),70),((40,1.7,12),(34,8,-4),70),((-16,1.7,15),(-51,9,-6),70),((0,60,75),(0,8,-25),70)],world=(w[0],0,w[1]),yaw=15.1,light=(2048,1024),
     meta=dict(title='The National Gallery',collision=[dict(poly=[[-17.3,-3.9],[-17.3,4.3],[17.3,4.3],[17.3,-3.9],[16.7,-6.4],[25.5,-6.4],[25.5,-3.0],[38.1,-3.0],[38.1,-6.4],[46.9,-6.4],[46.9,-4.5],[56.5,-4.5],[56.5,-9.8],[70.8,-9.8],[70.8,-26.4],[63,-27],[60,-60],[40,-108],[-38,-108],[-38,-92],[-68,-92],[-70.8,-26.4],[-70.8,-9.8],[-56.5,-9.8],[-56.5,-4.5],[-46.9,-4.5],[-46.9,-6.4],[-38.1,-6.4],[-38.1,-3.0],[-25.5,-3.0],[-25.5,-6.4],[-16.7,-6.4]],height=16),dict(node='terrace',poly=[[13,27.5],[39.5,27.5],[39.5,28.3],[13,28.3]],height=1.3),dict(node='terrace',poly=[[-13,27.5],[-39.5,27.5],[-39.5,28.3],[-13,28.3]],height=1.3)],
      note="'terrace' is the balustrade along the north terrace of the square, at grade; hide the node if the ground there differs.",viewpoints=[dict(pos=[-6,1.7,58],look=[0,9,0]),dict(pos=[13,1.7,24],look=[3,9,2])]))
