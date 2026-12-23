"""Elizabeth Tower (the clock tower of Westminster). Origin: ground centre. +Z faces the river, +X north. Stage heights and widths follow the open map's detailed model; everything else is drawn here.
Hands are separate nodes hand_hour_<side>, hand_minute_<side> (side = e, n, w, s) and point to twelve at rest."""
import sys; sys.path.insert(0,'lib')
from pipe import *; from core import *; from classical import *; from gothic import *; from decor import *; import classical, core
from PIL import Image,ImageDraw,ImageFont,ImageFilter
mat('tri_portland_et',(.60,.52,.385),.8); mat('tri_portland_et2',(.52,.445,.325),.82); mat('tri_slate_et',(.075,.085,.095),.5); mat('metal_et_iron',(.10,.115,.125),.45,.6); mat('paint_et_blue',(.012,.028,.075),.35); mat('paint_et_white',(.72,.70,.64),.5); mat('paint_et_red',(.40,.015,.02),.4)
mat('gold_et',(.86,.58,.20),.30,1.); mat('emit_window',emit=(1,.60,.26),strength=1.0); mat('emit_belfry',emit=(1,.72,.38),strength=.8); mat('emit_ayrton',emit=(1,.90,.66),strength=2.2)
S1,S2,SL,IR,BL,GO,DK='tri_portland_et','tri_portland_et2','tri_slate_et','metal_et_iron','paint_et_blue','gold_et','win_dark'
YC=56.0; RD_=3.5
def dial_png(N=1024):
    """opal glass dial with Roman numerals, minute ring and leaded tracery (drawn from scratch)"""
    k=2; n=N*k; c=n/2; im=Image.new('RGB',(n,n),(255,236,200)); d=ImageDraw.Draw(im); R_=n/2*.995; ink=(16,22,46); P=lambda r,a:(c+r*R_*math.sin(a),c-r*R_*math.cos(a)); ring=lambda r,w,col=ink:d.ellipse((c-r*R_,c-r*R_,c+r*R_,c+r*R_),outline=col,width=int(w*R_))
    yy,xx=np.mgrid[0:n,0:n]; q=np.hypot(xx-c,yy-c)/R_; a=np.asarray(im).astype(float)*(1.0-.20*np.clip(q,0,1)**2)[...,None]; im=Image.fromarray(a.astype(np.uint8)); d=ImageDraw.Draw(im)
    lead=(92,78,58)
    for i in range(60): t=i*math.pi/30; d.line((*P(.30,t),*P(.60,t)),fill=lead,width=int(.0035*R_))
    for r in (.36,.42,.48,.54): ring(r,.0045,lead)
    for i in range(12):          # rosette of petals in the middle
        t=i*math.pi/6; pts=[P(.04+.26*math.sin(u)**.8 if 0<u<math.pi else .04,t+.24*math.cos(u)) for u in np.linspace(.02,math.pi-.02,24)]; d.line(pts,fill=lead,width=int(.006*R_)); d.line((*P(.06,t+math.pi/12),*P(.30,t+math.pi/12)),fill=lead,width=int(.006*R_))
    ring(.30,.012); ring(.60,.014); ring(.875,.014); ring(1.,.028)
    for i in range(60):          # minute squares
        t=i*math.pi/30; w=.030 if i%5==0 else .0085; d.polygon([P(.885,t-w),P(.965,t-w*.92),P(.965,t+w*.92),P(.885,t+w)] if i%5==0 else [P(.885,t-w),P(.965,t-w),P(.965,t+w),P(.885,t+w)],fill=ink)
    f=ImageFont.truetype(FONTS[0],int(.245*R_))
    for i,s in enumerate(('XII','I','II','III','IV','V','VI','VII','VIII','IX','X','XI')):
        b=f.getbbox(s); w,h=b[2]-b[0],b[3]-b[1]; T_=Image.new('L',(w+20,h+20),0); ImageDraw.Draw(T_).text((10-b[0],10-b[1]),s,font=f,fill=255); W_=min(w,int(.37*R_)); T_=T_.resize((int((W_+20)*(1.0)),int(.235*R_)))
        t=i*math.pi/6; x,y=P(.738,t); T_=T_.rotate(-math.degrees(t),expand=True,resample=Image.BICUBIC); im.paste(Image.new('RGB',T_.size,ink),(int(x-T_.width/2),int(y-T_.height/2)),T_)
        for s2 in (-1,1): d=ImageDraw.Draw(im); d.line((*P(.61,t+math.pi/12),*P(.87,t+math.pi/12)),fill=lead,width=int(.005*R_))
    im=im.resize((N,N),Image.LANCZOS); p=f'{SCRT}/et_dial.png'; im.save(p); return p
