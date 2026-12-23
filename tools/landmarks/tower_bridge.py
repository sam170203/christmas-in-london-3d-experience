"""Tower Bridge. +X runs along the deck to the south bank, +Z faces upstream (west). Origin: centre of the deck at road level. Built as one half, turned by 180 degrees."""
import sys; sys.path.insert(0,'lib')
from pipe import *; from core import *; from classical import *; from gothic import *; from ornament import *; import classical, core
mat('tri_granite_tb',(.40,.375,.335),.8); mat('tri_portland_tb',(.62,.575,.49),.8); mat('tri_slate_tb',(.095,.105,.125),.55); mat('tri_granite_pier',(.27,.262,.25),.72)
mat('paint_tb_blue',(.085,.30,.50),.38); mat('paint_tb_white',(.72,.75,.76),.4); mat('paint_tb_lace',(.62,.68,.72),.42,double=True); mat('paint_tb_red',(.42,.02,.025),.4); mat('metal_crest',(.55,.38,.14),.4,.8,double=True)
mat('tri_asphalt_deck',(.045,.045,.05),.55); mat('tri_paving_deck',(.23,.22,.21),.75); mat('emit_walkway',emit=(.72,.86,1.),strength=.8); mat('emit_lamp',emit=(1,.74,.42),strength=9.); mat('emit_window',emit=(1,.60,.26),strength=1.15); mat('emit_window_dim',emit=(1,.55,.22),strength=.22)
G,P,SL,PR='tri_granite_tb','tri_portland_tb','tri_slate_tb','tri_granite_pier'; B,W,LA,RD,GO='paint_tb_blue','paint_tb_white','paint_tb_lace','paint_tb_red','gold_leaf'
E1,E2,DK='emit_window','emit_window_dim','win_dark'
XP=41.2; HX,HZ=5.2,9.8; TR=1.35; ZC=9.9; XA=138.3       # pier/tower centre; tower half sizes; turret; chain plane; abutment tower centre
def put(o,dst,xy,holes):
    """window (outline, part) at (x,y) of a face"""
    h,p=o; dst+=p.at(xy[0],xy[1],0); holes+=[np.asarray(q)+np.array(xy) for q in h]
def face_road(inner):
    """tower side seen along the road; wall plane z=0; clear roadway 13.4"""
    o=Bag(); H=[]; a=HZ-.9; g=lambda k:(E1,DK,E2,DK,E2,DK)[k%6]
    arch=[tudor(13.4+2*e,9.4+e,5.0+.3*e) for e in (0.,.32,.64,.96)]       # innermost .. outermost
    for x,n,k in ((0,4,0),(-5.6,2,1),(5.6,2,3)): put(gwin(3.8 if n==4 else 1.9,5.0,n,(.50,),P,g(k)),o,(x,13.2),H)
    for x,n,k in ((0,4,4),(-5.6,2,2),(5.6,2,0)): put(gwin(3.8 if n==4 else 1.9,4.5,n,(.50,),P,g(k)),o,(x,21.7),H)
    put(gwin(3.8,6.3,4,(.42,),P,E1 if inner else E2,kind='got'),o,(0,29.5),H)
    if not inner:
        for s in (-1,1): put(gwin(1.8,4.0,2,(.5,),P,DK if s>0 else E1),o,(s*5.7,30.6),H)
    ho=arch[3]; outer=np.array([(-a,0),(ho[0][0],0)]+[tuple(q) for q in ho[2:][::-1]]+[(ho[1][0],0),(a,0),(a,37.6),(-a,37.6)]); o+=flat(outer,H,G,0)
    for i in (3,2,1):       # orders of the arch
        z=-(3-i)*.36; A_,C_=arch[i],arch[i-1]; ring=np.array([tuple(A_[1])]+[tuple(q) for q in A_[2:]]+[tuple(A_[0])]+[tuple(C_[0])]+[tuple(q) for q in C_[2:][::-1]]+[tuple(C_[1])])
        o+=reveal(A_,.36,P,z,skip_bottom=True); o+=flat(ring,(),P,z-.36)
        if not lod(): o+=around([tuple(q) for q in C_[1:]]+[tuple(C_[0])],[(-.0,0),(0,.02),(.05,.10),(.13,.10),(.18,.02),(.18,0)],P,z-.36)
    o+=reveal(arch[0],.6,P,-1.08,skip_bottom=True)
    if not lod(): o+=around([(q[0],q[1]) for q in ho[2:]],[(.04,0),(.04,.20),(.20,.20),(.30,.06),(.30,0)],P,0,caps=True)
    # spandrel shields and panels, quatrefoil bands, blind lancets between the windows
    for s in (-1,1):
        o+=pierce(rect(s*7.0-.75,8.6,s*7.0+.75,10.2),[quatre(.58,s*7.0,9.4)],P,.06,.12,G); o+=panel([(s*7.-.22,9.7),(s*7.-.22,9.25),(s*7.,9.0),(s*7.+.22,9.25),(s*7.+.22,9.7)][::-1] if False else np.array([(-.22,.28),(-.22,-.12),(0,-.40),(.22,-.12),(.22,.28)])+[s*7.,9.42],.10,RD if s>0 else B).at(z=-.02)
        for y0,y1 in ((12.9,18.7),(21.4,26.7)): o+=blind(s*3.25-.72,s*3.25+.72,y0,y1,P,2,z=.05); o+=blind(s*7.8-.6,s*7.8+.6,y0,y1,P,1,z=.05)
        o+=blind(s*2.75-.5,s*2.75+.5,29.6,35.4,P,1,z=.05)
    o+=quatband(-a,a,11.45,12.6,P); o+=quatband(-a,a,20.0,21.1,P); o+=quatband(-a,a,28.0,28.9,P)
    for y in (11.05,12.55,19.4,27.4): o+=sweep(np.array(ST)*[1.15,1.1]+[0,y],[(-a,0),(a,0)],P)
    # balcony on corbels under the great window
    if inner or 1:
        for x in np.linspace(-2.5,2.5,6): o+=panel([(-.9,0),(0,0),(0,-.95),(-.25,-.85),(-.55,-.45),(-.9,-.22)],.26,P,back=True).x(R(90)).at(x-.13,12.55,0) if not lod() else Part()
        o+=box(5.8,.22,1.,P,0,12.55,.5,.03,bottom=True); o+=pierce(rect(-2.9,12.77,2.9,13.6),[quatre(.30,-2.9+.58*(i+.5),13.18,3) for i in range(10)],P,1.0,.10,G)
        o+=slab(5.8,.10,.16,P,0,13.6,.90); 
        for s in (-1,1): o+=quad((s*2.9,12.77,1.0 if s>0 else 0),(s*2.9,12.77,0 if s>0 else 1.0),(s*2.9,13.7,0 if s>0 else 1.0),(s*2.9,13.7,1.0 if s>0 else 0),P)
        o+=quad((-2.9,12.79,.9),(2.9,12.79,.9),(2.9,12.79,0),(-2.9,12.79,0),P); o+=quad((2.9,12.77,.9),(-2.9,12.77,.9),(-2.9,13.6,.9),(2.9,13.6,.9),P)
    # cornice, battlements, central gable
    o+=corbels(a,37.0); w=6.0; put_=[]; q=Bag(); put(gwin(2.9,4.6,3,(.40,),P,E1,kind='got'),q,(0,39.0),put_)
    q+=flat([(-w/2,37.6),(w/2,37.6),(w/2,43.6),(0,48.6),(-w/2,43.6)],put_,G,0); q+=pierce([(-.55,45.2),(.55,45.2),(.55,46.1),(0,46.7),(-.55,46.1)],[quatre(.42,0,45.75,3)],P,.05,.12,DK); q+=sweep(np.array(ST)*[.8,.8]+[0,44.0],[(-w/2+.3,0),(w/2-.3,0)],P)
    q+=coping(w,43.6,48.6,P,.5,6,.20); q+=cross(1.9,GO).at(0,48.7,-.2)
    for s in (-1,1): q+=pinnacle(.95,6.6,3.6,P).at(s*(w/2+.30),37.9,-.15)
    o+=q.at(z=.12); D=4.6; o+=quad((w/2,37.6,.1),(w/2,37.6,-D),(w/2,43.6,-D),(w/2,43.6,.1),G); o+=quad((-w/2,37.6,-D),(-w/2,37.6,.1),(-w/2,43.6,.1),(-w/2,43.6,-D),G)
    o+=gable_roof(w,43.6,5.0,-D,.1,SL)
    for s in (-1,1): L=a-w/2-.75; o+=battle([(s*(w/2+.75) if s>0 else -a,.30),(a if s>0 else -(w/2+.75),.30)],37.95,P,h=1.35)
    return o.part()
