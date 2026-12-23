"""Covent Garden Market (Charles Fowler, 1830; iron roofs 1875-89). All plan dimensions from OSM building parts.
Local frame: +X along the ranges (ENE), +Z towards the south piazza; west front looks to St Paul's Church."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'lib'))
from pipe import *; from classical import *; from decor import *; from ornament import urn
ST='tri_portland'; GR='tri_granite'; BR='tri_brick_yellow'; SL='tri_slate'; LD='tri_lead'; PV='tri_paving'
mat(BR,(.42,.345,.235),.85); mat(PV,(.33,.31,.285),.6); mat('metal_iron_green',(.030,.075,.058),.42,.1); mat('metal_iron_pale',(.50,.53,.50),.5,.1); mat('glass_roof',(.20,.22,.24),.12,0.,emit=(1,.70,.40),strength=.035,alpha=.30); mat('glass_shopfront',(.03,.03,.035),.05,0.,alpha=.16)
NM=["Alder & Finch","The Candle Room","Merrow's Tea","Pennyfeather Toys","Hartwell & Daughter","The Paper Star","Bramble & Rye","Old Piazza Chocolates","Wren Knitwear","Tolliver's Books","Marigold Soap Co.","The Gilded Pear","Fenn & Lark","Copperfield Lane","The Spice Drawer","Quill & Ink","Juniper House","Little Bow Bakery","Thistle & Thyme","Cobbold Clocks","The Glove Maker","Ivy & Orris","Larkin's Fudge","The Tin Soldier"]
SP,SUV=signs(NM,'cg_signs',1024,56,cols=3); mat('paint_sign',(.9,.9,.9),.4,tex=SP); BP,BUV=shelves('cg_shelves'); mat('emit_shopback',emit=(1,1,1),strength=1.25,tex=BP)
PC=['paint_shop_green','paint_shop_navy','paint_shop_wine','paint_shop_black']; [mat(n,c,.35) for n,c in zip(PC,((.014,.050,.034),(.014,.022,.055),(.075,.012,.018),(.014,.014,.015)))]
Y=.12; SHOPS=[]; cnt=[0]
def P2(x,z,yaw):     # wall-plane transform: local X along wall, +Z out
    return T(x,0,z)@R(yaw)
def shop(m,M,w=3.2,h=2.6,W=4.0,top=3.95,door=False):
    """one shopfront bay on the wall plane; W bay width, wall from Y to top"""
    k=cnt[0]; cnt[0]+=1; pc=PC[(k*7//3)%4]; y=Y+.32; o=Bag(); hw=W/2; op=[(-w/2-.02,Y),(w/2+.02,Y),(w/2+.02,y+h),(-w/2-.02,y+h)]
    o+=flat([(-hw,Y),(hw,Y),(hw,top),(-hw,top)],[op],ST if False else BR); o+=slab(w,.32,.02,pc,0,Y,0-.0,sides='') ; o+=slab(w+.1,.07,.10,ST,0,y-.05,0)
    if not lod():
        for s in (-1,1): o+=slab(.17,h+.36,.10,pc,s*(w/2+.085),Y,0); o+=slab(.21,.16,.13,pc,s*(w/2+.085),Y,0); o+=slab(.21,.12,.13,pc,s*(w/2+.085),y+h-.02,0)
        for x in (-w/6*1.0,w/6*1.0): o+=slab(.05,h,.03,pc,x,y,-.06)
        o+=slab(w,.05,.03,pc,0,y+h*.76,-.06); o+=reveal(op,.32,pc)
        o+=sweep(mould(('l',.10,0),('l',0,.05),('cy',.08,.09),('l',0,.03),('l',-.18,.03))+[0,y+h+.46],[(-w/2-.2,0),(w/2+.2,0)],pc)
    o+=slab(w+.34,.46,.06,pc,0,y+h,0,sides='LR'); i=k%len(NM); o+=tq(w*.80,.34,'paint_sign',SUV[i],0,y+h+.06,.065)
    m.add(o.part().x(M),'body'); m.add(quad((-w/2,y,-.05),(w/2,y,-.05),(w/2,y+h,-.05),(-w/2,y+h,-.05),'glass_shopfront').x(M),'glass_shopfront'); m.add(tq(w,h+.0,'emit_shopback',BUV[(k*3)%4],0,y,-.55).x(M),'shop_back')
    m.add((slab(w,.02,.5,ST,0,y-.02,-.55) if False else quad((-w/2,y,-.05),(w/2,y,-.05),(w/2,y,-.55),(-w/2,y,-.55),pc)).x(M),'shop_back')
    c=M@np.array([0,y+h/2,-.05,1]); SHOPS.append(dict(pos=[round(float(v),3) for v in c[:3]],yaw=round(float(np.degrees(np.arctan2(M[0,2],M[2,2]))),1),w=w,h=h,name=NM[i]))
def rail(a,b,n):  # helper centres
    return [a+(b-a)*(i+.5)/n for i in range(n)]
def arch_wall(w,h,ow,oh,m,z=0.,kind='round',d=.4,y=Y):
    """wall w x h with a central arch, archivolt + keystone"""
    A=arch_pts(ow,oh,kind,10,0,y); o=wall(-w/2,w/2,y,h,[A],m,z,d)+around(list(A[1:])+[A[0]],archi_prof(.34,.10),ST,z,caps=True)
    if not lod(): o=o+slab(.36,.62,.18,ST,0,y+oh-.10,z)
    for s in (-1,1): o=o+slab(.44,.22,.14,ST,s*(ow/2+.2),y+oh-ow/2-.18,z)
    return o
def colonnade(pts,o):
    q=TC
    for x,z in pts: o+=q.at(x,Y,z)
def build(m):
    global TC; set_det(2); cnt[0]=0; SHOPS.clear(); L=lod(); H_=4.4-Y
    TC=lathe([(.38,0),(.27,.3),(.25,H_-.3),(.38,H_)],6,GR) if L else box(.84,.13,.84,GR)+lathe([(.37,.13),(.395,.19),(.37,.25),(.315,.29),(.305,.36),(.300,1.5),(.285,2.7),(.258,H_-.60),(.285,H_-.57),(.262,H_-.53),(.262,H_-.34),(.36,H_-.18),(.37,H_-.14)],14,GR)+box(.78,.14,.78,GR,0,H_-.14,0,bottom=True)
    h=Bag(); ent=lambda path,**k:entablature(path,4.4,.98,ST,dent=False,**k)
    # ---------------- half building (south), mirrored afterwards; the plan is symmetric about the central avenue
    vo,vi=30.6,23.3; us=[-34.8+3.0*i for i in range(9)]; ue=[6.3+3.0*i for i in range(9)]     # outer shop bays between columns
    for u in us[:]:
        if u+1.5<=-9.2: shop(m,P2(u,vo,0),2.36,2.6,3.0,4.4)
    for u in ue: shop(m,P2(u,vo,0),2.36,2.6,3.0,4.4)
    e0=us[-1]+1.5; h+=flat([(-36.4,Y),(us[0]-1.5,Y),(us[0]-1.5,4.4),(-36.4,4.4)],(),BR,vo); h+=flat([(e0,Y),(-9.2,Y),(-9.2,4.4),(e0,4.4)],(),BR,vo) if e0<-9.21 else Part(); h+=flat([(2.4,Y),(ue[0]-1.5,Y),(ue[0]-1.5,4.4),(2.4,4.4)],(),BR,vo); h+=flat([(ue[-1]+1.5,Y),(34.9,Y),(34.9,4.4),(ue[-1]+1.5,4.4)],(),BR,vo)
    # hall side of the outer range, 4 m bays; central range towards the hall with an upper storey
    iw=[-34.4+4*i for i in range(6)]; ie=[-4.6+4*i for i in range(9)]
    for u in iw+ie: shop(m,P2(u,vi,180),3.2,2.6,4.0,4.0)
    for a,b in ((-36.4,iw[0]-2),(iw[-1]+2,-9.2),(-6.7,ie[0]-2),(ie[-1]+2,33.0)):
        if b-a>.03: h+=flat([(-b,Y),(-a,Y),(-a,4.0),(-b,4.0)],(),BR,0).x(P2(0,vi,180))
    h+=flat([(-33,4.0),(36.4,4.0),(36.4,5.2),(-33,5.2)],(),BR,0).x(P2(0,vi,180)); h+=sweep([(0,0),(.10,.02),(.14,.16),(.06,.22),(0,.24)],[(33.,vi),(-36.4,vi)],ST).at(y=4.0)
    cw=[-31.7+4*i for i in range(6)]; ce=[-4.6+4*i for i in range(9)]
    for u in cw: 
        if u+2<-9.3: shop(m,P2(u,7.6,0),3.2,2.6,4.0,4.0)
    for u in ce[:-1]: shop(m,P2(u,7.6,0),3.2,2.6,4.0,4.0)
    cw=[u for u in cw if u+2<-9.3]
    for a,b in ((-33.8,cw[0]-2),(cw[-1]+2,-9.3),(-6.8,ce[0]-2),(ce[-2]+2,30.5)):
        if b-a>.03: h+=flat([(a,Y),(b,Y),(b,4.0),(a,4.0)],(),BR,7.6)
    ups=[(u,arch_pts(1.15,2.3,'round',6,u,5.0)) for u in [-31.7+4*i for i in range(16)] if u<29.5]; h+=wall(-33.8,30.5,4.0,8.5,[a for _,a in ups],BR,7.6,.22); h+=sweep([(0,0),(.12,.02),(.16,.18),(.06,.24),(0,.26)],[(-33.8,7.6),(30.5,7.6)],ST).at(y=4.0); h+=sweep(cornice_prof(.42,.30)+[0,8.1],[(-33.8,7.6),(30.5,7.6)],ST)
    for i,(u,a) in enumerate(ups): h+=sash(1.15,2.3,'paint_white','emit_window' if i%3 else 'win_dark',2,4,kind='round').at(u,5.0,7.42); h+=around(list(a[1:])+[a[0]],archi_prof(.17,.06),ST,7.6); h+=slab(1.5,.12,.14,ST,u,4.88,7.6)
    # central avenue: shops both sides, first floor windows, glazed roof
    aw=[-25.0+4*i for i in range(4)]; ae=[-4.6+4*i for i in range(8)]
    for u in aw+ae: shop(m,P2(u,1.7,180),3.2,2.6,4.0,4.0)
    for a,b in ((-33.8,aw[0]-2),(aw[-1]+2,-9.3),(-6.8,ae[0]-2),(ae[-1]+2,30.5)):
        if b-a>.03: h+=flat([(-b,Y),(-a,Y),(-a,4.0),(-b,4.0)],(),BR,0).x(P2(0,1.7,180))
    av=[-28+4*i for i in range(15)]; h+=wall(-30.5,33.8,4.0,9.6,[arch_pts(1.1,2.2,'round',6,-u,5.0) for u in av],BR,0,.22).x(P2(0,1.7,180)); h+=sweep([(0,0),(.10,.02),(.14,.16),(.05,.22),(0,.24)],[(30.5,1.7),(-33.8,1.7)],ST).at(y=4.0); h+=sweep(cornice_prof(.35,.25)+[0,9.25],[(30.5,1.7),(-33.8,1.7)],ST)
    for i,u in enumerate(av): h+=(sash(1.1,2.2,'paint_white','emit_window' if (i*5)%3 else 'win_dark',2,4,kind='round').at(0,5.0,-.18)+around((lambda a:list(a[1:])+[a[0]])(arch_pts(1.1,2.2,'round',6,0,5.0)),archi_prof(.16,.05),ST,0)).x(P2(u,1.7,180))
    # cross passages (2.5 m) through the ranges
    for va,vb,yt in ((vi,vo,4.0),(1.7,7.6,4.0)):
        for u,s in ((-9.25,1),(-6.75,-1)): h+=quad(*([(u,Y,vb),(u,Y,va),(u,yt,va),(u,yt,vb)] if s>0 else [(u,Y,va),(u,Y,vb),(u,yt,vb),(u,yt,va)]),BR)
        h+=quad((-9.25,yt,va),(-6.75,yt,va),(-6.75,yt,vb),(-9.25,yt,vb),ST); 
        for v,yw in ((va,180),(vb,0)): A=arch_pts(2.1,3.5,'round',8,0,Y); h+=(flat([(-1.25,Y),(1.25,Y),(1.25,4.0),(-1.25,4.0)],[A],BR,.0)+around(list(A[1:])+[A[0]],archi_prof(.22,.08),ST,0)+reveal(A,.3,ST)).x(P2(-8.0,v,yw))
    h+=flat([(-9.25,4.0),(-6.75,4.0),(-6.75,4.4),(-9.25,4.4)],(),BR,vo)
    # colonnade, south side
    xs=[-38.9+2.97*i for i in range(11)]; xe=[4.85+2.975*i for i in range(12)]; pts=[(x,32.12) for x in xs+xe]+[(x,33.2) for x in (-5.9,-3.7,-.4,1.75)]; colonnade(pts,h)
    h+=ent([(-39.3,30.0),(-39.3,32.42),(-6.65,32.42)]); h+=ent([(2.45,32.42),(38.0,32.42),(38.0,30.0)]); h+=ent([(-6.65,32.42),(-6.65,33.52),(2.45,33.52),(2.45,32.42)])
    h+=cap([(-39.3,30.0),(-39.3,32.42),(-6.65,32.42),(-6.65,33.52),(2.45,33.52),(2.45,32.42),(38.0,32.42),(38.0,30.0)],4.4,ST,down=True)
    # slate roofs over the outer range, brick gable ends
    for a,b in ((-38.9,-6.65),(2.45,34.9)): h+=quad((a,5.3,32.75),(b,5.3,32.75),(b,8.0,27.9),(a,8.0,27.9),SL); h+=quad((b,5.2,23.0),(a,5.2,23.0),(a,8.0,27.9),(b,8.0,27.9),SL); h+=bar((a,8.0,27.9),(b,8.0,27.9),.22,.10,LD); h+=sweep([(0,0),(.10,0),(.12,.10),(0,.10)],[(a,32.72),(b,32.72)],LD).at(y=5.28)
    h+=quad((-6.65,5.2,23.0),(-6.65,8.0,27.9),(2.45,8.0,27.9),(2.45,5.2,23.0),SL).flip() if False else quad((2.45,5.2,23.0),(-6.65,5.2,23.0),(-6.65,8.0,27.9),(2.45,8.0,27.9),SL)
    # chimneys
    for u in (-30,-20,-13,9,19,28): h+=box(1.5,1.5,.62,BR,u,7.6,27.9); h+=box(1.66,.14,.78,ST,u,9.1,27.9,bottom=True); [h.append(lathe([(.11,0),(.09,.45),(.12,.5),(.08,.52)],8,'tri_brickred').at(u-.5+.5*i,9.24,27.9)) for i in range(3)]
    # central pavilion with pediment (first floor over the colonnade)
    uc=-2.1; w=9.1; A=[arch_pts(1.35,1.95,'round',6,x,5.55) for x in (-2.7,0,2.7)]; h+=(wall(-w/2,w/2,5.38,8.0,A,ST,0,.25)+entablature([(-w/2,-6),(-w/2,0),(w/2,0),(w/2,-6)],7.45,.72,ST,dent=False)+pediment(w,8.17,1.55,.30,.30,ST,0,depth=.25,mod=False)).at(uc,0,33.45)
    for x in (-2.7,0,2.7): h+=sash(1.35,1.95,'paint_white','emit_window',2,4,kind='round').at(uc+x,5.55,33.23); h+=around((lambda a:list(a[1:])+[a[0]])(arch_pts(1.35,1.95,'round',6,x,5.55)),archi_prof(.16,.06),ST,33.45).at(x=uc)
    for x in (-4.2,-1.35,1.35,4.2): h+=pilaster('tuscan',.42,2.1,ST,.09).at(uc+x,5.38,33.45)
    for s in (-1,1): q=quad((uc-w/2,5.2,33.45-10.3),(uc-w/2,5.2,33.45),(uc-w/2,7.5,33.45),(uc-w/2,7.5,33.45-10.3),ST); h+=q if s<0 else quad((uc+w/2,5.2,33.45),(uc+w/2,5.2,23.15),(uc+w/2,7.5,23.15),(uc+w/2,7.5,33.45),ST)
    h+=gable_roof(w+.5,8.12,1.75,23.2,33.4,SL).at(x=uc); h+=flat([(uc-w/2,5.2),(uc+w/2,5.2),(uc+w/2,8.1),(uc,9.9),(uc-w/2,8.1)],(),ST,0).x(np.diag([1,1,-1,1.])).at(z=23.2)
    shop(m,P2(-4.6+0.05,vo,0),2.36,2.6,3.05,4.4); shop(m,P2(.35,vo,0),2.36,2.6,3.05,4.4); h+=flat([(-6.75,Y),(-6.08,Y),(-6.08,4.4),(-6.75,4.4)],(),BR,vo); h+=flat([(-3.03,Y),(-1.17,Y),(-1.17,4.4),(-3.03,4.4)],(),BR,vo); h+=flat([(1.87,Y),(2.4,Y),(2.4,4.4),(1.87,4.4)],(),BR,vo)
    # corner lodges
    for uc_,s in ((-42.3,-1),(38.2,1)):
        v0=26.55; a=3.4; F=Bag(); A=arch_pts(1.7,3.4,'round',8,0,1.05); F+=wall(-a,a,.0,7.2,[A,arch_pts(1.3,1.1,'rect',x=0,y=5.35)],BR,a,.3); F+=sash(1.7,3.4,'paint_white','emit_window',3,5,kind='round').at(0,1.05,a-.24); F+=around(list(A[1:])+[A[0]],archi_prof(.24,.09),ST,a); F+=slab(2.2,.16,.18,ST,0,.89,a); F+=sash(1.3,1.1,'paint_white','win_dark',3,2).at(0,5.35,a-.2); F+=slab(1.7,.12,.14,ST,0,5.23,a); F+=slab(2*a-.2,.24,.10,ST,0,4.75,a)
        for x in (-a+.38,a-.38): F+=pilaster('tuscan',.72,7.2,ST,.16).at(x,0,a)
        F+=pediment(2*a+.1,7.98,1.05,.34,.34,ST,a+.12,depth=.2,mod=False); F=F.part(); F=join([F.x(R(90*k)) for k in range(4)]); F+=entablature(plan(rectp(2*a+.2,2*a+.2)),7.15,.85,ST,closed=True,dent=False); y=8.02; b=a+.42; F+=join([quad((-b,y,b),(b,y,b),(0,10.6,0),(0,10.6,0),SL).x(R(90*k)) for k in range(4)]); 
        for k in range(4): F+=quad((-1.9,y,b),(0,y+1.35,b-.0),(0,y+1.35,0.6),(-1.9,y,.6),SL).flip().x(R(90*k)) if False else Part()
        F+=sweep([(.12,0),(.12,.55),(0,.60)],plan(rectp(2*a,2*a)),ST,closed=True); F+=lathe([(.22,10.45),(.26,10.6),(.14,10.8),(.18,11.0),(0,11.35)],10,ST); h+=F.at(uc_,0,v0)
    # west colonnade beside the lodge and the range end
    colonnade([(-42.0,21.1),(-39.0,21.1),(-35.9,21.1),(-32.9,21.1)],h); h+=ent([(-42.35,23.1),(-42.35,20.75),(-32.5,20.75),(-32.5,23.3)][::1]) ; h+=cap([(-42.35,23.3),(-32.5,23.3),(-32.5,20.75),(-42.35,20.75)],4.4,ST,down=True); h+=cap([(-42.35,23.3),(-32.5,23.3),(-32.5,20.75),(-42.35,20.75)],5.36,LD)
    h+=quad((-38.9,Y,23.3),(-36.4,Y,23.3),(-36.4,5.2,23.3),(-38.9,5.2,23.3),BR).flip(); h+=quad((-38.9,Y,30.6),(-36.4,Y,30.6),(-36.4,4.4,30.6),(-38.9,4.4,30.6),BR)
    # iron and glass hall roof (section offsets from the hall axis)
    vc=15.65; hc=-2.05; R0=(32.75,9.75,8.5); R1=(28.65,5.85,11.0); R2=(26.1,3.35,12.5); R3=(26.1,3.35,14.0); R4=(22.7,.02,16.0); g=Bag(); ir=Bag(); IP='metal_iron_pale'; IG='metal_iron_green'
    def ring(a,b,nb,glass=True,mm='glass_roof'):
        (l0,w0,y0),(l1,w1,y1)=a,b; Q=[[(-l0,y0,w0),(l0,y0,w0),(l1,y1,w1),(-l1,y1,w1)],[(l0,y0,w0),(l0,y0,-w0),(l1,y1,-w1),(l1,y1,w1)],[(l0,y0,-w0),(-l0,y0,-w0),(-l1,y1,-w1),(l1,y1,-w1)],[(-l0,y0,-w0),(-l0,y0,w0),(-l1,y1,w1),(-l1,y1,-w1)]]
        for q in Q:
            g.append(quad(*q,mm)); a_,b_,c_,d_=map(np.array,q); n=max(2,int(np.linalg.norm(b_-a_)/nb))
            if not L:
                for i in range(n+1): t=i/n; ir.append(bar(a_+(b_-a_)*t,d_+(c_-d_)*t,.045,.07,IP))
                ir.append(bar(a_,b_,.12,.14,IP)); ir.append(bar(d_,c_,.10,.12,IP)); ir.append(bar((a_+d_)/2,(b_+c_)/2,.04,.05,IP))
            else: ir.append(bar(a_,b_,.18,.2,IP))
    ring(R0,R1,1.6); ring(R1,R2,1.6); ring(R2,R3,1.6); ring(R3,R4,1.6); ir+=bar((-22.7,16.05,0),(22.7,16.05,0),.3,.12,LD); ir+=[]
    fr=[-28.65+4.0929*i for i in range(15)]
    f=Bag(); f0=Bag()
    for s in (-1,1):
        cx=7.05; f+=lathe([(.20,Y),(.20,.35),(.13,.45),(.10,.6),(.085,4.2),(.12,4.3),(.15,4.42),(.09,4.5),(.075,8.2),(.14,8.4),(.17,8.6)],8,IG).at(z=s*cx); f+=bar((0,8.55,s*cx),(0,8.62,s*9.7),.08,.12,IG); f+=bar((0,8.45,s*9.75),(0,10.95,s*5.85),.09,.16,IP); f0=Bag(f0+list(f)[-3:]) ; f+=bar((0,10.95,s*5.85),(0,12.45,s*3.35),.09,.14,IP); f+=bar((0,12.4,s*3.35),(0,14.0,s*3.35),.09,.12,IP); f+=bar((0,13.95,s*3.35),(0,15.9,0),.09,.12,IP)
        if not L:
            t=np.linspace(0,np.pi/2,8); A=np.column_stack([0*t,7.0+4.3*np.sin(t)**.9,s*(cx-.05)*np.cos(t)]); f+=tube(A,.055,4,IP,caps=False)
            for yy,zz,r in ((8.25,cx-.42,.34),(9.35,5.9,.36),(10.25,4.75,.34)): a=np.linspace(0,2*np.pi,11); f+=tube(np.column_stack([0*a,yy+r*np.sin(a),s*(zz+.0)+r*np.cos(a)]),.025,3,IP,closed=False,caps=False)
            f+=bar((0,11.3,0),(0,12.4,s*3.35),.05,.07,IP); f+=bar((0,11.3,0),(0,13.95,s*3.35),.04,.05,IP) 
    f+=bar((0,12.4,-3.35),(0,12.4,3.35),.06,.10,IP) if not L else Part(); f=f.part(); f0=f0.part(); ir+=[(f if abs(x)<26 else f0).at(x=x) for x in (fr if not L else fr[::3])]
    if not L:
        for s in (-1,1): ir+=bar((-28.65,8.5,s*7.05),(28.65,8.5,s*7.05),.10,.22,IG); ir+=bar((-28.65,4.36,s*7.05),(28.65,4.36,s*7.05),.05,.05,IG)
    # end screens: slender columns and fanlights
    for s in (-1,1):
        S_=Bag(); 
        for z in (-7.3,-2.45,2.45,7.3): S_+=lathe([(.2,Y),(.2,.4),(.12,.55),(.10,5.2),(.16,5.35),(.10,5.5),(.09,8.4)],8,IG).at(x=z)
        for c in (-4.875,0,4.875):
            t=np.linspace(0,np.pi,13); A=np.column_stack([c+2.38*np.cos(t),5.45+2.38*np.sin(t),0*t]); S_+=tube(A,.07,4,IG,caps=False)
            if not L:
                A2=np.column_stack([c+1.2*np.cos(t),5.45+1.2*np.sin(t),0*t]); S_+=tube(A2[::2],.03,3,IP,caps=False); S_+=bar((c-2.4,5.45,0),(c+2.4,5.45,0),.06,.09,IG)
                for q in t[1:-1:2]: S_+=bar((c,5.45,0),(c+2.35*np.cos(q),5.45+2.35*np.sin(q),0),.03,.03,IP)
            g+=flat(np.column_stack([A[:,0],A[:,1]]),(),'glass_roof').x(P2(0,0,0)@R(90*s)).at(x=s*(32.4 if s>0 else 32.6))
        S_+=bar((-7.4,8.45,0),(7.4,8.45,0),.12,.25,IG); ir+=S_.part().x(R(90*s)).at(x=s*(32.4 if s>0 else 32.6))
    h+=ir.part().at(hc,0,vc); m.add(g.part().at(hc,0,vc),'glass_roofs'); m.add(g.part().mirx().x(R(180)).at(hc,0,-vc),'glass_roofs')
    # central roof: slate slopes and a glazed ridge over the avenue
    k=4.0/7.9; y0=8.45; a,b=-33.8,30.5; h+=quad((a,y0,7.95),(b,y0,7.95),(b,y0+k*5.75,2.2),(a,y0+k*5.75,2.2),SL); h+=quad((a,9.6,1.7),(b,9.6,1.7),(b,y0+k*5.75,2.2),(a,y0+k*5.75,2.2),ST).flip(); gq=quad((a,y0+k*5.75,2.2),(b,y0+k*5.75,2.2),(b,12.5,0),(a,12.5,0),'glass_roof'); m.add(gq,'glass_roofs'); m.add(gq.mirx().x(R(180)),'glass_roofs')
    for i in range(0,44 if not L else 0): x=a+(b-a)*i/43; h+=bar((x,y0+k*5.75,2.2),(x,12.5,0),.05,.07,IP)
    h+=bar((a,y0+k*5.75,2.2),(b,y0+k*5.75,2.2),.14,.12,LD)
    H=h.part(); m.add(H); m.add(H.mirx().x(R(180))); n=len(SHOPS)
    for nd in ('glass_shopfront','shop_back'):
        q=join(m.nodes[nd]['parts']); m.nodes[nd]['parts'].append(q.mirx().x(R(180)))
    b_=m.nodes['body']['parts'][:-2]; sb=join(b_); 
    k_=sb.M==mat('paint_sign'); T0=sb.T0.copy(); mr=sb.mirx().x(R(180)); 
    # un-mirror the lettering on the north half
    vi_=np.unique(mr.F[mr.M==mat('paint_sign')]); vi_=vi_[vi_>=0]; c_=mr.C[vi_]; 
    for ch in np.unique(c_): i=vi_[c_==ch]; u=mr.T0[i,0]; mr.T0[i,0]=u.min()+u.max()-u
    m.nodes['body']['parts'].append(mr)
    for s in SHOPS[:n]: SHOPS.append({**s,'pos':[s['pos'][0],s['pos'][1],-s['pos'][2]],'yaw':180.-s['yaw']})
    # ---------------- one-off parts: west and east fronts of the central range, east portico, floors
    o=Bag()
    for s,x in ((-1,-33.8),(1,30.5)):
        F=arch_wall(15.2,5.4,3.1,4.55,ST,0.) if False else arch_wall(15.2,5.4,3.1,4.55,BR,0.)
        for c in (-5.3,5.3): F+=sash(1.9,3.0,'paint_white','emit_window',3,5,kind='round').at(c,.75,.02); F+=around((lambda a:list(a[1:])+[a[0]])(arch_pts(1.9,3.0,'round',8,c,.75)),archi_prof(.22,.10),ST,0,caps=True)
        A=[arch_pts(1.45,2.05,'round',6,c,5.9) for c in (-5.3,-2.65,0,2.65,5.3)]; F+=wall(-7.6,7.6,5.4,8.3,A,BR,0,.3); 
        for c in (-5.3,-2.65,0,2.65,5.3): F+=sash(1.45,2.05,'paint_white','emit_window',2,4,kind='round').at(c,5.9,-.25); F+=around((lambda a:list(a[1:])+[a[0]])(arch_pts(1.45,2.05,'round',6,c,5.9)),archi_prof(.18,.07),ST,0)
        for c in (-7.2,-3.98,-1.33,1.33,3.98,7.2): F+=pilaster('tuscan',.55,2.75,ST,.12).at(c,5.42,0)
        F+=entablature([(-7.6,0),(7.6,0)],8.0,.75,ST,dent=False); F+=pediment(15.2,8.75,3.35,.34,.40,ST,.05,depth=.30,mod=False); F+=panel([(-1.2,9.2),(1.2,9.2),(1.0,10.3),(0,10.9),(-1.0,10.3)],.12,ST).at(z=-.25); F+=urn(1.2,ST).at(0,12.55,-.2); o+=F.part().x(P2(x,0,90*s))
    o+=quad((-33.8,5.0,-1.7),(-27.4,5.0,-1.7),(-27.4,5.0,1.7),(-33.8,5.0,1.7),ST)
    colonnade([(-36.0,z) for z in (-6.8,-4.2,-1.5,1.5,4.2,6.8)],o); o+=ent([(-33.8,-7.35),(-36.35,-7.35),(-36.35,7.35),(-33.8,7.35)]); w_=[(-33.8,-7.35),(-36.35,-7.35),(-36.35,7.35),(-33.8,7.35)]; o+=cap(w_,4.4,ST,down=True); o+=cap(w_,5.38,LD)
    for a_,b_ in (((-36.1,-7.1),(-36.1,7.1)),((-33.9,-7.1),(-36.1,-7.1)),((-36.1,7.1),(-33.9,7.1))): o+=balustrade(a_,b_,.95,ST,5.38,space=.36,every=2.7)
    ez=[-21.3+2.787*i for i in range(16)]; colonnade([(37.9,z) for z in ez],o); colonnade([(x,z) for z in (-21.3,-15.8,-10.2,-4.8,-1.6,1.4,4.4,9.5,15.1,20.6) for x in (33.1,35.5)],o); W_=[(34.6,-23.2),(38.25,-23.2),(38.25,23.2),(34.6,23.2)]; o+=ent([(38.25,23.2),(38.25,-23.2)]); o+=cap(rectp(7.7,46.4,34.4,0),4.4,ST,down=True); o+=cap(rectp(7.7,46.4,34.4,0),5.38,PV); o+=balustrade((38.0,23.1),(38.0,-23.1),.98,ST,5.38,space=.36,every=2.787)
    cg=Bag(); q=[(33.9,5.4,22.8),(33.9,5.4,-22.8),(33.9,7.6,-22.8),(33.9,7.6,22.8)]; cg+=quad(*q,'glass_roof'); cg+=quad((33.9,7.6,22.8),(33.9,7.6,-22.8),(30.6,8.6,-22.8),(30.6,8.6,22.8),'glass_roof'); m.add(cg.part(),'glass_roofs')
    for i in range(24 if not L else 6): z=-22.8+45.6*i/(23 if not L else 5); o+=bar((33.9,5.4,z),(33.9,7.6,z),.08,.08,'metal_iron_pale'); o+=bar((33.9,7.6,z),(30.6,8.6,z),.05,.08,'metal_iron_pale')
    o+=bar((33.9,7.6,-22.8),(33.9,7.6,22.8),.12,.14,'metal_iron_pale'); o+=bar((33.9,5.5,-22.8),(33.9,5.5,22.8),.10,.2,'metal_iron_pale')
    m.add(o.part())
    fl=[(-42.6,-20.6),(-36.6,-20.6),(-36.6,20.6),(-42.6,20.6),(-42.6,23.1),(-39.0,23.1),(-39.0,32.7),(-6.9,32.7),(-6.9,33.8),(2.7,33.8),(2.7,32.7),(38.4,32.7),(38.4,-32.7),(2.7,-32.7),(2.7,-33.8),(-6.9,-33.8),(-6.9,-32.7),(-39.0,-32.7),(-39.0,-23.1),(-42.6,-23.1)]; m.add(prism(fl,0,Y,PV,.0),'floor')
    # ---------------- lamps
    gl=Bag(); lp=sphere(.21,10,'emit_globe')+lathe([(.07,.19),(.10,.24),(.05,.30),(.02,.34),(.015,1.3),(0,1.3)],6,'metal_iron_green')
    for sv in (-1,1):
        for i,x in enumerate(fr):
            if i%2==0:
                for z in (-4.6,4.6): X,Z=x+hc,sv*vc+z; gl+=lp.at(X,5.7,Z); m.point((X,5.4,Z),240,K[2700],.22) if i%4==0 else None
        for x in np.linspace(-36,35,13): gl+=lp.at(x,3.45,sv*31.5) if True else None; m.point((x,3.2,sv*31.55),70,K[2700],.2)
        m.flood((-52,.3,sv*15),(-40,6,sv*24),.35,2700,80); m.flood((-10,.3,sv*41),(-6,7,sv*33),.42,2700,95); m.flood((6,.3,sv*41),(2,7,sv*33),.42,2700,95); m.flood((-33,.4,sv*40),(-33,6,sv*32),.30,2700,100); m.flood((26,.4,sv*40),(26,6,sv*32),.30,2700,100); m.flood((46,.3,sv*20),(38,6,sv*22),.32,2700,90)
    for x in np.linspace(-29,26,10): gl+=lp.at(x,6.2,0); m.point((x,5.9,0),110,K[2700],.2)
    for z in (-5.5,0,5.5): m.flood((-46,.3,z*1.1),(-34.5,8.5,z*.8),.55,2700,75); m.flood((-34.9,5.6,z),(-33.7,8.6,z),.45,2700,110)
    for z in np.linspace(-20,20,8): gl+=lp.at(34.3,3.45,z); m.point((34.3,3.2,z),70,K[2700],.2)
    m.add(gl.part(),'lamps')
    # ---------------- Christmas decor
    d=Bag(); bl=[bauble(.72,'paint_bauble_red',16),bauble(.72,'gold_bauble',16),bauble(.60,'metal_bauble_silver',14)]; bb=bell(1.25,'gold_bauble')+bow(1.1).at(y=1.38); mt=mistletoe(.85,1,90); rp=lambda x,y0,y1,z:tube([(x,y0,z),(x,y1,z)],.012,3,'metal_iron_green',caps=False)
    for sv in (-1,1):
        for i in range(14):
            x=(fr[i]+fr[i+1])/2+hc; z=sv*vc; k=i%3
            if k==0: d+=bb.at(x,6.3,z); d+=rp(x,7.7,12.,z); [d.append(bl[2].at(x+q*1.35,7.3+.0,z)) or d.append(rp(x+q*1.35,8.1,12,z)) for q in (-1,1)]
            elif k==1: d+=mt.at(x,7.0,z); d+=bow(1.0).at(x,7.95,z); d+=rp(x,7.9,12.,z)
            else: d+=bl[0].at(x-.95,7.5,z-.7); d+=bl[1].at(x+.95,6.7,z+.6); d+=bl[0].at(x+.2,8.3,z+1.6,s_=.7); d+=rp(x-.95,8.4,12,z-.7); d+=rp(x+.95,7.6,12,z+.6); d+=rp(x+.2,8.9,12,z+1.6)
        for i in range(14 if not L else 0):
            for z in (-6.95,6.95): a_=(fr[i]+hc,4.5,sv*vc+z); b_=(fr[i+1]+hc,4.5,sv*vc+z); d+=garland(swag(a_,b_,.55,9),.085,seed=i,per=.30,twigs=False); d+=bow(.42).x(R(0 if z<0 else 180)).at(a_[0],4.5,a_[2]+(.14 if z<0 else -.14))
            d+=bulbs(np.column_stack([np.full(13,fr[i]+hc),6.95+4.3*np.sin(np.linspace(.12,np.pi-.12,13))**.9,sv*vc+7.0*np.cos(np.linspace(.12,np.pi-.12,13))]),.034)
    for i in range(16 if not L else 0):
        x=-31+4*i; 
        if x>29: break
        d+=garland(swag((x,8.3,-1.68),(x,8.3,1.68),.8,9),.10,seed=40+i,per=.2,twigs=False); d+=bauble(.24,['paint_bauble_red','gold_bauble'][i%2],10).at(x,7.1,0)
    for sv in (-1,1):
        for u in (xs+xe if not L else ()): d+=bulbs(swag((u-1.48,4.32,sv*32.52),(u+1.48,4.32,sv*32.52),.0,9)[:-1]+[0,-.02,0],.026); 
        w=lathe([(.62,-.10),(.72,0),(.62,.10),(.50,.0),(.62,-.10)],18,'leaf_fir').x(R(90,'x')); a=np.linspace(0,2*np.pi,15)[:-1]; w+=bulbs(np.column_stack([.63*np.cos(a),.63*np.sin(a),0*a+.11]),.032); w+=bow(.6).at(0,-.55,.14); d+=w.at(-2.1,4.95,sv*33.75) if sv>0 else w.x(R(180)).at(-2.1,4.95,-33.75)
    d+=garland(swag((-36.5,4.7,-7.2),(-36.5,4.7,7.2),0,3),.13,seed=99,per=.14); d+=mistletoe(.8,5).at(-34.9,3.55-.1,0,s_=.75) if False else Part(); w=lathe([(1.05,-.16),(1.22,0),(1.05,.16),(.86,0),(1.05,-.16)],22,'leaf_fir').x(R(90,'x')); a=np.linspace(0,2*np.pi,25)[:-1]; w+=bulbs(np.column_stack([1.07*np.cos(a),1.07*np.sin(a),0*a+.17]),.04); w+=bow(1.0).at(0,-.95,.22); d+=w.x(R(-90)).at(-36.62,5.1,0)
    m.add(d.part(),'decor')
if __name__=='__main__':
    R4_=lambda a:[[round(float(x),2),round(float(z),2)] for x,z in a]; bx=lambda x0,x1,z0,z1:[[x0,z0],[x1,z0],[x1,z1],[x0,z1]]; col=[]
    for s in (-1,1):
        f=lambda x0,x1,z0,z1:col.append(dict(poly=bx(x0,x1,min(s*z0,s*z1),max(s*z0,s*z1)),height=8))
        f(-45.75,-38.85,23.1,30.0); f(34.75,41.6,23.1,30.0); f(-38.9,-9.2,23.2,30.7); f(-6.8,34.9,23.2,30.7); f(-33.9,-9.2,1.6,7.7); f(-6.8,30.6,1.6,7.7)
    cc=[(x,s*32.12) for s in (-1,1) for x in [-38.9+2.97*i for i in range(11)]+[4.85+2.975*i for i in range(12)]]+[(x,s*33.2) for s in (-1,1) for x in (-5.9,-3.7,-.4,1.75)]+[(x,s*21.1) for s in (-1,1) for x in (-42.0,-39.0,-35.9,-32.9)]+[(-36.0,z) for z in (-6.8,-4.2,-1.5,1.5,4.2,6.8)]+[(37.9,-21.3+2.787*i) for i in range(16)]+[(x,z) for z in (-21.3,-15.8,-10.2,-4.8,-1.6,1.4,4.4,9.5,15.1,20.6) for x in (33.1,35.5)]
    ci=[(round(-2.05-28.65+4.0929*i,2),round(s*15.65+z,2)) for s in (-1,1) for i in range(15) for z in (-7.05,7.05)]+[(x,round(s*15.65+z,2)) for s in (-1,1) for x in (-34.65,30.35) for z in (-7.3,-2.45,2.45,7.3)]
    r=run('covent_market',build,[((-62,1.7,16),(-30,5,-2),66),((-31,1.75,18.5),(10,5.2,14.5),72),((-20,1.75,0),(20,4,0),70),((-20,1.7,47),(6,4,30),70),((-60,42,60),(0,3,0),56)],world=(830.4,0,-215.7),yaw=35.6,light=(2048,1024),near={'body':.5,'decor':.55,'lamps':.5,'err':.03},far={'*':.4,'err':.2},
      meta=dict(title='Covent Garden Market',collision=col,columns=dict(note='round columns [x,z]; granite radius 0.4 and iron radius 0.2',granite=[[round(a,2),round(b,2)] for a,b in cc],iron=[list(c) for c in ci]),nodes=dict(glass_shopfront='shop glazing',shop_back='painted shop interiors 0.5 m behind the glass; hide when dioramas are used',floor='paving at y=0.12 inside and under the colonnades',decor='Christmas decor',lamps='globe lamps',glass_roofs='roof glazing'),viewpoints=[dict(pos=[-62,1.7,16],look=[-30,5,-2]),dict(pos=[-31,1.75,18.5],look=[10,5.2,14.5]),dict(pos=[-20,1.75,0],look=[20,4,0])]))
    if r[0].light and r[0].lod==0: r[0].meta(shopfronts=[dict(s) for s in SHOPS])