def latin_png():
    p=f'{SCRT}/et_latin.png'; im=Image.new('RGB',(1792,64),(8,14,34)); d=ImageDraw.Draw(im); f=ImageFont.truetype(FONTS[0],40); s='DOMINE  SALVAM  FAC  REGINAM  NOSTRAM  VICTORIAM  PRIMAM'; b=f.getbbox(s); t=Image.new('L',(b[2]-b[0]+4,60),0); ImageDraw.Draw(t).text((2-b[0],30),s,font=f,fill=255,anchor='lm'); t=t.resize((1730,60)); im.paste(Image.new('RGB',t.size,(226,164,66)),(31,2),t); im.save(p); return p
mat('emit_dial',emit=(1,1,1),strength=1.75,tex=dial_png()); mat('paint_latin',(1,1,1),.4,tex=latin_png())
SQ=lambda h:rectp(2*h,2*h)
def four(p): return join([p.x(R(90*k)) for k in range(4)])
def shaft_face():
    """one face of the shaft between the corner piers, y 7..48.5; wall plane z=0"""
    o=Bag(); W=8.7; b=W/3; ys=[7.0,15.3,23.6,31.9,40.2,48.5]
    st=lambda h,win:pierce(rect(-W/2,0,W/2,h),[lancet(.82,h-1.7,(i-1)*b+s*.56,.55,None,3) for i in range(3) for s in (-1,1)],S1,0,.42,S2)
    s0=st(8.3,0)
    for k,y in enumerate(ys[:-1]):
        o+=s0.at(0,y,0)
        for i in range(3):       # slit windows on the stair and in the middle bay
            if (i==1 or (i+k)%2==0):
                for s in (-1,1): o+=flat(rect((i-1)*b+s*.56-.17,y+2.2,(i-1)*b+s*.56+.17,y+5.6),(),('emit_window' if (k*3+i*2+(s>0))%5==1 else DK),-.40 if not lod() else .03)
            if not lod():
                for s in (-1,1): o+=slab(.82,.16,.30,S1,(i-1)*b+s*.56,y+4.1,-.42)
        o+=quatband(-W/2,W/2,y+7.35,y+8.15,S1,12,.10,.05); o+=sweep(np.array(ST)*[1.25,1.15]+[0,y+8.05],[(-W/2,0),(W/2,0)],S1)
    for x in (-b/2,b/2):       # slim buttresses with set-offs
        o+=slab(.42,41.2,.34,S1,x,7.0,0)
        if not lod():
            for y in ys[1:]: o+=slab(.56,.45,.46,S1,x,y-.35,0)
    return o.part()
def corner(r,y0,y1,ys,top=True):
    """octagonal corner pier with sunk panels"""
    o=Bag(); f=2*r*np.tan(np.pi/8); p=plan(ngon(8,r))
    if lod(): return sweep([(0,y0),(0,y1)],p,S1,closed=True)
    for a,b in zip(ys,ys[1:]):
        one=pierce(rect(-f/2,a,f/2,b),[lancet(f*.50,(b-a)/2-.75,0,a+.45,None,2),lancet(f*.50,(b-a)/2-.75,0,(a+b)/2+.25,None,2)],S1,r,.10,S1)
        for k in range(8): o+=one.x(R(45*k))
    for y in ys[1:-1]: o+=sweep([(0,y-.10),(.16,y),(.16,y+.12),(0,y+.30)],p,S1,closed=True)
    return o.part()