def corbels(a,y):
    """machicolated cornice 1 m high, projecting .3"""
    o=Bag(); o+=sweep([(0,y-.2),(.05,y-.15),(.10,y),(.10,y+.45),(.30,y+.55),(.38,y+.75),(.38,y+.9),(.30,y+.96),(-.6,y+.96)],[(-a,0),(a,0)],P)
    if not lod():
        n=int(2*a/.8); s=2*a/n; c=panel([(0,0),(.26,0),(.26,.18),(0,.46)],.26,P,back=False)
        c=prism([(-.13,0),(.13,0),(.13,.26),(-.13,.26)],0,.30,P,bottom=True,top=False)
        for i in range(n): o+=c.at(-a+s*(i+.5),y+.22,.06)
    return o.part()
def face_river():
    """side of the tower seen from the river; wall plane z=0, half width 4.1"""
    o=Bag(); H=[]; a=HX-.9
    door=arch_pts(2.2,3.9,'got',5,0,.35,rise=1.7); 
    if lod(): o+=flat(door,(),'tri_wood',.03)
    else:
        H.append(door); d2=arch_pts(1.7,3.55,'got',5,0,.35,rise=1.35); p=np.vstack([door,door[:1]]); q=np.vstack([d2,d2[:1]]); o+=grid(np.stack([np.column_stack([p,0*p[:,0]]),np.column_stack([q,0*q[:,0]-.55])]),P); o+=flat(d2,(),'tri_wood',-.55); o+=around([tuple(r) for r in door[2:]],HOOD,P,0,caps=True)
        for k in range(-2,3): o+=slab(.05,2.4,.04,'tri_wood',k*.3,.4,-.55)
        for y in (1.0,2.3): o+=slab(1.5,.10,.05,'metal_dark',0,y,-.53)
        for i in range(2): o+=box(3.2-.5*i,.175,1.5-.5*i,P,0,.175*i,.75-.25*i,.02)
    for s in (-1,1): put(gwin(.9,2.3,1,(),P,E2),o,(s*2.6,1.5),H)
    put(gwin(2.6,3.2,3,(),P,E1),o,(0,6.3),H); put(gwin(3.6,5.0,3,(.50,),P,E2),o,(0,13.2),H); put(gwin(3.6,4.5,3,(.50,),P,E1),o,(0,21.7),H)
    o+=flat(rect(-a,0,a,37.6),H,G,0); o+=sweep([(0,0),(.28,0),(.28,.9),(.10,1.15),(0,1.2)],[(-a,0),(-1.7,0)],P); o+=sweep([(0,0),(.28,0),(.28,.9),(.10,1.15),(0,1.2)],[(1.7,0),(a,0)],P)
    for s in (-1,1):
        for y0,y1 in ((12.9,18.7),(21.4,26.7)): o+=blind(s*3.0-.62,s*3.0+.62,y0,y1,P,1,z=.05)
        o+=blind(s*2.6-.75,s*2.6+.75,6.2,9.7,P,2,z=.05)
    for y in (5.0,11.05,12.55,19.4,27.4): o+=sweep(np.array(ST)*[1.15,1.1]+[0,y],[(-a,0),(a,0)],P)
    o+=quatband(-a,a,11.45,12.6,P); o+=quatband(-a,a,20.0,21.1,P)
    # oriel on corbels
    op=[(-2.4,0),(-1.75,.95),(1.75,.95),(2.4,0)]; o+=sweep([(-.95,27.6),(-.62,28.2),(-.45,28.5),(-.18,28.9),(-.05,29.3),(0,29.5),(0,29.9)],op,P); o+=sweep(np.array(ST)*[.8,.8]+[0,29.7],op,P)
    h2=[]; q=Bag(); put(gwin(3.0,4.6,3,(.48,),P,E1,hood=False,dep=.25),q,(0,30.6),h2); q+=flat(rect(-1.75,29.9,1.75,35.9),h2,P,0); o+=q.at(z=.95)
    for s in (-1,1):
        w=np.hypot(.65,.95); h3=[]; q=Bag(); put(gwin(.8,4.6,1,(.48,),P,E1,hood=False,dep=.2,fr=.1),q,(0,30.6),h3); q+=flat(rect(-w/2,29.9,w/2,35.9),h3,P,0); o+=q.x(R(s*np.degrees(np.arctan2(.65,.95))*0+s*55.6)).at(s*2.075,0,.475)
    o+=sweep([(0,35.9),(.05,35.95),(.22,36.15),(.22,36.3),(0,36.4)],op,P); o+=battle(op,36.4,P,h=1.0,th=.22,mer=.6,gap=.4); o+=cap([(-2.4,0),(-1.75,.95),(1.75,.95),(2.4,0)][::-1],36.5,'tri_lead')
    # gable over the oriel
    o+=corbels(a,37.0); w=4.4; h4=[]; q=Bag(); put(gwin(2.2,3.4,2,(.42,),P,E2,kind='got'),q,(0,38.6),h4); q+=flat([(-w/2,37.6),(w/2,37.6),(w/2,41.8),(0,45.8),(-w/2,41.8)],h4,G,0); q+=pierce([(-.42,42.9),(.42,42.9),(.42,43.6),(0,44.1),(-.42,43.6)],[quatre(.32,0,43.35,3)],P,.05,.10,DK); q+=coping(w,41.8,45.8,P,.5,5,.18); q+=cross(1.6,GO).at(0,45.9,-.2)
    for s in (-1,1): q+=pinnacle(.8,5.0,3.0,P).at(s*(w/2+.28),37.9,-.12)
    o+=q.at(z=.12); D=5.6; o+=quad((w/2,37.6,.1),(w/2,37.6,-D),(w/2,41.8,-D),(w/2,41.8,.1),G); o+=quad((-w/2,37.6,-D),(-w/2,37.6,.1),(-w/2,41.8,.1),(-w/2,41.8,-D),G); o+=gable_roof(w,41.8,4.0,-D,.1,SL)
    for s in (-1,1): o+=battle([(w/2+.7,.30),(a,.30)] if s>0 else [(-a,.30),(-(w/2+.7),.30)],37.95,P,h=1.35)
    return o.part()
