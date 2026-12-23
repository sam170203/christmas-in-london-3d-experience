"""Street heritage kit: every item is a separately named node standing at the origin, front +Z."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'lib'))
from pipe import *; from classical import *; from sdf import *; from text import text
CB='/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf'; SB='/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'; CR='/usr/share/fonts/truetype/crosextra/Carlito-Regular.ttf'
mat('paint_red',(.42,.008,.012),.28,double=True); mat('paint_black',(.012,.012,.014),.32); mat('paint_cream',(.80,.74,.60),.4); mat('paint_grey',(.10,.11,.11),.45); mat('paint_green',(.012,.055,.03),.35); mat('metal_steel',(.45,.46,.48),.32,1.); mat('metal_brass',(.60,.42,.16),.3,1.)
mat('glass_pane',(.55,.62,.62),.05,0.,alpha=.16); mat('glass_lamp',(1,.93,.82),.12,0.,alpha=.22); mat('emit_sign',emit=(1,.90,.72),strength=2.2); mat('emit_lamp',emit=(1,.70,.38),strength=14.); mat('emit_gas',emit=(1,.62,.27),strength=9.)
mat('emit_belisha',emit=(1,.38,.02),strength=5.); mat('emit_heat',emit=(1,.16,.03),strength=7.); mat('emit_sig_red',emit=(1,.03,.02),strength=7.); mat('emit_sig_amber',emit=(1,.36,.02),strength=6.); mat('emit_sig_green',emit=(.05,1,.45),strength=6.); mat('emit_interior_lamp',emit=(1,.86,.62),strength=5.)
mat('emit_booth',emit=(1,.84,.60),strength=.42)
mat('paint_white_s',(.78,.78,.76),.35); mat('tri_wood_teak',(.24,.13,.06),.6); mat('metal_iron',(.022,.022,.025),.42,.5); mat('rubber',(.01,.01,.01),.8)
RD,BK,GO='paint_red','paint_black','gold_leaf'
def posters():
    from PIL import Image,ImageDraw,ImageFont
    import math,random; o=[]
    F=lambda s,f=SB: ImageFont.truetype(f,s)
    def base(c0,c1,W=512,H=768):
        im=Image.new('RGB',(W,H)); p=im.load(); 
        for y in range(H):
            t=y/H
            for x in range(W): v=1-.35*math.hypot(x/W-.5,t-.45); p[x,y]=tuple(int((a+(b-a)*t)*v) for a,b in zip(c0,c1))
        return im,ImageDraw.Draw(im)
    def mid(d,y,s,f,c,W=512): w=d.textlength(s,font=f); d.text(((W-w)/2,y),s,font=f,fill=c)
    random.seed(4)
    im,d=base((8,20,58),(30,60,120))          # winter ballet
    for i in range(260): x,y,r=random.random()*512,random.random()*768,random.random()**3*4+.6; d.ellipse((x-r,y-r,x+r,y+r),fill=(225,235,250))
    d.ellipse((130,150,382,402),fill=(240,240,225)); d.polygon([(256,215),(238,300),(170,340),(342,340),(274,300)],fill=(20,40,90)); d.ellipse((243,185,269,213),fill=(20,40,90)); d.line((256,340,250,440),fill=(20,40,90),width=9); d.line((262,335,330,395),fill=(20,40,90),width=8); d.line((250,235,175,170),fill=(20,40,90),width=7); d.line((262,235,345,190),fill=(20,40,90),width=7)
    mid(d,470,'THE SNOW',F(74),(250,240,215)); mid(d,545,'PALACE',F(74),(250,240,215)); mid(d,640,'A winter ballet in two acts',F(26),(210,220,240)); mid(d,690,'THE STRAND LYCEUM',F(28,CB),(255,205,120)); o.append(im)
    im,d=base((110,8,16),(50,2,8))            # carol concert
    for k in range(9): 
        y=60+k*42; w=20+k*22; d.polygon([(256,y-30),(256-w,y+34),(256+w,y+34)],fill=(14,84+k*4,48))
    d.polygon([(256,8),(264,30),(288,30),(268,44),(276,66),(256,52),(236,66),(244,44),(224,30),(248,30)],fill=(255,215,120))
    for i in range(70): k=random.random(); y=60+k*380; w=(20+k*200)*random.uniform(-.8,.8); d.ellipse((256+w-5,y-5,256+w+5,y+5),fill=random.choice([(255,220,130),(230,40,40),(255,255,255)]))
    mid(d,480,'Carols by',F(66),(255,238,205)); mid(d,548,'Candlelight',F(66),(255,238,205)); mid(d,640,'Every evening at six o’clock',F(27),(255,215,150)); mid(d,692,'ST ALDATE’S CHOIR',F(26,CB),(255,255,255)); o.append(im)
    im,d=base((245,232,205),(228,205,165))      # department store
    d.rectangle((24,24,488,744),outline=(120,20,24),width=5); mid(d,64,'Pemberton',F(76),(120,20,24)); mid(d,140,'& Lark',F(76),(120,20,24)); d.rectangle((156,290,356,490),fill=(130,18,24)); d.rectangle((240,290,272,490),fill=(232,190,96)); d.rectangle((156,374,356,404),fill=(232,190,96)); d.ellipse((190,240,256,300),outline=(232,190,96),width=14); d.ellipse((256,240,322,300),outline=(232,190,96),width=14)
    mid(d,540,'Gifts worth the wrapping',F(36),(60,30,24)); mid(d,640,'OPEN LATE UNTIL CHRISTMAS EVE',F(23,CB),(60,30,24)); mid(d,680,'Piccadilly · London',F(26),(120,20,24)); o.append(im)
    W=Image.new('RGB',(1536,768)); [W.paste(i,(k*512,0)) for k,i in enumerate(o)]; f=TMP+'/posters.png'; W.save(f); return f
PF=posters(); mat('emit_poster',emit=(1,1,1),strength=1.3,tex=PF); mat('poster_paper',(.9,.9,.9),.5,tex=PF)
def pquad(w,h,k,m,z=0.,y=0.):
    p=quad((-w/2,y,z),(w/2,y,z),(w/2,y+h,z),(-w/2,y+h,z),m,t0=True); p.T0=p.T0*[1/3,1]+[k/3,0]; return p
def smooth(P,k=3):
    """Catmull-Rom"""
    P=np.asarray(P,float); Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); o=[]
    for i in range(1,len(Q)-2):
        for t in np.arange(k)/k: a,b,c,d=Q[i-1:i+3]; o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(o+[P[-1]])
def crown(w,m,d=.012):
    """simple royal crown relief, width w"""
    o=Bag(); o+=panel([(-.5*w,0),(.5*w,0),(.52*w,.14*w),(-.52*w,.14*w)],d,m); a=np.linspace(0,np.pi,9); 
    for s in (-1,1): t=np.linspace(0,np.pi/2,6); o+=tube(np.column_stack([s*(.47*w-.02*w)*np.cos(t)**.7,.14*w+.52*w*np.sin(t)*(1-.12*np.sin(2*t)),np.full(6,d*.6)]),.045*w,5,m)
    o+=tube([(0,.14*w,d*.6),(0,.66*w,d*.6)],.04*w,5,m); o+=sphere(.075*w,8,m).at(0,.74*w,d*.6); o+=panel([(-.03*w,.80*w),(.03*w,.80*w),(.03*w,.98*w),(-.03*w,.98*w)],d,m); o+=panel([(-.09*w,.86*w),(.09*w,.86*w),(.09*w,.92*w),(-.09*w,.92*w)],d,m)
    for x in (-.36,-.12,.12,.36): o+=sphere(.05*w,6,m).at(x*w,.16*w,d*.8)
    return o.part()
def phone(k2=False):
    """K6 (2.51 m, margin lights) / K2 (2.74 m, equal panes)"""
    o=Bag(); W,H=(1.02,2.74) if k2 else (.90,2.51); hw=W/2; nr=6 if k2 else 8; cols=[-1/3*.31*2*.5*2,1/3*.31*2*.5*2]; aw=.335 if k2 else .315; y0,y1=(.36,2.06) if k2 else (.30,1.93); cols=[-aw/3,aw/3] if k2 else [-aw*.62,aw*.62]
    yf=y1+.09; ytop=yf+.17        # fascia
    o+=prism(core_ch(rectp(W+.05,W+.05),.02),0,.10,BK if not k2 else RD,.012); 
    for k in range(4):
        F=Bag(); back=(k==2)
        hole=[(-aw,y0),(aw,y0),(aw,y1),(-aw,y1)]; e=.022
        F+=flat([(-hw+e,.10),(hw-e,.10),(hw-e,ytop),(-hw+e,ytop)],[] if back else [hole],RD,hw)
        F+=quad((hw-e,.10,hw),(hw,.10,hw-e),(hw,ytop,hw-e),(hw-e,ytop,hw),RD)   # chamfered corner post
        if not back:
            r=[(aw,y0),(aw,y1),(-aw,y1),(-aw,y0)]; F+=around(r,mould(('l',-.0,0),('l',0,.012),('l',-.014,.0),('l',0,-.014),('l',-.014,0),('l',0,-.014),('l',-.012,0),('l',0,-.02))[::-1]*[1,1],RD,hw,closed=True)
            z=hw-.035
            for x in cols: F+=slab(.020,y1-y0,.022,RD,x,y0,z,sides='LR')
            for j in range(1,nr): F+=slab(2*aw,.020,.022,RD,0,y0+(y1-y0)*j/nr-.01,z,sides='TB')
            F+=quad((-aw,y0,z+.006),(aw,y0,z+.006),(aw,y1,z+.006),(-aw,y1,z+.006),'glass_pane')
            for x0,x1 in ((-aw,-aw+.03),(aw-.03,aw)): F+=slab(x1-x0,y1-y0,.02,RD,(x0+x1)/2,y0,z,sides='LR')
            F+=quad((aw,y0,-hw+.5),(-aw,y0,-hw+.5),(-aw,y0-.0,-hw+.5),(aw,y0,-hw+.5),RD) if False else Part()
        # lower panel mould + telephone fascia
        if not back:
            F+=around([(aw-.03,.16),(aw-.03,y0-.05),(-aw+.03,y0-.05),(-aw+.03,.16)],[(0,0),(0,.01),(.018,.01),(.018,0)],RD,hw,closed=True)
        F+=around([(aw+.02,yf),(aw+.02,yf+.115),(-aw-.02,yf+.115),(-aw-.02,yf)],mould(('l',0,.014),('l',.018,0),('l',0,-.014)),RD,hw,closed=True)
        F+=quad((-aw-.02,yf,hw+.003),(aw+.02,yf,hw+.003),(aw+.02,yf+.115,hw+.003),(-aw-.02,yf+.115,hw+.003),'emit_sign'); F+=text('TELEPHONE',.058,BK,CB,w=.56,track=1.12).at(0,yf+.0575,hw+.006)
        F+=crown(.13 if not k2 else .15,GO,.012).at(0,ytop+.064,hw+.008)
        if not back: F+=flat([(-hw+.05,.10),(hw-.05,.10),(hw-.05,ytop),(-hw+.05,ytop)],[hole],RD,hw-.045)
        o+=F.x(R(90*k))
    # cornice then sail dome whose faces make the segmental pediments
    o+=sweep(mould(('l',.012,0),('l',0,.016),('ov',.022,.02),('l',0,.014),('l',-.034,.004))+[0,ytop],plan(core_ch(rectp(W,W),.02)),RD,closed=True)
    yb=ytop+.054; n=12 if not lod() else 4; u=np.linspace(-hw,hw,n+1); X,Z=np.meshgrid(u,u[::-1]); rise=H-yb; drop=rise-.035; RR=(2*hw*hw+drop**2)/(2*drop); Y=H-RR+np.sqrt(RR*RR-X*X-Z*Z)
    o+=grid(np.dstack([X,Y,Z]),RD)
    for k in range(4):
        a=np.column_stack([u,np.full(n+1,yb-.002),np.full(n+1,hw)]); b=np.column_stack([u,H-RR+np.sqrt(RR*RR-u*u-hw*hw),np.full(n+1,hw)]); o+=grid(np.stack([a,b]),RD).x(R(90*k)); 
        c=b+[0,.022,.018]; o+=grid(np.stack([b-[0,.03,0],b+[0,-.03,.018],c,b+[0,.022,-.02]]),RD).x(R(90*k))
    # inside: back board, instrument, floor, ceiling light, shelf
    i=hw-.05; o+=quad((-i,.12,-i),(i,.12,-i),(i,ytop,-i),(-i,ytop,-i),'emit_booth'); o+=cap(rectp(2*i,2*i),.12,'paint_grey'); o+=cap(rectp(2*i,2*i),ytop,'emit_booth',down=True); o+=box(.30,.02,.30,'emit_interior_lamp',0,ytop-.03,0,bottom=True)
    o+=box(.34,.62,.10,BK,.05,1.02,-i+.05,.012,bottom=True); o+=box(.18,.10,.05,'metal_steel',.10,1.42,-i+.12,bottom=True); o+=box(.16,.16,.02,'metal_steel',.08,1.20,-i+.11,bottom=True); o+=tube([(-.10,1.52,-i+.15),(-.10,1.60,-i+.17),(-.10,1.40,-i+.17),(-.10,1.33,-i+.15)],[.03,.018,.018,.03],8,BK)
    o+=tube([(-.10,1.33,-i+.15),(-.14,1.0,-i+.2),(-.05,.92,-i+.18),(.0,1.05,-i+.1)],.008,5,'metal_steel'); o+=box(.62,.02,.22,'paint_grey',0,.90,-i+.11,.0,bottom=True); o+=text('CALLS',.03,'paint_white_s',CB).at(.05,1.58,-i+.104)
    o+=tube([(aw+.035,1.16,hw),(aw+.035,1.17,hw+.03),(aw+.035,1.32,hw+.03),(aw+.035,1.33,hw)],.008,6,'metal_steel')
    return o.part()
def pillar_box():
    o=Bag(); r=.235; o+=lathe([(r+.035,0),(r+.035,.13),(r+.015,.15),(r,.17)],32,BK); o+=lathe([(r,.17),(r,1.30),(r+.012,1.305),(r+.02,1.32),(r+.012,1.335)],32,RD)
    o+=lathe(mould(('l',.02,0),('l',0,.02),('ov',.04,.03),('l',0,.03),('l',.0,.0),('l',-.02,.02),('cv',-.10,.045))+[r+.012,1.335],32,RD); y=1.335+.145; o+=lathe([(r-.048,y),(r-.09,y+.03),(r-.15,y+.05),(0,y+.062)],32,RD)
    for i in range(32): o+=box(.018,.022,.012,RD,0,1.392,r+.071,bottom=True).x(R(i*360/32))
    def cyl(p,rr=r): return p.warp(lambda V:np.column_stack([(rr+V[:,2])*np.sin(V[:,0]/rr),V[:,1],(rr+V[:,2])*np.cos(V[:,0]/rr)]))
    def gp(w,h,x,y,z,m,n=8): u=np.linspace(x-w/2,x+w/2,n+1); return grid(np.stack([np.column_stack([u,np.full(n+1,y),np.full(n+1,z)]),np.column_stack([u,np.full(n+1,y+h),np.full(n+1,z)])]),m)
    dw=.36; 
    for (a,b,c,d) in ((-dw/2,.30,.012,.80),(dw/2,.30,.012,.80)): o+=cyl(gp(c,d,a,b,.004,BK,1))
    for yy in (.30,1.09): o+=cyl(gp(dw,.010,0,yy,.004,BK))
    o+=cyl(gp(.16,.20,-.02,.80,.006,'paint_white_s')); o+=cyl(gp(.13,.012,-.02,.955,.008,RD)); 
    for k in range(5): o+=cyl(gp(.12,.006,-.02,.83+k*.022,.008,BK))
    o+=cyl(text('POST',.052,GO,SB).at(0,1.245-.02,.006)); o+=cyl(crown(.10,GO,.006).at(0,.56,.003)); 
    # aperture with hood
    o+=cyl(gp(.25,.052,0,1.135,.003,'rubber')); 
    for s,yy in ((1,1.187),(-1,1.119)): u=np.linspace(-.145,.145,10); P=np.stack([np.column_stack([u,np.full(10,yy+a),np.full(10,b)]) for a,b in ((0,0),(-.0,.028),(.016,.028),(.022,0))]); o+=cyl(grid(P,RD))
    for x in (-.135,.135): o+=cyl(slab(.02,.05,.024,RD,x,1.135,0))
    o+=cyl(tube([(.12,.72,.012),(.12,.76,.012)],.012,8,'metal_brass')); return o.part()
def flutes(r0,r1,y0,y1,n,m,d=.10):
    if lod(): return lathe([(r0,y0),(r1,y1)],12,m)
    k=3; A=np.linspace(0,2*np.pi,n*k+1); w=1-d*np.array([0 if i%k==0 else 1 for i in range(n*k+1)]); ys=[(y0,r0,0),(y0+.03,r0,1),(y1-.03,r1,1),(y1,r1,0)]; P=np.array([np.column_stack([r*(1+(w-1)*q)*np.sin(A),np.full(len(A),y),r*(1+(w-1)*q)*np.cos(A)]) for y,r,q in ys]); return grid(P,m)
def lamp_regent():
    """tall twin-arm standard, 8.3 m"""
    I='metal_iron'; o=Bag(); o+=prism(core_ch(rectp(.72,.72),.08),0,.16,I,.02); o+=sweep(mould(('l',0,.50),('cy',-.05,.08),('l',0,.05),('l',.02,0),('l',0,.04),('cv',-.10,.12)),plan(ngon(8,.33)),I,closed=True); o[-1]=o[-1].at(y=.16)
    for k in range(4): o+=panel([(-.09,.24),(.09,.24),(.09,.58),(-.09,.58)],.012,I,bev=.006).at(z=.305).x(R(90*k)); o+=crown(.10,GO,.01).at(0,.36,.318).x(R(90*k))
    o+=lathe(mould(('l',0,.04),('to',0,.08),('l',-.02,0),('l',0,.10),('cv',-.05,.18),('l',.02,0),('to',0,.06),('l',-.02,.0))+[.205,.95],20,I); o+=lathe([(.175,1.17),(.18,1.19),(.18,1.21),(.17,1.23)],20,GO)
    o+=flutes(.13,.10,1.40,4.2,12,I); o+=lathe(mould(('l',.02,0),('to',0,.06),('l',-.01,0),('l',0,.05),('ov',.05,.07),('l',0,.03),('cv',-.08,.10))+[.10,4.2],20,I); o+=lathe([(.135,4.255),(.142,4.27),(.142,4.29),(.135,4.305)],20,GO)
    o+=flutes(.082,.06,4.50,6.9,10,I); o+=lathe(mould(('l',.02,0),('to',0,.05),('ov',.04,.07),('l',0,.04),('cv',-.06,.10))+[.06,6.9],16,I)
    o+=lathe([(.05,7.15),(.042,7.9),(.07,7.95),(.07,7.99),(.03,8.05),(.055,8.13),(.03,8.22),(.0,8.36)],14,I); o+=lathe([(.072,7.95),(.08,7.97),(.072,7.99)],14,GO)
    for s in (-1,1):
        t=np.linspace(0,1,15); A=np.column_stack([.05+1.20*np.sin(t*np.pi/2)**.9,7.05+.62*np.sin(t*np.pi*.72)**1.0,0*t]); o+=tube(A*[s,1,1],.036*(1-.35*t),8,I)
        for (cx,cy,rr,tn,fl) in ((.36,7.22,.17,1.6,1),(.78,7.42,.12,1.5,-1)): 
            a=np.linspace(0,tn*2*np.pi,20); q=rr*(1-.82*a/a[-1]); o+=tube(np.column_stack([s*(cx+q*np.cos(a*fl+np.pi/2*fl)),cy+q*np.sin(a*fl+np.pi/2*fl),0*a]),.015,5,I)
        e=A[-1]; L=Bag(); y=-.10
        L+=tube([(0,0,0),(0,y,0)],.022,8,I); L+=lathe([(.03,y),(.06,y-.03),(.075,y-.09),(.20,y-.15),(.235,y-.19),(.235,y-.215)][::-1],20,I); L+=lathe([(.24,y-.205),(.247,y-.195),(.24,y-.185)],20,GO); a=np.linspace(0,np.pi*.5,8); L+=lathe(np.column_stack([.21*np.sin(a),y-.215-.26*np.cos(a)]),20,'emit_lamp'); L+=lathe([(0,y-.53),(.018,y-.51),(.022,y-.49),(0,y-.47)],8,GO); o+=L.at(s*e[0],e[1]+.02,0)
    for k in range(8): o+=leaf(.20,.055,.175,.15,I,.2,q=.5).at(0,1.17-.02,0,ry=45*k)
    return o.part()
def lantern(w,h,m='metal_iron'):
    """four-sided tapered gas lantern; base centre at origin"""
    o=Bag(); b,t=w*.30,w*.5; hb=.04; o+=box(2*b+.05,.035,2*b+.05,m,0,0,0,.006,bottom=True)
    c=lambda r,y:[(r*x,y,r*z) for x,z in ((-1,1),(1,1),(1,-1),(-1,-1))]
    lo,hi=c(b,hb),c(t,h)
    for i in range(4):
        o+=bar(lo[i],hi[i],.022,.022,m); o+=bar(lo[i],lo[(i+1)%4],.02,.024,m); o+=bar(hi[i],hi[(i+1)%4],.028,.03,m); o+=quad(lo[i],lo[(i+1)%4],hi[(i+1)%4],hi[i],'glass_lamp')
        ml=(np.array(lo[i])+lo[(i+1)%4])/2; mh=(np.array(hi[i])+hi[(i+1)%4])/2; o+=bar(ml*.35+mh*.65+(np.array(lo[i])-ml)*0,mh,.012,.012,m)
    r1=c(t*1.10,h+.015); r2=c(t*.42,h+.20); o+=loft([r1,r2],m,capb=False); o+=box(2*t*1.08,.03,2*t*1.08,m,0,h-.005,0,.0,bottom=True); o+=box(t*.9,.10,t*.9,m,0,h+.19,0); r3=c(t*.62,h+.29); r4=c(t*.10,h+.38); o+=loft([r3,r4],m,capb=True); o+=lathe([(.02,h+.37),(.035,h+.40),(.02,h+.43),(0,h+.50)],8,m)
    for i in range(4): p=np.array(r1[i]); o+=lathe([(.012,0),(.02,.03),(0,.07)],6,m).at(*p)
    for x,z in ((-.045,0),(.045,0),(0,.045)): o+=lathe([(.012,h*.45),(.026,h*.50),(.028,h*.58),(.010,h*.68),(0,h*.70)],8,'emit_gas').at(x,0,z)
    o+=tube([(0,hb,0),(0,h*.42,0)],.012,6,'metal_brass'); o+=box(.13,.015,.10,'metal_brass',0,h*.42,0,bottom=True); return o.part()
def lamp_lantern():
    """Covent Garden gas-lantern style, 3.7 m"""
    I='metal_iron'; o=Bag(); o+=prism(ngon(8,.22),0,.10,I,.015); o+=sweep(mould(('l',0,.38),('cy',-.03,.06),('to',0,.05),('cv',-.05,.10)),plan(ngon(8,.175)),I,closed=True).at(y=.10); o+=flutes(.085,.062,.69,2.35,10,I); o+=lathe(mould(('l',.012,0),('to',0,.04),('l',0,.02),('ov',.03,.05),('l',0,.02),('cv',-.05,.08))+[.062,2.35],16,I); o+=lathe([(.03,2.55),(.026,2.80),(.05,2.84),(.05,2.86)],12,I)
    o+=tube([(-.34,2.62,0),(.34,2.62,0)],.016,8,I); [o.append(sphere(.028,8,I).at(s*.35,2.62,0)) for s in (-1,1)]
    for k in range(4): a=np.radians(45+90*k); c,s=np.cos(a),np.sin(a); t=np.linspace(0,1,7); o+=tube(np.column_stack([c*(.03+.16*np.sin(t*np.pi/2)),2.66+.20*t,s*(.03+.16*np.sin(t*np.pi/2))]),.010,5,I)
    o+=lantern(.46,.52).at(y=2.86); return o.part()
def fish():
    """one dolphin/sturgeon wound round a column (radius .16): head down on the base, tail up"""
    t=np.linspace(0,1,15); a=-.5+t*4.4; r=.255-.075*t+.10*(1-t)**6; y=.16+1.36*t**1.05; P=np.column_stack([r*np.sin(a),y,r*np.cos(a)]); rad=.135*(1-t)**.75*(1+.25*np.sin(np.pi*np.clip(t*2.5,0,1)))+.022; head=P[0]; fw=np.array([np.sin(a[0]-1.1),-.25,np.cos(a[0]-1.1)]); fw/=np.linalg.norm(fw); out=np.array([np.sin(a[0]),0,np.cos(a[0])]); top=np.cross(np.cross(fw,[0,1,0]),fw)
    def f(p):
        d=chain(p,P.tolist(),rad.tolist(),.03); h=head+fw*.02
        d=smin(d,ell(p,h+top*.015,(.155,.155,.155)),.05); d=smin(d,cap2(p,h+fw*.10+top*.03,h+fw*.26+top*.055,.085,.055),.04); d=smin(d,cap2(p,h+fw*.08-top*.055,h+fw*.21-top*.075,.055,.040),.03)
        side=np.cross(fw,top)
        for s in (-1,1): d=smin(d,ell(p,h+fw*.09+top*.085+side*s*.085,(.030,)*3),.012); d=smin(d,cap2(p,h+fw*.03+top*.12+side*s*.06,h+fw*.14+top*.105+side*s*.09,.022,.018),.02); d=smin(d,ell(p,h-fw*.13+side*s*.13-top*.03,(.05,.10,.05)),.04)
        # scales + dorsal fin
        e=np.linalg.norm(p[...,None,:]-P[None],axis=-1); i=np.argmin(e,-1); ang=np.arctan2(p[...,0],p[...,2]); d=d-.0035*np.sin(ang*44+(i%2)*3)*np.sin(p[...,1]*75)*(t[i]>.12)
        for j in range(3,12): q=P[j]*1.0; o=np.array([np.sin(a[j]),0,np.cos(a[j])]); d=smin(d,ell(p,q+o*(rad[j]+.012),(.035,.055,.035)),.03)
        T=P[-1]; tn=(P[-1]-P[-3]); tn/=np.linalg.norm(tn); sd=np.array([np.sin(a[-1]),0,np.cos(a[-1])])
        for s in (-1,1): d=smin(d,chain(p,[T-tn*.03,T+tn*.10+sd*s*.08+sd*.05,T+tn*.20+sd*s*.17+sd*.06],[.028,.035,.012],.02),.03)
        return d
    return sculpt(f,(-.62,-.12,-.62),(.62,1.95,.62),.014,600 if lod() else 4200,'metal_iron',e=.006)
def lamp_dolphin():
    """Embankment standard: two entwined fish, fluted shaft, globe and crown; 3.55 m, meant for the river parapet or the pavement"""
    I='metal_iron'; o=Bag(); o+=prism(core_ch(rectp(.98,.98),.10),0,.12,I,.02); o+=lathe([(.46,.12),(.46,.16),(.40,.20),(.34,.22),(.30,.30),(.20,.34)],24,I); o+=lathe([(.462,.13),(.47,.14),(.462,.15)],24,GO); f=fish(); o+=f.at(y=.14); o+=f.at(y=.14,ry=180)
    o+=lathe([(.17,.30),(.14,.8),(.11,1.6),(.095,1.7)],16,I); o+=lathe(mould(('l',.02,0),('to',0,.05),('l',-.01,0),('l',0,.03),('cv',-.03,.06))+[.095,1.70],18,I); o+=flutes(.078,.058,1.82,2.62,10,I); o+=lathe(mould(('l',.015,0),('to',0,.04),('ov',.05,.07),('l',0,.03),('cv',-.05,.06))+[.058,2.62],18,I); o+=lathe([(.072,2.63),(.095,2.65),(.072,2.67)],18,GO)
    for k in range(6): o+=leaf(.15,.05,.06,.12,I,.25,q=.5).at(0,2.72,0,ry=60*k)
    o+=lathe([(.06,2.80),(.13,2.86),(.15,2.90),(.14,2.92)],18,I); a=np.linspace(-np.pi*.43,np.pi*.46,12); o+=lathe(np.column_stack([.235*np.cos(a),3.12+.235*np.sin(a)]),22,'emit_lamp')
    o+=lathe([(.075,3.32),(.08,3.36),(.05,3.39),(.045,3.42)],14,I); 
    for k in range(4): t=np.linspace(0,1,6); o+=tube(np.column_stack([.055*np.sin(t*np.pi)*1.1+.0*t+.02*(1-t),3.40+.13*t,0*t]),.010,5,GO).x(R(90*k))
    o+=sphere(.022,8,GO).at(0,3.55,0); 
    for k in range(3): 
        t=np.linspace(-.42*np.pi,.44*np.pi,9); o+=tube(np.column_stack([.243*np.cos(t),3.12+.243*np.sin(t),0*t]),.007,4,I).x(R(120*k+30))
    return o.part()
def bench():
    W='tri_wood_teak'; I='metal_iron'; o=Bag(); L=1.80
    for i in range(5): z=.42-.09*i-.02; y=.43-.012*(4-i)*0-.006*i; o+=cbox(L,.028,.072,W,0,y,z-.02,.006,bottom=True)
    for i in range(5): y=.55+.085*i; z=-.045-.030*i; o+=cbox(L,.070,.026,W,0,0,0,.006,bottom=True).at(0,y,z,rx=-17)
    for s in (-1,0,1):
        x=s*(L/2-.10); q=[(x,0,.42),(x,.20,.40),(x,.42,.40)]; o+=bar((x,.42,.44),(x,.41,-.02),.045,.04,I); o+=bar((x,.40,-.02),(x,.96,-.21),.045,.035,I,up=(0,0,1)); t=np.linspace(0,1,8)
        o+=tube(np.column_stack([0*t+x,.41-.41*t,.40+.05*np.sin(t*np.pi*2)]),.022,8,I); o+=tube(np.column_stack([0*t+x,.41-.41*t,-.02-.18*t+.05*np.sin(t*np.pi*2)]),.022,8,I)
        for z in (.40,-.20): o+=box(.07,.02,.10,I,x,0,z)
        if s: o+=tube(np.column_stack([0*t+x,.66+.035*np.sin(t*np.pi),-.10+.50*t]),.020,8,I); a=np.linspace(0,2.6*np.pi,16); r=.07*(1-.75*a/a[-1]); o+=tube(np.column_stack([0*a+x,.59+r*np.cos(a),.40+r*np.sin(a)]),.015,6,I); o+=tube([(x,.42,.33),(x,.66,.36)],.016,6,I)
    return o.part()
def bollard():
    I=BK; o=Bag(); o+=lathe([(.15,0),(.15,.06),(.13,.09),(.12,.16),(.125,.18),(.115,.20)],24,I); o+=flutes(.105,.085,.20,.70,12,I,.09); o+=lathe([(.085,.70),(.105,.72),(.105,.75),(.09,.77),(.088,.79)],24,I); o+=lathe([(.088,.79),(.084,.88)],24,'paint_white_s'); o+=lathe([(.084,.88),(.105,.90),(.108,.93),(.09,.95),(.075,.97),(.09,1.0),(.085,1.045),(.05,1.075),(0,1.085)],24,I); return o.part()
def litter_bin():
    o=Bag(); r=.27; o+=lathe([(r+.03,0),(r+.03,.05),(r,.07),(r,.86),(r+.015,.88)],28,BK)
    for y in (.16,.76): o+=lathe([(r+.002,y),(r+.012,y+.006),(r+.012,y+.024),(r+.002,y+.03)],28,GO)
    for k in range(28): o+=box(.018,.52,.008,BK,0,.21,r+.004).x(R(k*360/28))
    for k in range(4): a=np.radians(45+90*k); o+=box(.05,.26,.05,BK,0,.86,r-.02).x(R(45+90*k)); 
    o+=lathe([(r-.03,.86),(r-.06,.80),(0,.80)],24,'rubber'); o+=lathe([(r+.03,1.10),(r+.035,1.13),(r+.0,1.17),(r-.10,1.225),(.03,1.25),(0,1.252)],28,BK); o+=lathe([(0,1.10),(r+.03,1.10)][::-1],28,BK).flip() if False else cap(ngon(28,r+.03),1.10,BK,down=True); o+=text('LITTER',.055,GO,CB).warp(lambda V:np.column_stack([(r+.011)*np.sin(V[:,0]/r),V[:,1]+.55,(r+.011)*np.cos(V[:,0]/r)])); return o.part()
def finger_post():
    o=Bag(); o+=lathe([(.11,0),(.11,.10),(.085,.14),(.075,.42),(.085,.45),(.06,.50),(.045,.55),(.045,3.0),(.06,3.02),(.06,3.06),(.03,3.09),(.05,3.15),(.03,3.21),(0,3.28)],16,BK); o+=lathe([(.062,3.03),(.068,3.04),(.062,3.05)],16,GO)
    for i,(s,a) in enumerate((('Covent Garden',12),('Trafalgar Square',118),('Piccadilly Circus',205),('River Thames',300))):
        y=2.86-.15*i; L=1.02; P=Bag(); P+=panel([(.05,-.058),(L-.07,-.058),(L,0),(L-.07,.058),(.05,.058)],.028,BK,bev=.004,back=True).at(z=-.014); P+=text(s,.052,'paint_white_s',CB,w=.80).at(.49,0,.0165); P+=text(s,.052,'paint_white_s',CB,w=.80).at(-.49,0,.0165).x(R(180)); P+=lathe([(.052,-.07),(.06,-.06),(.06,.06),(.052,.07)],14,BK); o+=P.at(0,y,0,ry=a)
    return o.part()
def traffic_signal():
    o=Bag(); r=.057; o+=lathe([(.09,0),(.09,.03),(r,.06),(r,3.55),(r+.01,3.56),(r+.01,3.60),(0,3.63)],16,BK)
    def head(): 
        h=Bag(); H=1.02; W=.36; h+=panel([(-W/2-.10,-.10),(W/2+.10,-.10),(W/2+.10,H+.10),(-W/2-.10,H+.10)],.012,BK,back=True); h+=panel([(-W/2-.10,-.10),(W/2+.10,-.10),(W/2+.10,H+.10),(-W/2-.10,H+.10)],.004,'paint_white_s',holes=[[(-W/2-.075,-.075),(W/2+.075,-.075),(W/2+.075,H+.075),(-W/2-.075,H+.075)]]).at(z=.012); h+=panel(core_ch([(-W/2,0),(W/2,0),(W/2,H),(-W/2,H)],.05),.14,BK,bev=.015).at(z=.012); h+=box(W*.8,H*.9,.12,BK,0,.05,-.06)
        for j,m in enumerate(('emit_sig_green','emit_sig_amber','emit_sig_red')):
            y=.17+.34*j; a=np.linspace(0,np.pi/2,5); h+=lathe(np.column_stack([.10*np.cos(a),.035*np.sin(a)]),20,m).x(T(0,y,.154)@R(90,'x')); h+=lathe([(.105,0),(.115,.012),(.105,.018)],20,BK).x(T(0,y,.15)@R(90,'x'))
            t=np.radians(np.linspace(-115,115,13)); P=np.stack([np.column_stack([.118*np.sin(t),y+.118*np.cos(t),0*t+.15]),np.column_stack([.114*np.sin(t),y+.114*np.cos(t),.15+.19*np.clip(np.cos(t*.62),.25,1)]),np.column_stack([.106*np.sin(t),y+.106*np.cos(t),.15+.19*np.clip(np.cos(t*.62),.25,1)]),np.column_stack([.108*np.sin(t),y+.108*np.cos(t),0*t+.15])]); h+=grid(P,BK,flip=True)
        return h.part()
    o+=head().at(0,2.42,.10); o+=box(.06,.05,.10,BK,0,2.62,.06,bottom=True); o+=box(.06,.05,.10,BK,0,3.22,.06,bottom=True)
    o+=box(.16,.30,.11,'paint_cream',0,1.0,.10,.015,bottom=True); o+=text('WAIT',.028,'emit_sig_amber',CB).at(0,1.23,.1565); o+=lathe([(.028,0),(.028,.012),(0,.016)],12,'metal_steel').x(T(0,1.08,.155)@R(90,'x')); return o.part()
def belisha():
    o=Bag(); r=.05; o+=lathe([(.10,0),(.10,.02),(.06,.03)],16,BK); n=8; H=2.9
    for i in range(n): o+=lathe([(r,.03+i*(H-.03)/n),(r,.03+(i+1)*(H-.03)/n)],16,BK if i%2 else 'paint_white_s')
    o+=lathe([(r,H),(.075,H+.02),(.075,H+.05),(.06,H+.06)],16,BK); a=np.linspace(-np.pi*.40,np.pi/2,10); o+=lathe(np.column_stack([.165*np.cos(a),H+.21+.165*np.sin(a)]),22,'emit_belisha'); return o.part()
def bus_stop():
    S='metal_steel'; o=Bag(); L,D,H=4.2,1.35,2.45; 
    for x in (-L/2,-L/6,L/6,L/2): o+=cbox(.07,H,.07,'paint_grey',x,0,-D/2,.008); 
    for x in (-L/2,L/2): o+=cbox(.07,H,.07,'paint_grey',x,0,D/2-.30,.008); o+=cbox(.07,.06,D-.30,'paint_grey',x,.18,-.15,.0,bottom=True)
    a=np.linspace(-1,1,9); y=lambda t:H+.06+.12*(1-t*t); P=np.stack([np.column_stack([np.full(9,x),y(a),-a*(D/2+.12)]) for x in (-L/2-.12,L/2+.12)],1); o+=grid(P[::-1],'paint_red').flip() if False else grid(P[::-1] if False else P,'paint_red',flip=False); Q=P-[0,.05,0]; o+=grid(Q,'paint_white_s',flip=True)
    for z,k in ((-D/2-.12,-1),(D/2+.12,0)): i=-1 if k==-1 else 0; e=P[i]; f=Q[i]; o+=quad(*( (f[0],f[1],e[1],e[0]) if z>0 else (f[1],f[0],e[0],e[1])),'paint_red')
    for s in (0,1): e=P[:,s]; f=Q[:,s]; g=grid(np.stack([f,e]),'paint_red',flip=(s==1)); o+=g
    o+=cbox(L,.07,.05,'paint_grey',0,H-.07,-D/2,0,bottom=True); o+=cbox(L,.07,.05,'paint_grey',0,H-.07,D/2-.30,0,bottom=True); o+=box(L*.8,.02,.10,'emit_interior_lamp',0,H+.05,0,bottom=True)
    for i in range(3): x0=-L/2+i*L/3+.04; x1=x0+L/3-.08; o+=quad((x0,.18,-D/2),(x1,.18,-D/2),(x1,H-.08,-D/2),(x0,H-.08,-D/2),'glass_pane'); o+=quad((x0,1.4,-D/2+.002),(x1,1.4,-D/2+.002),(x1,1.43,-D/2+.002),(x0,1.43,-D/2+.002),'paint_white_s')
    o+=quad((-L/2,.18,-D/2+.03),(-L/2,.18,D/2-.33),(-L/2,H-.08,D/2-.33),(-L/2,H-.08,-D/2+.03),'glass_pane')
    # lit advertising end panel
    A=Bag(); A+=cbox(1.02,2.05,.13,'paint_grey',0,.20,0,.015,bottom=True)
    for f in (0,180): A+=pquad(.90,1.80,2 if f else 0,'emit_poster',.067,.32).x(R(f))
    o+=A.at(L/2,0,-.16,ry=90)
    o+=cbox(2.2,.05,.30,'paint_red',-.75,.52,-D/2+.24,.01,bottom=True); [o.append(box(.05,.52,.20,'paint_grey',x,0,-D/2+.22)) for x in (-1.6,.1)]
    # flag
    F=Bag(); F+=lathe([(.10,0),(.10,.02),(.045,.04),(.045,3.05),(0,3.07)],14,'paint_grey'); F+=panel(core_ch([(.06,2.42),(.50,2.42),(.50,3.0),(.06,3.0)],.02),.03,'paint_red',back=True).at(z=-.015); 
    for f in (1,-1):
        M=R(0 if f==1 else 180); X=.28*f; F+=text('BUS STOP',.05,'paint_white_s',CB,w=.38).at(X,2.93,.017).x(M)
        for j,n in enumerate(('9','15','23','N11')): F+=quad((X-.18+.19*(j%2),2.68-.13*(j//2),.017),(X-.01+.19*(j%2),2.68-.13*(j//2),.017),(X-.01+.19*(j%2),2.79-.13*(j//2),.017),(X-.18+.19*(j%2),2.79-.13*(j//2),.017),'paint_white_s').x(M); F+=text(n,.06,'paint_red',CB).at(X-.095+.19*(j%2),2.735-.13*(j//2),.019).x(M)
        F+=text('towards Trafalgar Square',.022,'paint_white_s',CB,w=.38).at(X,2.86,.017).x(M)
    F+=cbox(.36,.50,.03,'paint_grey',.0,1.25,.06,.005,bottom=True); F+=quad((-.16,1.27,.076),(.16,1.27,.076),(.16,1.73,.076),(-.16,1.73,.076),'paint_white_s'); [F.append(text(t,.022,'paint_red' if i==0 else BK,CB,w=.28).at(0,1.69-.055*i,.078)) for i,t in enumerate(('CHRISTMAS TIMETABLE','9   Aldwych  every 8 min','15  Tower Hill  every 9 min','23  Piccadilly  every 7 min','N11  night bus until dawn'))]; o+=F.at(-L/2-.75,0,D/2-.1); return o.part()
def bistro_table():
    o=Bag(); o+=lathe([(.0,.715),(.29,.715),(.305,.72),(.31,.73),(.305,.742),(.295,.745)],28,'metal_brass'); o+=cap(ngon(28,.296),.745,'tri_portland'); o+=lathe([(.03,.03),(.022,.10),(.028,.40),(.02,.46),(.03,.66),(.10,.715)],12,'metal_iron')
    for k in range(3): t=np.linspace(0,1,7); o+=tube(np.column_stack([.02+.24*t,.12-.10*t+.05*np.sin(t*np.pi),0*t]),.016,7,'metal_iron').x(R(120*k)); o+=sphere(.022,8,'metal_iron').at(.26*np.cos(np.radians(120*k)),.02,-.26*np.sin(np.radians(120*k)))
    o+=lathe([(.028,.745),(.034,.75),(.036,.81),(.030,.82)],12,'glass_lamp'); o+=lathe([(.026,.748),(.026,.785),(0,.787)],10,'paint_cream'); o+=lathe([(0,.787),(.006,.797),(.004,.807),(0,.818)],6,'emit_gas'); return o.part()
def bistro_chair():
    W='tri_wood_teak'; o=Bag(); o+=lathe([(.0,.435),(.19,.435),(.205,.445),(.205,.46),(.195,.468),(.0,.462)],24,W); t=np.linspace(-1,1,17)
    for s in (-1,1): o+=tube([(s*.14,.44,.14),(s*.165,.22,.18),(s*.175,0,.21)],[.016,.014,.012],8,W)
    a=t*np.pi/2; hb=np.column_stack([.175*np.sign(t)*np.abs(np.sin(a))**.65,.0*t,.0*t]); y=np.where(abs(t)>.55,0,0)
    P=[(-.175,0,-.24),(-.170,.25,-.20),(-.165,.45,-.17),(-.175,.65,-.20),(-.165,.80,-.235),(-.11,.88,-.25),(0,.905,-.255),(.11,.88,-.25),(.165,.80,-.235),(.175,.65,-.20),(.165,.45,-.17),(.170,.25,-.20),(.175,0,-.24)]; o+=tube(smooth(P,3),.014,7,W)
    P=[(-.10,.45,-.165),(-.11,.62,-.19),(-.08,.74,-.215),(0,.785,-.225),(.08,.74,-.215),(.11,.62,-.19),(.10,.45,-.165)]; o+=tube(smooth(P,3),.011,6,W); o+=lathe([(.165,.20),(.172,.207),(.165,.214)],20,W) ; return o.part()
def patio_heater():
    S='metal_steel'; o=Bag(); o+=lathe([(.23,0),(.23,.05),(.21,.06),(.20,.72),(.10,.78),(.035,.80),(.032,1.82),(.05,1.84)],24,S); o+=lathe([(.05,1.84),(.085,1.86),(.09,1.88)],20,S); o+=lathe([(.075,1.88),(.082,1.90),(.082,2.10),(.075,2.12)],20,'emit_heat')
    for k in range(10): o+=bar((.088*np.sin(k*.628),1.88,.088*np.cos(k*.628)),(.088*np.sin(k*.628),2.13,.088*np.cos(k*.628)),.006,.006,S)
    o+=lathe([(.09,2.12),(.10,2.14),(.12,2.15),(.43,2.18),(.435,2.19),(.25,2.26),(.05,2.31),(0,2.315)],28,S); return o.part()
def advert_column():
    G='paint_green'; o=Bag(); r=.62; o+=prism(ngon(16,r+.10),0,.14,G,.02); o+=lathe(mould(('l',0,.22),('cy',-.05,.06),('to',0,.05),('l',-.02,0))+[r+.07,.14],32,G); n=24
    for k in range(3):
        th=np.radians(np.linspace(-52,52,n//2+1)); P=np.stack([np.column_stack([r*np.sin(th),0*th+y,r*np.cos(th)]) for y in (.52,2.55)]); u=np.linspace(0,1,len(th)); t0=np.stack([np.column_stack([(k+u)/3,0*u]),np.column_stack([(k+u)/3,0*u+1])]); o+=grid(P,'emit_poster',t0=t0).x(R(120*k)); th=np.linspace(52,68,2); o+=lathe([(r+.012,.47),(r+.012,2.58)],2,G,52,68).x(R(120*k)); o+=lathe([(r+.012,.47),(r+.012,.52),(r,.52)],12,G,-52,52).x(R(120*k)); o+=lathe([(r,2.55),(r+.012,2.55),(r+.012,2.58)],12,G,-52,52).x(R(120*k))
    c=mould(('l',.03,0),('l',0,.05),('ov',.09,.08),('l',0,.05),('l',.02,0),('cr',.05,.07),('l',0,.02),('l',-.08,.03)); o+=lathe(c+[r,2.58],32,G); y=2.58+c[-1][1]; R0=r+c[-1][0]; a=np.linspace(0,1,9); o+=lathe(np.column_stack([R0*np.cos(a*np.pi/2)**.75*.98+.03,y+.62*np.sin(a*np.pi/2)**1.3]),32,G); 
    for k in range(16): o+=lathe([(.03,0),(.035,.03),(.012,.05),(.03,.09),(0,.14)],6,G).at(0,y-.03,R0-.02).x(R(22.5*k))
    o+=lathe(np.array([(.06,0),(.07,.04),(.03,.07),(.055,.14),(.02,.20),(0,.32)])+[0,y+.60],12,GO); o+=lathe([(r+.095,2.70),(r+.105,2.715),(r+.095,2.73)],32,GO); 
    for k in range(3): o+=text('CHRISTMAS IN THE WEST END',.055,GO,CB).warp(lambda V:np.column_stack([(r+.034)*np.sin(V[:,0]/r),V[:,1]+2.615,(r+.034)*np.cos(V[:,0]/r)])).x(R(120*k)) if False else Part()
    return o.part()
ITEMS=dict(phone_box=phone,phone_box_k2=lambda:phone(True),pillar_box=pillar_box,lamp_regent=lamp_regent,lamp_lantern=lamp_lantern,lamp_dolphin=lamp_dolphin,bench=bench,bollard=bollard,litter_bin=litter_bin,finger_post=finger_post,traffic_signal=traffic_signal,belisha_beacon=belisha,bus_stop=bus_stop,bistro_table=bistro_table,bistro_chair=bistro_chair,patio_heater=patio_heater,advert_column=advert_column)
def build(m):
    it={}
    for k,f in ITEMS.items(): it[k]=f(); log(k,it[k].tris)
    m.kit(it)
def lod1():
    """street_kit_lod1.glb: same names, about a fifth of the triangles, no lettering"""
    reset(); m=Model('street_kit',0,0); T0={k:f().tris for k,f in ITEMS.items()}; reset(); m=Model('street_kit',1,0); build(m); m.finalize(); m.ao(); m.write(dest=f'{OUT}/street_kit_lod1.glb',budget={**{k:int(v*.2) for k,v in T0.items()},'err':.03})
    view([dict(glb=f'{OUT}/street_kit_lod1.glb',row=.6)],[((5.6,1.7,16),(5.6,1.6,0),50),((18.6,1.7,14),(18.4,1.6,0),58),((3.0,1.7,6),(3.0,1.4,0),50),((25.0,1.6,7),(25.3,1.5,0),55)],f'{TMP}/street_kit_l1.png',day=1,w=1200,h=750)
if __name__=='__main__' and sys.argv[1:]==['lod1']: lod1()
elif __name__=='__main__':
    run('street_kit',build,[((1.2,1.7,5.2),(2.2,1.35,0),50),((5.6,4,12),(5.6,4,0),50),((10.3,1.5,4.6),(11.2,1.1,0),52),((18.6,1.7,6.5),(18.4,1.6,0),58),((25.0,1.6,4.8),(25.3,1.5,0),55),((1.0,1.6,2.0),(1.0,1.9,0),50),((7.6,1.6,2.4),(7.6,1.2,0),50)],light=(0,0),vk=dict(row=.6,w=1200,h=750),lods=False,meta=dict(kit=True))