def clock_face():
    """dial stage, wall plane z=0, y 48.5..60.5; between corner piers"""
    o=Bag(); W=10.9; w=W/2; F=4.25
    # corbelled base with shields, inscription
    o+=quatband(-w,w,48.75,50.25,S1,8,.14,.05); o+=sweep([(0,50.25),(.12,50.35),(.34,50.70),(.34,50.90),(.10,51.05),(0,51.10)],[(-w,0),(w,0)],GO if not lod() else S1)
    # stone surround, square frame, gilded spandrels, dial
    n=48 if not lod() else 16; t=np.linspace(0,2*np.pi,n+1)[:-1]; C=lambda r:np.column_stack([r*np.cos(t),YC+r*np.sin(t)])
    o+=flat(rect(-w,51.05,w,60.5),[rect(-F,YC-F,F,YC+F)],S1,0); fr=[(-F,YC-F),(F,YC-F),(F,YC+F),(-F,YC+F)]
    o+=reveal(np.array(fr),.30,GO,0); o+=flat(np.array(fr),[C(RD_+.10)],BL,-.30)
    o+=reveal(C(RD_+.10),.22,GO,-.30); q=t; 
    D=flat(C(RD_+.10),(),'emit_dial',-.52,t0=True); o+=D
    o+=lathe([(RD_+.04,-.16),(RD_+.10,-.06),(RD_+.26,-.02),(RD_+.34,-.10),(RD_+.34,-.24)],n,GO).x(R(90,'x')).at(0,YC,-.06) if not lod() else Part()
    if not lod():
        for i in range(n):      # beaded gilt rim
            if i%1==0: a=t[i]; o+=box(.16,.16,.10,GO,0,-.08,0).x(R(math.degrees(a)-90,'z')).at((RD_+.50)*np.cos(a),YC+(RD_+.50)*np.sin(a),-.28)
        for sx in (-1,1):
            for sy in (-1,1):   # leafy tracery in the corners
                cx,cy=sx*3.42,YC+sy*3.42; o+=lathe([(.62,0),(.70,.05),(.62,.10),(.54,.05),(.62,0)],16,GO).x(R(90,'x')).at(cx,cy,-.24); o+=flat(quatre(.44,cx,cy,4),(),GO,-.22); o+=flat(quatre(.17,cx,cy,3),(),'paint_et_red',-.20)
                for u,v in ((1.28,.30),(.30,1.28)): o+=flat(quatre(.30,cx-sx*u,cy+sy*(.42 if v<1 else -v+.0),3),(),GO,-.24) if False else Part()
                for ang,rr in ((20,1.15),(70,1.15)): x=cx-sx*rr*np.cos(np.radians(ang))*(1 if ang<45 else .55); y=cy-sy*rr*np.sin(np.radians(ang))*(1 if ang>45 else .55); o+=flat(quatre(.20,x+sx*.10,y+sy*.10,3),(),GO,-.24) if np.hypot(x,y-YC)>RD_+.55 else Part()
    for a,b,c_ in ((F,F+.34,GO),):      # moulded square frame
        o+=sweep([(0,0),(0,.16),(.16,.20),(.34,.10),(.34,0)],[(-F-.34,0),(F+.34,0)],GO).at(0,0,0) if False else Part()
        for s in (-1,1): o+=bar((s*(F+.16),YC-F-.3,.06),(s*(F+.16),YC+F+.3,.06),.30,.20,GO); o+=bar((-F-.3,YC+s*(F+.16),.06),(F+.3,YC+s*(F+.16),.06),.30,.20,GO)
    o+=tq(8.6,.31,'paint_latin',(0,0,1,1),0,51.13,.10); o+=bar((-4.35,51.285,.045),(4.35,51.285,.045),.10,.36,BL,ends=True)
    for s in (-1,1): o+=blind(s*4.95-.46 if s>0 else -5.41,s*4.95+.46 if s>0 else -4.49,51.8,60.2,S1,1,z=.04) if not lod() else Part()
    return o.part()
def hand(L,w,tail,z,m=BL):
    """pointed hand, twelve o'clock, wall plane z"""
    P=np.array([(-w*.55,-tail),(w*.55,-tail),(w*.75,-tail*.45),(w*.38,-.25),(w*.42,L*.10),(w*.62,L*.55),(w*.36,L*.78),(0,L),(-w*.36,L*.78),(-w*.62,L*.55),(-w*.42,L*.10),(-w*.38,-.25),(-w*.75,-tail*.45)])
    return panel(P,.07,m,back=True).at(z=z)+lathe([(.24,-.02),(.24,.10),(.10,.16),(0,.16)],12,m).x(R(90,'x')).at(z=z)