def lucarne():
    """small dormer on the great roof"""
    o=Bag(); o+=panel([(-.55,0),(.55,0),(.55,1.3),(0,2.3),(-.55,1.3)],.12,P); o+=flat(lancet(.55,1.25,0,.12),(),E2,.14); o+=quad((.55,0,.1),(.55,0,-1.2),(.55,1.3,-1.2),(.55,1.3,.1),SL); o+=quad((-.55,0,-1.2),(-.55,0,.1),(-.55,1.3,.1),(-.55,1.3,-1.2),SL); o+=gable_roof(1.1,1.3,1.0,-1.6,.18,SL,.08); o+=finial(.7,GO,6).at(0,2.3,.05); return o.part()
def tower():
    """centred on the pier; -X faces the river opening"""
    o=Bag(); fr=face_river(); o+=face_road(True).x(R(-90)).at(-HX,0,0); o+=face_road(False).x(R(90)).at(HX,0,0); o+=fr.at(0,0,HZ+.1); o+=fr.x(R(180)).at(0,0,-HZ-.1)
    t=turret(TR,[0,1.2,5.0,11.2,12.6,19.5,27.5,36.4],G,P,4.6,6.2)
    for sx in (-1,1):
        for sz in (-1,1): o+=t.at(sx*HX,0,sz*HZ)
    # roof: steep French pavilion with lucarnes, crest and gilded finials
    o+=cap(rectp(2*HX,2*HZ),38.0,'tri_lead'); o+=hipped(HX-1.0,HZ-1.0,.35,2.6,38.0,55.6,SL,'tri_lead'); sl=(HX-1.35)/17.6; 
    o+=box(.9,.25,5.4,'tri_lead',0,55.55,0,.03); o+=cresting(5.2,1.5,'metal_crest').x(R(90)).at(0,55.8,0)
    for s in (-1,1): o+=cross(4.2,GO).at(0,55.7,s*2.6)
    for s in (-1,1):
        for z in (-4.2,4.2): o+=lucarne().x(R(90*s)).at(s*(HX-1.0-sl*3.2),41.0,z)
        for z in (-2.2,2.2): o+=lucarne().at(0,0,0).x(R(90*s)).at(s*(HX-1.0-sl*9.8),47.6,z)
        o+=lucarne().x(R(0 if s>0 else 180)).at(0,48.6,s*(HZ-1.0-(HZ-3.6)*10.8/17.6))
    # roadway through the tower: panelled walls, doors, ribbed ceiling, lanterns
    X=HX-1.68; zw=7.35
    for s in (-1,1):
        q=Bag(); d=arch_pts(1.7,3.2,'got',4,0,.12,rise=1.2); hs=[] if lod() else [d]; q+=flat(rect(-X,0,X,9.9),hs,G,0)
        if hs: q+=reveal(d,.35,P,0); q+=around([tuple(r) for r in d[1:]]+[tuple(d[0])],HOOD,P,0)
        q+=flat(d,(),'tri_wood',-.35 if hs else .02); q+=blind(-X+.1,-1.4,1.3,5.4,P,2,z=.05); q+=blind(1.4,X-.1,1.3,5.4,P,2,z=.05); q+=sweep(np.array(ST)*[.8,.8]+[0,5.8],[(-X,0),(X,0)],P); q+=quatband(-X,X,6.4,7.3,P); o+=q.x(R(180 if s>0 else 0)).at(0,0,s*zw)
        o+=quad((-X,0,zw),(-X,0,zw),(-X,1,zw),(-X,1,zw),P) if False else Part()
    for s in (-1,1):       # inner faces of the two portals
        ar=tudor(13.4,9.4,5.0); of=np.array([(-zw,0),(ar[0][0],0)]+[tuple(q) for q in ar[2:][::-1]]+[(ar[1][0],0),(zw,0),(zw,9.9),(-zw,9.9)]); o+=flat(of,(),P,0).x(R(-90*s)).at(s*X,0,0)
    o+=cap(rectp(2*X,2*zw),9.9,P,down=True)
    if not lod():
        for z in np.linspace(-6,6,7): o+=box(2*X,.34,.26,P,0,9.56,z,.0,bottom=True,top=False)
        for x in (-2.4,0,2.4): o+=box(.30,.42,2*zw,P,x,9.48,0,bottom=True,top=False)
    for z in (-3.2,3.2): o+=tube([(0,9.6,z),(0,7.9,z)],.03,4,'metal_dark'); o+=lathe([(0,7.0),(.20,7.1),(.30,7.8),(.12,7.95),(0,8.0)],6,'emit_lamp').at(0,0,z); o+=lathe([(.31,7.76),(.36,7.8),(.10,8.1),(0,8.15)],6,'metal_dark').at(0,0,z)
    return o.part()