def belfry_face(w,y0,y1):
    n=7; s=2*w/n; hs=[lancet(s*.66,y1-y0-1.5,-w+s*(i+.5),y0+.45,None,4) for i in range(n)]; o=Bag(); o+=pierce(rect(-w,y0,w,y1),hs,S1,0,.55,None)
    if lod(): 
        for h in hs: o+=flat(h,(),'emit_belfry',.03)
        return o.part()
    o+=flat(rect(-w,y0,w,y1),(),'emit_belfry',-1.2)
    for i in range(n): x=-w+s*(i+.5); [o.__iadd__(slab(s*.66,.10,.30,IR,x,y0+.9+.52*k,-.50)) for k in range(5)]; o+=bar((x,y0+.45,-.35),(x,y1-1.4,-.35),.10,.12,S1)
    for i in range(n+1): o+=bar((-w+s*i,y0,.05),(-w+s*i,y1-.5,.05),.20,.24,S1)
    return o.part()
def lucarne(w=.95,h=1.0,g=.95,lit=False):
    o=Bag(); o+=panel([(-w/2,0),(w/2,0),(w/2,h),(0,h+g),(-w/2,h)],.10,IR); o+=flat(lancet(w*.55,h*1.0,0,.08),(),DK if not lit else 'emit_belfry',.12); o+=gable_roof(w*1.1,h,g,-1.3,.14,IR,.06); o+=quad((w/2,0,.1),(w/2,0,-1.0),(w/2,h,-1.0),(w/2,h,.1),IR); o+=quad((-w/2,0,-1.0),(-w/2,0,.1),(-w/2,h,.1),(-w/2,h,-1.0),IR)
    o+=finial(.62,GO,6).at(0,h+g,.04); return o.part()
def build(m):
    set_det(2); o=Bag(); ys=[7.0,15.3,23.6,31.9,40.2,48.5]
    # base
    b=plan(SQ(6.75)); o+=sweep([(.55,0),(.55,.7),(.42,.9),(.30,1.0),(.30,2.0),(.12,2.25),(0,2.3),(0,6.2)],b,S1,closed=True); o+=sweep(np.array(ST)*[1.8,1.6]+[0,6.2],b,S1,closed=True); o+=cap(b,6.7,S1)
    bf=pierce(rect(-5,2.6,5,6.0),[lancet(1.0,2.9,-4.2+1.2*i,2.8,None,3) for i in range(8)],S1,6.79,.12,S2); o+=four(bf)
    # shaft
    sf=shaft_face(); o+=four(sf.at(0,0,6.0)); c=corner(1.32,6.4,48.5,ys)
    for sx in (-1,1):
        for sz in (-1,1): o+=c.at(sx*5.25,0,sz*5.25)
    # clock stage
    cf=clock_face(); o+=four(cf.at(0,0,6.42)); p=plan(SQ(6.42)); o+=sweep([(-.42,47.7),(-.20,48.0),(-.05,48.4),(0,48.9)],p,S1,closed=True)
    c2=corner(1.15,48.3,60.5,[48.3,54.4,60.5]); sp=turret(.52,[60.4,60.9],S1,S1,1.3,2.2,.12,GO)
    for sx in (-1,1):
        for sz in (-1,1): o+=c2.at(sx*5.75,0,sz*5.75); o+=sweep([(-.75,46.6),(-.45,47.2),(-.10,47.9),(0,48.3)],plan(ngon(8,1.15)),S1,closed=True).at(sx*5.75,0,sz*5.75); o+=sp.at(sx*6.05,.6,sz*6.05)
    pr=plan(SQ(6.42)); o+=sweep([(0,59.75),(.10,59.85),(.16,60.0),(.55,60.45),(.55,60.75),(.35,60.95),(0,61.0)],pr,S1,closed=True); o+=sweep([(.56,60.50),(.60,60.55),(.60,60.68),(.56,60.72)],pr,GO,closed=True); o+=cap(SQ(6.6),61.0,'tri_lead')
    shield=panel(np.array([(-.20,.26),(-.20,-.08),(0,-.32),(.20,-.08),(.20,.26)]),.07,'paint_et_white')+bar((0,-.26,.085),(0,.24,.085),.09,.03,'paint_et_red')+bar((-.19,.05,.085),(.19,.05,.085),.09,.03,'paint_et_red')
    if not lod(): o+=four(join([shield.at(-3.9+1.3*i,60.12,6.62) for i in range(7)]))
    par=pierce(rect(-5.2,61.0,5.2,61.95),[quatre(.34,-5.2+.8*(i+.5),61.48,3) for i in range(13)],S1,0,.14,None) if not lod() else flat(rect(-5.2,61.0,5.2,61.95),(),S1,0)
    o+=four((par+slab(10.6,.12,.30,GO,0,61.95,-.2)).at(0,0,6.45))
    # belfry
    w=5.3; o+=four(belfry_face(w-.45,61.0,66.0).at(0,0,w)); c3=corner(.62,60.8,66.0,[60.8,66.0])
    for sx in (-1,1):
        for sz in (-1,1): o+=c3.at(sx*4.95,0,sz*4.95); o+=pinnacle(.62,1.1,1.9,S1,GO).at(sx*5.35,66.4,sz*5.35)
    pb=plan(SQ(w)); o+=sweep([(0,65.55),(.15,65.7),(.45,66.05),(.45,66.35),(.20,66.5),(-.3,66.55)],pb,S1,closed=True); o+=sweep([(.455,66.10),(.50,66.14),(.50,66.26),(.455,66.30)],pb,GO,closed=True)
    if not lod(): o+=four(cresting(10.6,.55,GO,.66).at(0,66.5,w+.2))
    # lower roof, slightly hollow, iron tiles with gilded hips and two rows of lucarnes
    H=[(5.15,66.4),(4.55,68.0),(3.85,70.3),(3.35,72.4),(3.08,74.0)]; ring=lambda h,y:np.array([(-h,y,h),(h,y,h),(h,y,-h),(-h,y,-h)]); o+=loft([ring(*q) for q in H],SL)
    for a,b_ in zip(H,H[1:]):
        for sx in (-1,1):
            for sz in (-1,1): o+=bar((sx*a[0],a[1],sz*a[0]),(sx*b_[0],b_[1],sz*b_[0]),.16,.16,GO) if not lod() else Part()
    if not lod():
        for y,h in ((69.2,4.17),(71.4,3.58)): o+=sweep([(.0,y-.08),(.07,y-.06),(.07,y+.06),(0,y+.08)],plan(SQ(h)),IR,closed=True)
    l1=lucarne(1.0,1.05,1.0); 
    o+=four(join([l1.at(x,67.1,4.95) for x in (-3.15,-1.05,1.05,3.15)])); o+=four(join([lucarne(.85,.85,.85).at(x,69.8,4.12) for x in (-2.0,0,2.0)]))
    # lantern stage, lit from inside
    o+=sweep([(0,73.8),(.30,74.1),(.42,74.3),(.42,74.55),(.10,74.7),(-.3,74.7)],plan(SQ(3.05)),IR,closed=True); o+=four((cresting(6.4,.8,GO,.5) if not lod() else flat(rect(-3.2,0,3.2,.7),(),GO)).at(0,74.6,3.3)); o+=cap(SQ(3.1),74.7,'tri_lead')
    n=5; wl=2.55; s=2*wl/n; hs=[lancet(s*.70,3.0,-wl+s*(i+.5),75.1,None,4) for i in range(n)]; f=pierce(rect(-wl,74.7,wl,79.0),hs,IR,0,.35,None)+(flat(rect(-wl+.3,74.9,wl-.3,78.6),(),'emit_ayrton',-.9) if not lod() else Part())
    if lod(): f=f+join([flat(h,(),'emit_ayrton',.03) for h in hs])
    else: f=f+join([bar((-wl+s*i,74.7,.05),(-wl+s*i,78.7,.05),.16,.18,GO) for i in range(n+1)])
    o+=four(f.at(0,0,wl)); o+=four((panel([(-.75,0),(.75,0),(0,1.9)],.12,IR)+flat(quatre(.30,0,.62,3),(),GO,.14)+finial(.8,GO,6).at(0,1.85,.06)).at(0,78.7,wl+.05)) 
    for sx in (-1,1):
        for sz in (-1,1): o+=pinnacle(.42,5.2,1.7,IR,GO).at(sx*2.75,74.7,sz*2.75)
    o+=sweep([(0,78.6),(.25,78.85),(.32,79.05),(0,79.25)],plan(SQ(wl)),IR,closed=True)
    # spire
    H=[(2.55,79.1),(2.05,81.2),(1.45,84.4),(.80,88.0),(.34,90.6)]; o+=loft([ring(*q) for q in H],SL)
    for a,b_ in zip(H,H[1:]):
        for sx in (-1,1):
            for sz in (-1,1): o+=bar((sx*a[0],a[1],sz*a[0]),(sx*b_[0],b_[1],sz*b_[0]),.13,.13,GO) if not lod() else Part()
    o+=four(lucarne(.8,.8,.8).at(0,80.6,2.25)); o+=four(lucarne(.55,.6,.6).at(0,84.0,1.55))
    o+=lathe([(.34,90.5),(.52,90.8),(.52,91.0),(.20,91.3),(.16,91.9),(.46,92.25),(.58,92.6),(.46,92.95),(.14,93.2),(.10,94.0),(.24,94.2),(.07,94.4),(.05,95.4),(0,96.0)],10,GO); 
    for a in (0,90): o+=bar((-.62,94.75,0),(.62,94.75,0),.09,.09,GO,ends=True).x(R(a))
    m.add(o.part(),'body')
    for k,(nm,a) in enumerate((('e',0),('n',90),('w',180),('s',-90))):
        z0=6.42-.40; dx=np.array([math.sin(math.radians(a)),0,math.cos(math.radians(a))])*z0; pv=(dx[0],YC,dx[2])
        m.add(hand(2.55,.36,.75,0.).x(R(a)).at(*pv),'hand_hour_'+nm,pivot=pv); m.add(hand(3.32,.24,1.15,.12).x(R(a)).at(*pv),'hand_minute_'+nm,pivot=pv)
    # floodlighting: warm from the ground and from the terraces of the tower
    for k in range(4):
        a=math.radians(90*k); u=np.array([math.sin(a),math.cos(a)]); v=np.array([u[1],-u[0]]); P=lambda r,s,y:(u[0]*r+v[0]*s,y,u[1]*r+v[1]*s)
        for s in (-1,1):
            m.flood(P(17,s*7,.6),P(6.2,s*2.5,14),.95,2550,70,.8,.4); m.flood(P(24,s*9,.8),P(6.2,s*2.0,34),.95,2550,36,.8,.5); m.flood(P(30,s*8,1.),P(6.4,s*1.0,52),.88,2550,24,.8,.5)
            m.flood(P(8.2,s*4.6,47.8),P(6.4,s*3.,57.5),.75,2550,100,.8,.3); m.flood(P(7.1,s*4.0,61.4),P(5.3,s*2.,64.5),.8,2550,110,.8,.2); m.flood(P(5.9,s*3.4,66.9),P(3.8,s*1.0,71.),.8,3800,110,.8,.2)
        m.flood(P(3.7,0,75.0),P(2.2,0,82),.8,3800,100,.8,.2); m.flood(P(7.6,0,57.0),P(6.4,0,60.4),.25,2700,150,.8,.6)