def pier_outline(e=0.,n=6): r=arch_pts(21.3+2*e,28.4+e,'got',n,rise=11.6+e)[2:]; return np.array([(p[0],p[1]) for p in r]+[(-p[0],-p[1]) for p in r])
def pier():
    """granite pier with cutwaters; top at road level"""
    o=Bag(); p=plan(pier_outline()); o+=sweep([(.9,-8),(.75,-3.2),(.55,-3.0),(.10,-2.6),(0,-1.5),(0,-1.3),(.28,-1.15),(.42,-.9),(.42,-.62),(.20,-.5),(0,-.45),(0,-.02)],p,PR,closed=True,mx=6); o+=cap(p,-.02,'tri_paving_deck')
    # parapet round both ends (the roadway passes between)
    n=len(p)//2
    for s in (1,-1):
        q=pier_outline(-.35)[:len(pier_outline())//2]*s; q=[(q[0][0],s*10.4)]+[tuple(r) for r in q]+[(q[-1][0],s*10.4)]; q=np.array(q); q=q if not lod() else q[::2]
        path=q if (offs(q,1,False)[len(q)//2]@(q[len(q)//2]))>0 else q[::-1]; o+=sweep([(.30,0),(.30,.12),(.22,.2),(.22,.95),(.32,1.02),(.32,1.12),(.12,1.24),(-.12,1.24),(-.32,1.12),(-.32,1.02),(-.22,.95),(-.22,0)],path,P,caps=True,mx=6)
        # control cabin
        c=Bag(); cw,cd,ch=5.0,4.2,3.3; hs=[]; 
        for k,(w_,d_) in enumerate(((cw,cd),(cd,cw),(cw,cd),(cd,cw))):
            h_=[]; f=Bag(); put(gwin(1.5,1.7,2,(),P,E1,hood=True,dep=.25,fr=.1),f,(-w_/4 if k!=1 else 0,1.2),h_)
            if k!=1: put(gwin(1.5,1.7,2,(),P,E1 if k!=2 else DK,hood=True,dep=.25,fr=.1),f,(w_/4,1.2),h_)
            f+=flat(rect(-w_/2,0,w_/2,ch),h_,G,0); c+=f.at(z=d_/2).x(R(90*k))
        pp=plan(rectp(cw,cd)); c+=sweep([(0,0),(.12,0),(.12,.55),(0,.7)],pp,P,closed=True); c+=sweep([(0,ch-.3),(.2,ch-.1),(.2,ch+.1),(-.2,ch+.2)],pp,P,closed=True); c+=battle(pp,ch+.1,P,h=.8,th=.22,mer=.55,gap=.4,closed=True); c+=hipped(cw/2-.35,cd/2-.35,.6,.0,ch+.15,ch+2.4,SL); c+=finial(1.0,GO,6).at(0,ch+2.35,0)
        o+=c.at(-4.4,0,s*18.6)
    return o.part()
def lamp():
    if lod(): return bar((0,0,0),(0,2.8,0),.13,.13,B)+box(.34,.6,.34,'emit_lamp',0,2.8,0)+box(.40,.3,.40,B,0,3.4,0)
    o=Bag(); o+=lathe([(.17,0),(.17,.25),(.10,.40),(.075,.8),(.09,.9),(.055,1.0),(.045,2.6),(.09,2.7),(.06,2.8)],8,B); o+=lathe([(.10,2.8),(.20,3.35),(.21,3.37)],6,'emit_lamp'); o+=lathe([(.23,3.36),(.25,3.40),(.10,3.62),(.03,3.68),(.05,3.78),(0,3.9)],6,B)
    if not lod(): o+=bar((-.35,2.62,0),(.35,2.62,0),.03,.04,B,ends=True)
    return o.part()
def parapet(x0,x1,z,s,lamps=True):
    """cast-iron parapet from x0 to x1 at z; s = side"""
    o=Bag(); n=max(1,int(round((x1-x0)/2.75))); d=(x1-x0)/n; h=1.22
    if lod():
        o+=box(x1-x0,h,.16,LA,(x0+x1)/2,.1,z); return o.part()
    m=Bag(); hs=[lancet(.27,.68,-d/2+.36+i*(d-.72)/6,.26,None,1 if lod() else 1) for i in range(7) if i!=3]; f=flat(rect(-d/2,.10,d/2,h-.02),hs,LA,0); m+=f; m+=panel(np.array([(-.17,.22),(-.17,-.05),(0,-.30),(.17,-.05),(.17,.22)])+[0,.66],.05,RD,back=True).at(z=-.025); 
    m+=box(.20,h+.18,.24,B,-d/2,.0,0); m+=lathe([(.13,0),(.13,.05),(.05,.12),(0,.26)],4,W).at(-d/2,h+.17,0)
    m=m.part()
    for i in range(n): o+=m.at(x0+d*(i+.5),.10,z)
    o+=bar((x0,h+.12,z),(x1,h+.12,z),.17,.10,B); o+=bar((x0,.17,z),(x1,.17,z),.20,.14,B); o+=bar((x0,.98,z),(x1,.98,z),.07,.05,B)
    return o.part()
def deck(x0,x1):
    """road and pavements, 2 cm under the level of the map so that the city's own ground wins"""
    o=Bag(); xs=np.linspace(x0,x1,max(2,int((x1-x0)/12)+1)); g=lambda pts,m:grid(np.array([[(x,y,z) for x in xs] for z,y in pts],float),m)
    o+=g([(5,-.02),(-5,-.02)],'tri_asphalt_deck')
    for s in (-1,1):
        q=[(9.47*s,.10),(5.25*s,.10),(5.02*s,.09),(5.*s,-.02)]; o+=g(q if s>0 else q[::-1],'tri_paving_deck')
    return o.part()
def girder(x0,x1,ytop,ybot,s,n):
    """fascia girder in the plane z = s*9.55 with flanges, stiffeners; ybot(x)"""
    o=Bag(); xs=np.linspace(x0,x1,n+1); z=9.45*s; yb=np.array([ybot(x) for x in xs])
    f=grid(np.array([[(x,y,z) for x,y in zip(xs,yb)],[(x,ytop,z) for x in xs]]),W); o+=f if s>0 else f.flip()
    for a,b,ya,yc in zip(xs,xs[1:],yb,yb[1:]): o+=bar((a,ya+.08,z+.06*s),(b,yc+.08,z+.06*s),.36,.16,B,ends=False)
    o+=bar((x0,ytop-.09,z+.08*s),(x1,ytop-.09,z+.08*s),.40,.18,B)
    if not lod():
        o+=bar((x0,ytop-.55,z+.03*s),(x1,ytop-.55,z+.03*s),.12,.07,B)
        for x,y in zip(xs,yb): o+=bar((x,y,z+.04*s),(x,ytop,z+.04*s),.14,.14,B)
    return o.part()
def bascule():
    """south leaf, x 0..30.6"""
    o=Bag(); X=XP-10.6; yb=lambda x:-1.25-2.45*(x/X)**1.8; o+=deck(0,X)
    for s in (-1,1): o+=girder(0,X,.05,yb,s,14 if not lod() else 4); o+=parapet(0,X,s*9.35,s)
    xs=np.linspace(0,X,8); o+=grid(np.array([[(x,-.35,-9.4) for x in xs],[(x,-.35,9.4) for x in xs]]),B)
    if not lod():
        for z in (-5.6,-1.9,1.9,5.6):
            for sd in (0,1): f=grid(np.array([[(x,yb(x)+.1,z) for x in xs],[(x,-.35,z) for x in xs]]),B); o+=f if sd else f.flip()
        for x in np.arange(1.8,X,3.6): o+=box(.24,.6,18.8,B,x,-.95,0,bottom=True,top=False)
    return o.part()
def chain(p0,p1,sag_u,sag_l,n,z):
    """stiffened suspension chain between two pins: upper and lower chord hanging, ties and braces between"""
    o=Bag(); t=np.linspace(0,1,n+1); base=np.array(p0)[None]*(1-t)[:,None]+np.array(p1)[None]*t[:,None]; b=4*t*(1-t); U=base.copy(); L=base.copy(); U[:,1]-=sag_u*b; L[:,1]-=sag_l*b; f=lambda p:(p[0],p[1],z)
    for i in range(n):
        for Q,h in ((U,.50),(L,.56)):
            o+=bar(f(Q[i]),f(Q[i+1]),.62,h*.36,B,ends=False).at(0,h*.34,0); o+=bar(f(Q[i]),f(Q[i+1]),.62,h*.36,B).at(0,-h*.34,0) if not lod() else Part(); o+=bar(f(Q[i]),f(Q[i+1]),.44,h*.6,W)
        if i and np.linalg.norm(U[i]-L[i])>.5: o+=bar(f(L[i]),f(U[i]),.34,.26,W)
        if i and i<n-1 and not lod(): o+=bar(f(L[i]),f(U[i+1]),.12,.20,W); o+=bar(f(U[i]),f(L[i+1]),.12,.20,W)
        elif not lod(): pass
    return o.part(),L
def roundel(z,s,r=.95):
    o=lathe([(r,0),(r,.30),(r*.92,.38),(r*.80,.40)],20,B)+lathe([(r*.80,.40),(r*.78,.34),(r*.45,.34)],20,W)+lathe([(r*.45,.34),(r*.42,.46),(0,.50)],16,RD); return o.x(R(90,'x')).x(R(0 if s>0 else 180)).at(0,0,z)
def sidespan():
    o=Bag(); x0,x1=XP+10.6,XA-3.7; o+=deck(x0,x1+.2)
    for s in (-1,1): o+=girder(x0,x1,.05,lambda x:-1.55,s,30 if not lod() else 4); o+=parapet(XP+HX+1.6,x1,s*9.35,s)
    o+=grid(np.array([[(x,-.5,-9.4) for x in np.linspace(x0,x1,8)],[(x,-.5,9.4) for x in np.linspace(x0,x1,8)]]),B)
    if not lod():
        for x in np.arange(x0+2.7,x1,5.49): o+=box(.36,1.1,18.8,B,x,-1.5,0,bottom=True,top=False)
    pin=(108.5,2.55); A=(XP+HX+.9,30.6); C=(XA-3.3,11.2)
    for s in (-1,1):
        z=s*ZC; c1,L1=chain(A,pin,1.6,6.6,14 if not lod() else 5,z); c2,L2=chain(pin,C,.15,2.2,6 if not lod() else 2,z); o+=c1; o+=c2; o+=roundel(z-.06*s,s).at(pin[0],pin[1],0) if not lod() else box(1.6,1.6,.8,B,pin[0],pin[1]-.8,z)
        for x in np.arange(XP+HX+6.4,x1-1,5.49):
            Lq=L1 if x<pin[0] else L2; y=np.interp(x,Lq[:,0],Lq[:,1]); 
            if y>1.6: o+=tube([(x,-.6,z),(x,y,z)],.075,6 if not lod() else 3,W,caps=False); o+=lathe([(.075,0),(.13,.05),(.13,.42),(.075,.47)],6,B).at(x,1.75,z) if not lod() and y>3 else Part()
            o+=box(.30,.5,.9,B,x,-.85,s*9.75,bottom=True) if not lod() else Part()
        for x in np.arange(x0+5,x1-4,16.5): o+=lamp().at(x,.1,s*8.85)
        # land tie from the abutment tower to its anchorage
        o+=bar((XA+3.6,10.2,z),(XA+20.,-.6,z),.62,.75,W); o+=bar((XA+3.6,10.62,z),(XA+20.,-.18,z),.70,.18,B); o+=bar((XA+3.6,9.78,z),(XA+20.,-1.02,z),.70,.18,B); o+=box(3.4,1.3,1.5,P,XA+18.6,0,z,.06)
    return o.part()
def walkways():
    """half of the two high-level footways, x 0..tower face"""
    o=Bag(); X=XP-HX+.1; n=14 if not lod() else 7; d=X/n; yb=lambda x:31.9-1.3*max(0,(x-19.)/(X-19.))**1.5 if x>19 else 31.9; y0,y1=33.0,37.1
    for zc in (-6.5,6.5):
        for s in (-1,1):
            z=zc+s*1.9; q=Bag(); xs=np.linspace(0,X,n+1); q+=quad((0,y0+.3,-.10),(X,y0+.3,-.10),(X,y1-.2,-.10),(0,y1-.2,-.10),'emit_walkway')
            q+=grid(np.array([[(x,yb(x),0) for x in xs],[(x,y0+1.15,0) for x in xs]]),W); q+=bar((0,y1-.12,.06),(X,y1-.12,.06),.30,.30,B); q+=bar((0,y0+1.15,.06),(X,y0+1.15,.06),.24,.16,B)
            for a,b in zip(xs,xs[1:]): q+=bar((a,yb(a)+.12,.06),(b,yb(b)+.12,.06),.34,.26,B)
            if not lod():
                q+=bar((0,y0+.05,.05),(X,y0+.05,.05),.14,.10,B)
                for i,a in enumerate(xs[:-1]):
                    b=a+d; q+=bar((a,yb(a),.06),(a,y1,.06),.20,.16,B); m_=(a+b)/2
                    for k in range(2):
                        u0=a+k*d/2; u1=u0+d/2; q+=bar((u0,y0+1.2,.03),(u1,y1-.25,.03),.08,.10,W); q+=bar((u1,y0+1.2,.01),(u0,y1-.25,.01),.08,.10,W)
                    q+=flat(quatre(.40,m_-d/4,y0+.62,3),(),B,.02); q+=flat(quatre(.40,m_+d/4,y0+.62,3),(),B,.02)
                q+=cresting(X,.75,'metal_crest',.85).at(X/2,y1+.05,0)
            else:
                for p,r_ in zip(xs,xs[1:]): q+=bar((p,yb(p),.06),(p,y1,.06),.34,.16,B); q+=bar((p,y0+1.2,.03),(r_,y1-.25,.03),.24,.10,B); q+=bar((r_,y0+1.2,.01),(p,y1-.25,.01),.24,.10,B)
            o+=q.at(0,0,1.9).x(R(0 if s>0 else 180)).at(0,0,zc) if s>0 else q.at(0,0,1.9).x(S(1,1,-1)).at(0,0,zc)
            # arched bracket at the tower
            if not lod():
                t=np.linspace(0,np.pi/2,9); c=np.array([(X,29.9)]+[(X-9.5*np.sin(a),26.9+3.9*(1-np.cos(a)) if False else 31.0-4.6*(1-np.sin(a))) for a in t]+[(X,31.0)]); c=np.array([(X,26.6)]+[(X-10.*(1-np.cos(a)),26.6+4.7*np.sin(a)) for a in t[1:]]+[(X,31.2)])
                bz=z-.10; o+=panel(c[::-1] if area2(c)<0 else c,.24,W,back=True).at(z=bz-.02); 
                for a,b in zip(c[:-2],c[1:-1]): o+=bar((a[0],a[1],bz+.1),(b[0],b[1],bz+.1),.40,.16,B)
        o+=quad((0,y1+.02,zc+2.05),(X,y1+.02,zc+2.05),(X,y1+.75,zc),(0,y1+.75,zc),'tri_lead'); o+=quad((X,y1+.02,zc-2.05),(0,y1+.02,zc-2.05),(0,y1+.75,zc),(X,y1+.75,zc),'tri_lead')
        xs=np.linspace(0,X,n+1); o+=grid(np.array([[(x,yb(x)+.05,zc-1.9) for x in xs],[(x,yb(x)+.05,zc+1.9) for x in xs]]),W)
    # arms at mid-span
    if not lod():
        for s in (-1,1): o+=(panel(np.array([(-1.5,-1.4),(1.5,-1.4),(1.5,1.3),(.9,1.6),(0,2.5),(-.9,1.6),(-1.5,1.3)]),.22,W)+panel(np.array([(-.8,.9),(-.8,-.2),(0,-1.1),(.8,-.2),(.8,.9)]),.12,RD).at(z=.22)+bar((0,-1.,.36),(0,.9,.36),.22,.06,W)+bar((-.8,.15,.36),(.8,.15,.36),.06,.22,W)+crown(.9,GO,.10).at(0,1.35,.24)).x(R(0 if s>0 else 180)).at(0,35.2,s*(6.5+1.95+.1)) if s else Part()
    return o.part()
def abutment():
    """gate tower at the shore, centred at the origin; stands on a granite abutment"""
    o=Bag(); ax,az=3.7,10.3; a=az-.75
    for f in (-1,1):
        q=Bag(); H=[]; arch=[tudor(15.8+2*e,8.0+e,3.9+.3*e) for e in (0,.3,.6)]
        for i,x in enumerate((-6.6,-3.3,0,3.3,6.6)): put(gwin(1.9,2.5,2,(),P,(E1,E2,E1,DK,E1)[i] if f>0 else (E2,E1,E1,E1,E2)[i],hood=True,dep=.3),q,(x,9.75),H)
        ho=arch[2]; ou=np.array([(-a,0),(ho[0][0],0)]+[tuple(r) for r in ho[2:][::-1]]+[(ho[1][0],0),(a,0),(a,13.2),(-a,13.2)]); q+=flat(ou,H,G,0)
        for i in (2,1):
            z=-(2-i)*.35; A_,C_=arch[i],arch[i-1]; ring=np.array([tuple(r) for r in A_[1:]]+[tuple(A_[0]),tuple(C_[0])]+[tuple(r) for r in C_[2:][::-1]]+[tuple(C_[1])]); q+=reveal(A_,.35,P,z,skip_bottom=True); q+=flat(ring,(),P,z-.35)
            if not lod(): q+=around([tuple(r) for r in C_[1:]]+[tuple(C_[0])],[(0,0),(0,.02),(.05,.10),(.13,.10),(.18,.02),(.18,0)],P,z-.35)
        q+=reveal(arch[0],2*ax/2-.7,P,-.7,skip_bottom=True); q+=sweep(np.array(ST)+[0,8.95],[(-a,0),(a,0)],P); q+=corbels(a,12.3)
        w=5.4; h2=[]; g_=Bag(); put(gwin(2.0,2.1,3,(),P,E1,dep=.3),g_,(0,13.6),h2); g_+=flat([(-w/2,13.0),(w/2,13.0),(w/2,15.0),(0,18.4),(-w/2,15.0)],h2,G,0); g_+=pierce([(-.4,16.1),(.4,16.1),(.4,16.7),(0,17.2),(-.4,16.7)],[quatre(.3,0,16.5,3)],P,.05,.1,DK); g_+=coping(w,15.0,18.4,P,.4,4,.15); g_+=cross(1.3,GO).at(0,18.5,-.2)
        for s in (-1,1): g_+=pinnacle(.65,2.8,2.0,P).at(s*(w/2+.2),13.2,-.1)
        q+=g_.at(z=.10); q+=quad((w/2,13,.1),(w/2,13,-3),(w/2,15,-3),(w/2,15,.1),G); q+=quad((-w/2,13,-3),(-w/2,13,.1),(-w/2,15,.1),(-w/2,15,-3),G); q+=gable_roof(w,15.0,3.4,-ax+.05,.1,SL)
        for s in (-1,1): q+=battle([(w/2+.6,.30),(a,.30)] if s>0 else [(-a,.30),(-(w/2+.6),.30)],13.25,P,h=1.1,mer=.7,gap=.5)
        o+=q.x(R(90*f)).at(f*ax,0,0)
    for s in (-1,1):
        q=Bag(); H=[]; put(gwin(2.4,3.2,2,(.5,),P,E1),q,(0,3.2),H); put(gwin(2.4,2.5,2,(),P,E2),q,(0,9.75),H); aa=ax-.7; q+=flat(rect(-aa,0,aa,13.2),H,G,0); q+=sweep(np.array(ST)+[0,8.95],[(-aa,0),(aa,0)],P); q+=corbels(aa,12.3); q+=battle([(-aa,.30),(aa,.30)],13.25,P,h=1.1,mer=.7,gap=.5); q+=sweep([(0,0),(.22,0),(.22,.8),(0,1.05)],[(-aa,0),(aa,0)],P); o+=q.x(R(0 if s>0 else 180)).at(0,0,s*az)
        t=turret(1.1,[0,4.5,9.0,12.4],G,P,2.6,3.8,.22)
        for x in (-1,1): o+=t.at(x*ax,0,s*az)
    o+=cap(rectp(2*ax,2*az),13.3,'tri_lead'); o+=hipped(ax-.7,az-.9,.25,5.4,13.3,21.2,SL,'tri_lead'); o+=cresting(10.6,.9,'metal_crest').x(R(90)).at(0,21.2,0)
    for s in (-1,1): o+=cross(2.2,GO).at(0,21.1,s*5.4)
    # masonry of the shore pier below
    pb=plan([(-4.9,-12.0),(6.5,-12.0),(6.5,12.0),(-4.9,12.0)]); 
    pr=[(.4,-8),(.25,-1.5),(0,-1.4),(0,-1.15),(.22,-1.0),(.30,-.75),(.10,-.55),(0,-.45),(0,-.02)]; o+=sweep(pr,pb,PR,closed=True); o+=cap(pb,-.02,'tri_paving_deck')
    for s in (-1,1): o+=sweep([(.22,0),(.22,.95),(.32,1.02),(.32,1.12),(.12,1.24),(-.12,1.24),(-.32,1.12),(-.32,1.02),(-.22,.95),(-.22,0)],[(-4.6,s*11.6),(4.9,s*11.6)] if s>0 else [(4.9,s*11.6),(-4.6,s*11.6)],P,caps=True)
    return o.part()
def build(m):
    set_det(2); h=Bag()
    for nm,p in (('tower',tower()),('pier',pier())): log(nm,p.tris); h+=p.at(XP,0,0).dens(1.)
    for nm,p in (('side',sidespan()),('bascule',bascule()),('walk',walkways())): log(nm,p.tris); h+=p.dens(.55)
    a=abutment(); log('abut',a.tris); h+=a.at(XA,0,0); h=h.part(); m.add(h,'body'); m.add(h.x(R(180)),'body')
    for q in (1,-1):
        for s in (1,-1):
            # masonry: floods from the pier ends and from brackets over the road, cooler light on the roofs
            m.flood((q*(XP),.6,s*26.),(q*XP,13,s*9.9),1.05,3200,80,.8,.4); m.flood((q*(XP),1.2,s*24.),(q*XP,33,s*9.9),1.15,3400,46,.8,.4)
            for x,e in ((-1,1),(1,1)):
                m.flood((q*(XP+x*(HX+7.)),1.6,s*8.6),(q*(XP+x*HX),17,s*4.),.95,3200,70,.8,.3); m.flood((q*(XP+x*(HX+9.)),1.6,s*8.6),(q*(XP+x*HX),33,s*3.),1.0,3400,46,.8,.3)
            m.flood((q*(XP-3.5),38.6,s*8.2),(q*XP,48,s*3.),.65,4200,95); m.flood((q*(XP+3.5),38.6,s*8.2),(q*XP,48,s*3.),.65,4200,95)
            for x in (-6.3,6.3): m.flood((q*(XP+x),36.,s*(HZ+4)),(q*(XP+x*.85),43,s*HZ),.7,3600,70)
            # pier flanks and cutwaters, glow of the river lights
            m.flood((q*(XP-24),-2.8,s*17),(q*(XP-10.6),-2,s*12),.45,3300,80); m.flood((q*(XP+24),-2.8,s*17),(q*(XP+10.6),-2,s*12),.45,3300,80); m.flood((q*XP,-3.,s*48),(q*XP,-2,s*27),.5,3300,60)
            # steelwork: cool white and blue
            for x in (6,18,30): m.flood((q*x,26.0,s*15.),(q*x,34.8,s*8.4),.85,8500,75,.9,.3); m.flood((q*x,24.0,s*1.0),(q*x,33.,s*5.),.45,9000,80,.9,.3)
            for x in (54,64,75,87,99,112,124): m.flood((q*x,.8,s*13.5),(q*(x-3),12 if x<80 else 4,s*9.9),.62,7500,95,.9,.3); m.flood((q*x,.6,s*7.9),(q*(x-3),12 if x<80 else 4,s*9.9),.40,7500,95,.9,.3)
            for x in (3,12,21,29): m.flood((q*x,-1.4,s*17),(q*x,-.8,s*9.4),.62,8500,95,.9,.3)
            # gate towers
            m.flood((q*(XA-10),1.4,s*8.6),(q*(XA-3.7),9,s*4.5),.9,3200,85); m.flood((q*(XA+10),1.4,s*8.2),(q*(XA+3.7),9,s*4.5),.9,3200,85); m.flood((q*XA,.5,s*20),(q*XA,8,s*10.4),.8,3200,70); m.flood((q*(XA),13.8,s*9.2),(q*XA,18,s*4.),.5,4200,90)
            for x in np.arange(XP+15.6,XA-8,16.5): m.point((q*x,3.1,s*8.6),130,K[2700],.2)
        m.point((q*XP,7.4,-3.2),420,K[2700],.3); m.point((q*XP,7.4,3.2),420,K[2700],.3); m.point((q*XA,6.6,0),260,K[2700],.3)
def meta():
    c=[]; r=lambda x0,x1,z0,z1: [[x0,z0],[x1,z0],[x1,z1],[x0,z1]]; po=pier_outline(-.35); n=len(po)//2
    for q in (1,-1):
        R2=lambda P:[[round(q*x,2),round(q*z,2)] for x,z in P]
        for s in (1,-1):
            c.append(dict(name='tower leg',poly=R2(r(XP-6.6,XP+6.6,*sorted((s*6.7,s*11.2)))),height=60)); c.append(dict(name='gate leg',poly=R2(r(XA-4.8,XA+4.8,*sorted((s*7.9,s*11.5)))),height=24)); c.append(dict(name='control cabin',poly=R2(r(XP-7.0,XP-1.8,*sorted((s*16.4,s*20.8)))),height=5))
            for x0,x1 in ((0,XP-10.4),(XP+10.4,XA-4.5)): c.append(dict(name='parapet',poly=R2(r(x0,x1,*sorted((s*9.2,s*10.3)))),height=1.3))
            pts=[(XP+p[0],p[1]) for p in (po[:n]*s)]; pts=[(pts[0][0],s*9.4)]+pts+[(pts[-1][0],s*9.4)]
            for a,b in zip(pts,pts[1:]):
                a,b=np.array(a),np.array(b); t=(b-a)/np.linalg.norm(b-a); nn=np.array([-t[1],t[0]])*.3; c.append(dict(name='pier parapet',poly=R2([a-nn,b-nn,b+nn,a+nn]),height=1.3))
    return dict(title='Tower Bridge',collision=c,viewpoints=[dict(pos=[118,-1.,92],look=[10,17,0]),dict(pos=[96,1.7,-6.6],look=[41,22,0]),dict(pos=[41,1.7,24.5],look=[0,20,6])],
        note='Road y=0 (drawn 2 cm lower so the city ground wins), clear roadway 13.4 m under the towers, 15.8 m under the gates. Pavement centre lines: |z|=5.9 through the towers, or over the piers at |z|=13 as in reality. Land ties beyond the gates end at |x|=158, |z|=9.9.')
if __name__=='__main__':
    run('tower_bridge',build,[((118,-1.,92),(12,17,0),62),((96,1.7,-6.6),(41,22,0),75),((62,1.7,24),(41,24,3),88),((14,1.7,3.6),(41,13,0),80),((41,1.7,48),(41,28,0),70),((-20,14,60),(20,20,0),60),((84,6,34),(100,6,9),60)],world=(2161.15,0,214.3),yaw=-113.07,light=(2048,1024),rays=(8,14),far={'*':.36,'err':.3},ground=-5.0,meta=meta())