if __name__=='__main__':
    pl=[[-7.3,-7.3],[7.3,-7.3],[7.3,7.3],[-7.3,7.3]]
    run('elizabeth_tower',build,[((46,1.7,58),(0,46,0),88),((13,40,26),(0,56,0),50),((9,60,22),(0,70,0),62),((24,1.7,18),(0,18,0),80),((-6,75,15),(0,82,0),75),((150,20,300),(0,48,0),20)],world=(701.6,0,1040.0),yaw=83.7,light=(1024,512),rays=(10,16),far={'*':.5,'err':.12},near={'*':.8,'err':.01},
     meta=dict(title='Elizabeth Tower',collision=[dict(name='tower',poly=pl,height=96)],dial=dict(y=YC,radius=RD_,plane=6.42-.52,sides=dict(e=[0,0,1],n=[1,0,0],w=[0,0,-1],s=[-1,0,0])),nodes=dict(hands='hand_hour_* and hand_minute_*: pivot at the dial centre, pointing to twelve. For an angle a (clockwise, radians) set quaternion.setFromAxisAngle(side normal, -a), normals in dial.sides',emit_dial='lit dials',emit_ayrton='lantern above the belfry'),viewpoints=[dict(pos=[46,1.7,58],look=[0,46,0]),dict(pos=[338,1.7,-170],look=[0,48,0])]))
