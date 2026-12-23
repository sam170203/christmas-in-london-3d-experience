"""Christmas market kit: chalet stalls, chestnut cart, barrel table, festoon pole, crate tree. Origin on the ground in the middle of the footprint, front = +Z.
Tinted goods share a few base materials (colour in COLOR_0); the stalls' own lamps are baked per vertex into _LIGHT."""
import sys; sys.path.insert(0,'lib')
from pipe import *; from core import *; from classical import *; from decor import *; import classical, core
BASE=dict(tri_wood_stall=(.78,0),paint_goods=(.30,0),paint_bauble=(.15,.45),goods_matte=(.72,0),tri_fabric_goods=(.92,0),metal_pans=(.26,.95))
for k,(r,mt) in BASE.items(): mat(k,(1,1,1),r,mt)
def C(pre,base,**k):
    for n,c in k.items(): mat(f'{pre}_{n}',c,BASE[base][0],BASE[base][1],vc=base)
C('w','tri_wood_stall',a=(.30,.165,.080),b=(.25,.135,.066),c=(.345,.195,.098),d=(.21,.115,.058),dark=(.11,.058,.030),roof1=(.125,.088,.062),roof2=(.155,.112,.080),roof3=(.095,.068,.050),pale=(.46,.31,.18),barrel=(.22,.115,.052))
C('g','paint_goods',red=(.40,.012,.016),green=(.018,.13,.05),white=(.74,.72,.66),cream=(.70,.58,.40),blue=(.03,.09,.28),gold=(.62,.38,.08),black=(.016,.016,.018),pink=(.62,.16,.22),orange=(.62,.20,.02),choc=(.075,.030,.014),yellow=(.70,.44,.05),sky=(.20,.42,.58),wine=(.16,.006,.018),kraft=(.36,.23,.125),slate=(.03,.034,.036),caramel=(.36,.14,.025),mint=(.30,.58,.42))
C('b','paint_bauble',red=(.50,.010,.016),gold=(.85,.52,.14),silver=(.72,.74,.78),green=(.02,.22,.09),blue=(.03,.10,.42),rose=(.72,.30,.26),copper=(.62,.24,.09))
C('m','goods_matte',fir=(.022,.062,.030),fir2=(.035,.088,.038),ginger=(.30,.125,.038),ginger2=(.24,.092,.026),bread=(.48,.26,.095),icing=(.78,.75,.70),wax=(.70,.62,.46),waxred=(.34,.022,.022),waxgreen=(.05,.13,.07),sausage=(.24,.075,.030),cheese=(.72,.47,.12),rind=(.42,.22,.06),chestnut=(.105,.036,.014),soot=(.02,.018,.017),teddy=(.33,.18,.075),paper=(.60,.54,.42),earth=(.06,.04,.025),bark=(.085,.055,.032),potato=(.62,.42,.16),clay=(.34,.13,.06))
C('c','tri_fabric_goods',red=(.40,.018,.022),green=(.03,.14,.06),cream=(.62,.55,.42),blue=(.05,.09,.22),grey=(.22,.22,.225),mustard=(.50,.27,.035),stripe=(.55,.50,.42))
C('p','metal_pans',steel=(.55,.56,.58),copper=(.72,.30,.13),dark=(.06,.06,.065),brass=(.72,.46,.16))
mat('emit_fairy',(1,.8,.5),.4,emit=(1,.62,.26),strength=6.); mat('emit_heat',emit=(1,.16,.03),strength=5.); mat('emit_star',emit=(1,.52,.20),strength=1.5); mat('glass_jar',(.75,.82,.84),.05,alpha=.20)
W4=['w_a','w_b','w_c','w_d']; WARM=(1,.66,.36)
def menu_png():
    p=f'{SCRT}/market_menu.png'; im=Image.new('RGB',(512,256),(24,27,26)); d=ImageDraw.Draw(im); rng=np.random.default_rng(1); F=lambda i,s:ImageFont.truetype(FONTS[i],s)
    for k,(h,l) in enumerate((('Hot from the pan',(('Toasted cheese','8'),('Sausage in a roll','7'),('Small pie & gravy','6'),('Buttered potatoes','5'))),('Hot in the hand',(('Mulled wine','6'),('Hot chocolate','5'),('Spiced apple','5'),('With a dash of rum','+3'))))):
        x=k*256; d.rectangle((x+5,5,x+250,250),outline=(110,84,50),width=4); d.text((x+128,34),h,font=F(1,30),fill=(240,226,190),anchor='mm'); d.line((x+48,56,x+208,56),fill=(214,120,90),width=2)
        for i,(a,b) in enumerate(l): y=84+i*38; d.text((x+22,y),a,font=F(1,24),fill=(226,224,214),anchor='lm'); d.text((x+234,y),b,font=F(1,24),fill=(236,196,120),anchor='rm')
        d.text((x+128,238),'* * *',font=F(1,20),fill=(214,120,90),anchor='mm')
    a=np.asarray(im.filter(ImageFilter.GaussianBlur(.5))).astype(float); a*=(.88+.24*rng.random(a.shape[:2]))[...,None]; Image.fromarray(np.clip(a,0,255).astype(np.uint8)).save(p); return p
mat('paint_menu',(1,1,1),.8,tex=menu_png())
def ball(r,m,n=7,rows=4,sy=1.):
    if lod(): n,rows=4,2
    a=np.linspace(-np.pi/2,np.pi/2,rows+1); P=np.zeros((rows+1,n+1,3)); th=np.linspace(0,2*np.pi,n+1); P[...,0]=r*np.cos(a)[:,None]*np.sin(th); P[...,2]=r*np.cos(a)[:,None]*np.cos(th); P[...,1]=(r*sy*np.sin(a))[:,None]; return grid(P,m)
def cyl(r,h,m,n=10,r2=None,top=True,y=0.): o=lathe([(r,y),(r2 if r2 is not None else r,y+h)]+([(0,y+h)] if top else []),n,m); return o
def crate(w,h,d,m,t=.02): return box(w,h,d,m) if lod() else box(w,h,d,m,bev=0,top=False)+box(w-2*t,.01,d-2*t,m,0,h-.05,0)+quad((-w/2+t,h-.05,-d/2+t),(-w/2+t,h-.05,d/2-t),(-w/2+t,h,d/2-t),(-w/2+t,h,-d/2+t),m)+quad((w/2-t,h-.05,d/2-t),(w/2-t,h-.05,-d/2+t),(w/2-t,h,-d/2+t),(w/2-t,h,d/2-t),m)+quad((-w/2+t,h-.05,d/2-t),(w/2-t,h-.05,d/2-t),(w/2-t,h,d/2-t),(-w/2+t,h,d/2-t),m).flip()+quad((w/2-t,h-.05,-d/2+t),(-w/2+t,h-.05,-d/2+t),(-w/2+t,h,-d/2+t),(w/2-t,h,-d/2+t),m).flip()+cap(rectp(w,d),h,m,holes=[rectp(w-2*t,d-2*t)[::-1]])
def boards(w,h,m=None,pitch=.145,seed=0,g=.010,top=None):
    """vertical tongue-and-groove boards facing +Z, centred in x, from y=0; top(x) cuts the upper end"""
    n=max(1,int(round(w/pitch))); s=w/n; rng=np.random.default_rng(seed); o=Bag(); T_=m or W4; top=top or (lambda x:h)
    if lod():
        k=[-w/2,0,w/2]; return grid(np.array([[(x,0,0) for x in k],[(x,top(x),0) for x in k]],float),T_[0])
    for i in range(n):
        x=-w/2+s*i; c=[(x,-g),(x+g,0),(x+s-g,0),(x+s,-g)]; o+=grid(np.array([[(a,0,b) for a,b in c],[(a,top(a),b) for a,b in c]],float),T_[int(rng.integers(len(T_)))])
    return o.part()
def rope(pts,r=.055,per=.13,br=.021,seed=0,den=.030,bulb=True):
    """fir garland with needles and warm bulbs"""
    p=np.asarray(pts,float); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]); at=lambda s:np.column_stack([np.interp(s,L,p[:,i]) for i in range(3)]); rng=np.random.default_rng(seed); o=Bag()
    if lod(): q=at(np.linspace(0,L[-1],max(2,int(L[-1]/1.0)+1))); o+=tube(q,r*1.35,3,'m_fir',caps=False); k=max(1,int(L[-1]/(per*2.6))); return o.part()+bulbs(at((np.arange(k)+.5)/k*L[-1])+[0,0,r*1.3],br*1.7)
    n=max(3,int(L[-1]/.22)); o+=tube(at(np.linspace(0,L[-1],n)),r*(.75+.4*rng.random(n)),4,'m_fir',caps=False); k=int(L[-1]/den); c=at(rng.random(k)*L[-1]); d=rng.normal(size=(k,3)); d/=np.linalg.norm(d,axis=1,keepdims=True); e=np.cross(d,rng.normal(size=(k,3))); e/=np.linalg.norm(e,axis=1,keepdims=True)
    V=np.stack([c+e*.020,c-e*.020,c+d*r*(1.7+.7*rng.random((k,1)))],1).reshape(-1,3); I=np.arange(3*k).reshape(-1,3); a=np.arange(k)%2==0; N=np.repeat(d*.8+[0,.45,0],3,0); N/=np.linalg.norm(N,axis=1,keepdims=True)
    for q,mm in ((a,'m_fir'),(~a,'m_fir2')): o+=from_tris(V,np.concatenate([I[q],I[q][:,::-1]]),mm,N)
    if bulb: k=max(2,int(L[-1]/per)); c=at((np.arange(k)+.5)/k*L[-1]); d=rng.normal(size=(k,3)); d[:,2]=abs(d[:,2])+.4; d/=np.linalg.norm(d,axis=1,keepdims=True); o+=bulbs(c+d*r*1.15,br)
    return o.part()
def star(r,m,d=.25,n=5,rot=0.):
    P=[(0,0,r*d)]+[((r if i%2==0 else r*.42)*np.sin(np.pi*i/n+rot),(r if i%2==0 else r*.42)*np.cos(np.pi*i/n+rot),0) for i in range(2*n)]; V=np.array(P+[(0,0,-r*d)]); F=[(0,1+(i+1)%(2*n),1+i) for i in range(2*n)]+[(2*n+1,1+i,1+(i+1)%(2*n)) for i in range(2*n)]; V2=V[np.array(F).ravel()]; return from_tris(V2,np.arange(len(V2)).reshape(-1,3),m)
def lantern(h=.26):
    o=lathe([(.0,0),(.062,0),(.075,.02),(.075,.035)],6,'g_black')+lathe([(.060,.035),(.060,h*.68)],6,'emit_fairy')+lathe([(.085,h*.66),(.085,h*.70),(.03,h*.92),(.012,h)],6,'g_black')
    if not lod():
        for k in range(6): a=np.radians(60*k); o=o+bar((.066*np.sin(a),.03,.066*np.cos(a)),(.066*np.sin(a),h*.68,.066*np.cos(a)),.008,.008,'g_black')
    return o
EA,RI,RX,ZF,ZB=2.27,3.16,1.70,1.36,-1.24; SIGN=dict(w=1.70,h=.34,pos=[0,2.42,1.425])
def chalet(seed=0,sc='g_red',star_=True):
    """timber chalet: skirt, counter, shelves, shake roof, scalloped barge boards, garlands, lamps and a blank sign"""
    o=Bag(); sl=(RI-EA)/RX; rng=np.random.default_rng(seed); B='w_dark'
    # walls outside / inside
    o+=boards(2.92,.98,seed=seed).at(0,.04,.86); o+=boards(2.92,2.2,seed=seed+1).x(R(180)).at(0,.04,-1.06); o+=boards(2.84,2.2,['w_pale','w_c'],seed=seed+2).at(0,.04,-1.02)
    for s in (-1,1): o+=boards(1.90,2.2,seed=seed+3).x(R(90*s)).at(s*1.46,.04,-.11); o+=boards(1.84,2.2,['w_pale','w_c'],seed=seed+4).x(R(-90*s)).at(s*1.42,.04,-.11)
    tri=lambda x:max((RI-.05-abs(x)*sl)-2.24,.001); 
    for z,r in ((.80,0),(-1.06,180)): o+=boards(2.92,.9,seed=seed+5+r,top=tri).x(R(r)).at(0,2.24,z)
    o+=quad((-1.44,.045,-1.04),(-1.44,.045,.84),(1.44,.045,.84),(1.44,.045,-1.04),'w_d')
    for x in (-1.42,1.42): o+=box(.10,2.26,.10,B,x,0,.84,.008); o+=box(.10,2.26,.10,B,x,0,-1.04,.0)
    o+=box(3.02,.13,.10,B,0,2.14,.84,.008,bottom=True); o+=box(2.96,.06,.05,B,0,.0,.885); o+=box(2.96,.07,.05,B,0,.90,.885)
    if not lod():
        for s in (-1,1): o+=bar((s*1.34,.08,.885),(s*.06,.90,.885),.05,.03,B) ; o+=bar((s*.06,.08,.880),(s*1.34,.90,.880),.05,.03,B)
        o+=box(.06,.86,.05,B,0,.05,.885)
    # counter
    o+=box(3.0,.05,.80,'w_c',0,1.0,.72,.012,bottom=True); o+=box(2.8,.03,.40,'w_pale',0,.62,.60)
    # shelves behind the vendor
    for y in (.62,1.10,1.58): o+=box(2.72,.03,.26,'w_pale',0,y,-.88,.0,bottom=True)
    for x in (-1.36,-.45,.45,1.36): o+=box(.035,1.5,.25,'w_c',x,.45,-.88)
    # roof
    L=np.hypot(RX,RI-EA); nrm=np.array([(RI-EA)/L,RX/L]); dr=np.array([RX/L,-(RI-EA)/L])   # outward normal and down-slope in (x,y)
    for s in (-1,1):
        P=lambda v,h,z:(s*(dr[0]*v+nrm[0]*h),RI+dr[1]*v+nrm[1]*h,z)
        def q4(a,b,c,d,m): r=quad(a,b,c,d,m); return r if s>0 else r.flip()
        o+=q4(P(0,-.03,ZF),P(L,-.03,ZF),P(L,-.03,ZB),P(0,-.03,ZB),'w_pale').flip()
        if lod(): o+=q4(P(L,.03,ZF),P(L,.03,ZB),P(0,.03,ZB),P(0,.03,ZF),'w_roof1')
        else:
            nc=8; dv=L/nc
            for i in range(nc):
                z=ZB; v1=L-i*dv+.02; v0=max(v1-dv*1.12,0)
                while z<ZF-.02:
                    w=min(.15+.10*rng.random(),ZF-z); w=ZF-z if ZF-z-w<.08 else w; m='w_roof%d'%(1+rng.integers(3)); h=.030+.010*rng.random(); e=.012*rng.random(); a,b=z+.003,z+w-.003; o+=q4(P(v1+e,h,b),P(v1+e,h,a),P(v0,.006,a),P(v0,.006,b),m); o+=q4(P(v1+e,-.01,b),P(v1+e,-.01,a),P(v1+e,h,a),P(v1+e,h,b),m); z+=w
        # barge boards: scalloped in front, plain behind
        n=8; bt=[]
        for i in range(n):
            for t in (0.,.25,.5,.75): bt.append((L*(i+t)/n,.115+.060*np.sin(np.pi*t)))
        if lod(): bt=[(0,.15)]
        bt.append((L+.02,.115)); f=lambda v,h:(dr[0]*v+nrm[0]*h,RI+dr[1]*v+nrm[1]*h); pl=np.array([f(0,.055),]+[f(v,-h) for v,h in bt]+[f(L+.02,.055)]); pl[0][0]=0; pl[1][0]=max(pl[1][0],0); pl=pl if area2(pl)>0 else pl[::-1]; p=panel(pl,.032,sc if sc else B,back=True); o+=(p if s>0 else p.mirx()).at(0,0,ZF); 
        o+=bar((s*.0,RI-.03,ZB-.015),(s*RX,EA-.03,ZB-.015),.03,.15,B,ends=True)
    o+=bar((0,RI+.035,ZB-.03),(0,RI+.035,ZF+.04),.16,.05,'w_roof3',ends=True)
    # sign board hung in the gable, blank (the lettering is added at runtime)
    w,h=SIGN['w'],SIGN['h']; y,z=SIGN['pos'][1]-h/2,SIGN['pos'][2]; o+=box(w,h,.03,'g_green' if sc!='g_green' else 'g_wine',0,y,z-.018,bottom=True); 
    if not lod():
        for a,b in (((-w/2,y),(w/2,y)),((-w/2,y+h),(w/2,y+h)),((-w/2,y),(-w/2,y+h)),((w/2,y),(w/2,y+h))): o+=bar((a[0],a[1],z),(b[0],b[1],z),.026,.026,'g_gold',ends=True)
        for s in (-1,1): o+=bar((s*.6,y+h,z-.02),(s*.45,y+h+.22,z-.02),.012,.012,'g_black')
    # garlands, lamps, star
    for s in (-1,1): o+=rope([(s*(RX+.02),EA-.02,ZF+.07),(s*.02,RI+.03,ZF+.07)],.058,.125,seed=seed+20+s); o+=lantern().at(s*1.30,1.80,1.02); o+=bar((s*1.30,2.06,1.02),(s*1.30,2.16,.88),.01,.01,'g_black')
    pts=np.concatenate([swag((-1.42+.947*i,2.13,.93),(-1.42+.947*(i+1),2.13,.93),.055,7)[:-1] for i in range(3)]+[[(1.42,2.13,.93)]]); o+=rope(pts,.046,.12,.019,seed=seed+30)
    if star_: o+=star(.21,'emit_star',.22).at(0,RI+.22,ZF+.06); o+=star(.235,'g_gold',.10).at(0,RI+.22,ZF+.03)
    return o
def holly_edge(o,seed):
    if not lod(): o+=rope([(-1.48,1.045,1.12),(1.48,1.045,1.12)],.030,.30,.016,seed,.035,False)
def pack_(w,h,d,m,rb): 
    o=box(w,h,d,m)
    if not lod(): o=o+box(w+.004,h+.003,.022,rb)+box(.022,h+.003,d+.004,rb)+ball(.020,rb,5,3).at(-.018,h+.008,0)+ball(.020,rb,5,3).at(.018,h+.008,0)
    return o
def jar(r,h,fill,lid='g_red',seed=0):
    rng=np.random.default_rng(seed); o=Bag([lathe([(r*.9,0),(r,.02),(r,h*.80),(r*.72,h*.92),(r*.72,h)],10,'glass_jar'),lathe([(r*.76,h*.95),(r*.76,h*1.06),(0,h*1.09)],8,lid)])
    if lod(): return o.part()+cyl(r*.86,h*.72,fill,6)
    k=13; 
    for i in range(k): a=i*2.4; q=.62*np.sqrt((i%5+.6)/5); o+=ball(r*.30,fill,5,3).at(r*q*np.cos(a),h*(.08+.60*i/k),r*q*np.sin(a))
    o+=cyl(r*.70,h*.55,fill,6); return o.part()
def tray(w,d,m='w_pale'):
    o=box(w,.018,d,m); 
    for s in (-1,1): o=o+box(w,.05,.014,m,0,0,s*(d/2-.007))+box(.014,.05,d,m,s*(w/2-.007),0,0)
    return o
def mug(m,fill=None,r=.040,h=.092,steam=False):
    n=9 if not lod() else 5; o=lathe([(r*.86,0),(r,.01),(r,h),(r*.88,h),(r*.86,h*.80)],n,m); 
    if fill: o=o+cap(plan(ngon(n if n>5 else 6,r*.88)),h*.84,fill)
    if not lod(): t=np.linspace(-1.25,1.25,6); o=o+tube(np.column_stack([r*.95+.030*np.cos(t),h*.52+.030*np.sin(t),0*t]),.007,4,m)
    return o
def stall_a():
    """gifts and baubles"""
    o=chalet(0,'g_red'); rng=np.random.default_rng(0); BM=['b_red','b_gold','b_silver','b_green','b_blue','b_rose','b_copper']
    for i,x in enumerate((-1.10,-.37,.37,1.10)):       # slanted trays of glass baubles
        t=Bag([tray(.68,.46)]); a,b=(5,3) if not lod() else (2,1); c=BM[i],BM[(i+2)%7],BM[(i+4)%7]
        for u in range(a):
            for v in range(b): r=.054 if not lod() else .10; t+=ball(r,c[(v+(u if i%2 else 0))%3],7,4).at((u-(a-1)/2)*(.128 if a>2 else .3),.018+r,(v-(b-1)/2)*.142)
        o+=t.x(R(13,'x')).at(x,1.10,.80)
    for r_,z,y in ((0,1.02,2.06),(1,.62,2.02)):              # hanging baubles
        o+=bar((-1.36,y,z),(1.36,y,z),.012,.012,'g_black') if not lod() else Part(); n=13 if not lod() else 5
        for i in range(n):
            x=-1.22+2.44*i/(n-1); d=.10+.13*((i*5+r_*3)%4)/3; r=.040+.018*((i*3+r_)%3)/2; 
            if abs(x)>1.17 and r_==0: continue
            o+=ball(r if not lod() else r*1.6,BM[(i*3+r_*2)%7],7,4,1.25 if i%4==1 else 1.).at(x,y-d-r,z); 
            if not lod(): o+=bar((x,y,z),(x,y-d,z),.004,.004,'g_gold')
    for i in range(3): o+=star(.17,'emit_star',.35,6 if i==1 else 5).at(-.8+.8*i,1.80-.05*(i%2),.30); o+=bar((-.8+.8*i,1.95,.30),(-.8+.8*i,2.2,.30),.006,.006,'g_black') if not lod() else Part()
    P=[('g_red','g_gold'),('g_green','g_red'),('g_kraft','g_red'),('g_white','g_green'),('g_blue','g_white'),('g_gold','g_wine')]
    for y in (.65,1.13,1.61):
        x=-1.30
        while x<1.2:
            w=.12+.14*rng.random(); h=.10+.22*rng.random(); 
            if abs(x+w/2+.45)>.06+w/2*0 : o+=pack_(w,h if not lod() else h*1.1,.18,*P[rng.integers(6)]).at(x+w/2,y,-.88)
            x+=w+.03 if not lod() else w+.12
    for x in (-.735,0,.735): o+=pack_(.16,.12,.14,*P[int(abs(x)*10)%6]).at(x,1.05,.50); 
    for x in (-.60,.62):       # snow globes
        o+=lathe([(.055,0),(.06,.02),(.045,.05)],10,'g_wine').at(x,1.05,.52); o+=ball(.055,'glass_jar',9,6).at(x,1.145,.52) if not lod() else Part(); o+=lathe([(.026,.05),(.0,.12)],6,'m_fir2').at(x,1.05,.52)
    holly_edge(o,40); return o.part()
def candle(r,h,m): o=lathe([(r,0),(r,h),(r*.8,h-.004),(0,h-.006)],8 if not lod() else 4,m); return o+octa(.011 if not lod() else .02,'emit_fairy').at(0,h+.018,0)
def scarf(m,m2,L=.62,w=.15):
    """scarf folded over a rail, striped ends, fringe"""
    o=Bag(); xs=np.linspace(-w/2,w/2,5 if not lod() else 2); ys=[0,-.20*L,-.55*L,-.72*L,-.80*L,-.88*L,-L] if not lod() else [0,-L]
    for s in (1,-1):
        for k,(a,b) in enumerate(zip(ys,ys[1:])):
            P=np.array([[(x*(1+.10*q/L*-1),q,s*(.018+.014*np.sin(x*46+q*3)-.01*q)) for x in xs] for q in (b,a)]); g=grid(P,m2 if k in (2,4) and not lod() else m); o+=g if s>0 else g.flip()
        if not lod(): o+=bar((-w*.48,-L-.02,s*.022),(w*.48,-L-.02,s*.022),.004,.045,m2)
    return o.part()
def hat(m,m2): return lathe([(.098,0),(.108,.02),(.105,.055),(.096,.06),(.092,.10),(.062,.155),(0,.175)],10,m)+lathe([(.110,.0),(.114,.03),(.110,.058)],10,m2)+ball(.036,m2,6,4).at(0,.195,0)
def teddy(m='m_teddy'):
    o=ball(.075,m,8,5,1.1).at(0,.085,0)+ball(.058,m,8,5).at(0,.205,.008)+ball(.026,'m_bread',6,3).at(0,.193,.056)
    for s in (-1,1): o=o+ball(.022,m,6,3).at(s*.042,.252,0)+ball(.034,m,6,4,1.).at(s*.052,.035,.062)+ball(.026,m,6,4,1.5).at(s*.078,.12,.025); o=o+(ball(.007,'g_black',4,2).at(s*.020,.215,.058) if not lod() else Part())
    return o+bow(.09,'g_red').at(0,.150,.064) if not lod() else o
def soldier(c='g_red'):
    o=lathe([(.034,0),(.034,.012),(.020,.014),(.022,.085)],8,'g_black')+lathe([(.024,.085),(.030,.09),(.034,.165),(.016,.175)],8,c)+lathe([(.018,.175),(.022,.19),(.020,.215),(.012,.225)],8,'g_cream')+lathe([(.024,.212),(.027,.235),(.024,.29),(0,.298)],8,'g_black')
    if not lod(): o=o+bar((-.022,.168,.030),(.022,.095,.034),.008,.004,'g_white')+bar((.022,.168,.030),(-.022,.095,.034),.008,.004,'g_white')+sum((lathe([(.010,0),(.011,.075)],5,c).at(s*.041,.088,0) for s in (-1,1)),Part())
    return o
def train():
    o=Bag(); 
    for i,(c,l) in enumerate((('g_red',.13),('g_green',.10),('g_blue',.10))):
        x=[0,.145,.265][i]; o+=box(l,.045,.055,c,x,.022,0,.004); 
        if i==0: o+=lathe([(.022,0),(.022,.07)],8,'g_red').x(R(-90,'z')).at(x-.055,.085,0); o+=box(.045,.055,.055,'g_black',x+.04,.067,0); o+=lathe([(.009,0),(.013,.035)],6,'g_gold').at(x-.045,.10,0)
        if not lod():
            for sx in (-.03,.03):
                for sz in (-1,1): o+=lathe([(.017,0),(.017,.008),(0,.009)],7,'g_yellow').x(R(90*sz,'x')).at(x+sx,.018,sz*.028)
    return o.part()
def stall_b():
    """candles, toys and woollens"""
    o=chalet(100,'g_green'); rng=np.random.default_rng(4); 
    ro=.86
    o+=bar((-1.36,2.02,ro),(1.36,2.02,ro),.016,.016,'w_dark'); SC=[('c_red','c_cream'),('c_green','c_red'),('c_blue','c_cream'),('c_grey','c_mustard'),('c_cream','c_red'),('c_mustard','c_blue')]
    for i,x in enumerate((-1.12,-.94,-.76,.76,.94,1.12)): o+=scarf(*SC[i],.58+.10*(i%2)).at(x,2.03,ro)
    for i in range(4): o+=hat(*[('c_red','c_cream'),('c_blue','c_mustard'),('c_grey','c_red'),('c_green','c_cream')][i]).at(-.45+.30*i,1.75,.62); o+=bar((-.45+.30*i,1.95,.62),(-.45+.30*i,2.15,.62),.005,.005,'g_black') if not lod() else Part()
    for x in np.arange(-1.38,-.42,.105 if not lod() else .3):        # candles in tiers
        for j in range(3): h=.07+.05*j+.07*rng.random(); o+=candle(.026+.010*rng.random(),h,['m_wax','m_waxred','m_waxgreen','m_wax'][rng.integers(4)]).at(x+.02*rng.random(),1.05+.045*j,1.0-.13*j)
    o+=box(1.0,.045,.40,'w_a',-.90,1.05,.72); o+=box(1.0,.045,.27,'w_a',-.90,1.095,.665)
    for i in range(3): o+=teddy().x(R(-14+14*i)).at(-.18+.21*i,1.05,.62)
    for i in range(6 if not lod() else 4): o+=soldier(['g_red','g_blue','g_green'][i%3]).at(-.24+.095*i,1.05,.98)
    o+=train().x(R(14)).at(.52,1.05,.98); o+=train().x(R(184)).at(1.25,1.05,.72)
    for i in range(3): o+=lathe([(.0,0),(.012,.01),(.05,.05),(.045,.08),(.012,.09),(.008,.13)],8,['g_red','g_yellow','g_sky'][i]).at(.62+.13*i,1.05,.60)       # spinning tops
    for y in (.65,1.13,1.61):       # folded jumpers, wool, boxes
        for x in np.arange(-1.22,1.3,.27 if not lod() else .54):
            if y>1.5: o+=teddy('m_teddy' if int(x*10)%2 else 'm_bread').at(x,y,-.86) if int(round((x+1.22)/.27))%3==0 else pack_(.17,.16,.16,'g_kraft','g_red').at(x,y,-.88); continue
            for k in range(3 if not lod() else 1): o+=box(.22,.062 if not lod() else .19,.18,['c_red','c_cream','c_green','c_grey','c_blue','c_mustard'][rng.integers(6)],x,y+.064*k,-.88,.018 if not lod() else 0)
    holly_edge(o,41); return o.part()
def cane(h=.20,r=.007,m='g_white',m2='g_red'):
    t=np.linspace(0,1,7); a=np.linspace(0,np.pi*1.05,6); P=np.concatenate([np.column_stack([0*t[:5],h*.72*t[:5]/t[4],0*t[:5]]),np.column_stack([h*.13*(1-np.cos(a[1:])),h*.72+h*.13*np.sin(a[1:]),0*a[1:]])]); o=Bag()
    if lod(): return tube(P[::3],r*1.3,3,m2,caps=False)
    for i in range(len(P)-1): o+=tube(P[i:i+2],r,5,m2 if i%2 else m,caps=False)
    return o.part()
def heart(s,m='m_ginger',ic='m_icing'):
    t=np.linspace(0,2*np.pi,15 if not lod() else 8)[:-1]; P=np.column_stack([.5*np.sin(t)**3*1.02,(13*np.cos(t)-5*np.cos(2*t)-2*np.cos(3*t)-np.cos(4*t))/32])*s; P=P if area2(P)>0 else P[::-1]; o=panel(P,.014,m,back=not lod())
    if not lod(): o=o+flat(P*.86,[(P*.76)[::-1] if False else P*.76],ic,.0165)+flat(quatre5(s*.13),(),'g_red',.017)
    return o
def quatre5(r): a=np.arange(10)*np.pi/5; q=np.where(np.arange(10)%2==0,r,r*.6); return np.column_stack([q*np.cos(a),q*np.sin(a)])
def gman(s=.12):
    P=np.array([(-.16,0),(-.03,.0),(0,.22),(.03,0),(.16,0),(.13,.32),(.12,.50),(.34,.50),(.35,.62),(.11,.66),(.17,.80),(.10,.96),(-.10,.96),(-.17,.80),(-.11,.66),(-.35,.62),(-.34,.50),(-.12,.50),(-.13,.32)])*s; o=panel(P,.012,'m_ginger2')
    if not lod(): o=o+sum((ball(s*.032,'m_icing',4,2).at(0,s*y,.013) for y in (.36,.48,.58)),Part())+bar((-s*.07,s*.76,.013),(s*.07,s*.76,.013),.006,.006,'m_icing')
    return o
def ghouse():
    o=box(.20,.12,.16,'m_ginger')+panel([(-.10,.12),(.10,.12),(0,.22)],.16,'m_ginger',back=True).at(z=-.08)
    for s in (-1,1): o=o+panel([(-.095,0),(.095,0),(.095,.155),(-.095,.155)],.014,'m_ginger2',back=True).x(R(-90,'x')@R(0)).at(0,0,0).x(R(90)).x(R(s*-45,'z')).at(s*.125,.105,0)*1 if False else o
    for s in (-1,1): a=np.array([s*.135,.095]); b=np.array([0,.232]); q=quad((a[0],a[1],.10),(a[0],a[1],-.10),(b[0],b[1],-.10),(b[0],b[1],.10),'m_ginger2'); o=o+(q if s>0 else q.flip())+bar((a[0],a[1],.10),(b[0],b[1],.10),.014,.022,'m_icing',ends=True)+bar((a[0],a[1],-.10),(a[0],a[1],.10),.022,.016,'m_icing',ends=True)
    o=o+bar((0,.236,-.10),(0,.236,.10),.022,.018,'m_icing',ends=True)+flat(rectp(.045,.075)*[1,1]+[0,.0385],(),'g_red',.0815)
    if not lod(): o=o+sum((ball(.010,c,5,3).at(x,y,.082) for x,y,c in ((-.07,.10,'g_red'),(.07,.10,'g_green'),(0,.15,'g_yellow'),(-.06,.05,'g_pink'),(.06,.05,'g_sky'))),Part())
    return o
def stall_c():
    """sweets and gingerbread"""
    o=chalet(200,'g_white'); rng=np.random.default_rng(8); FI=['g_red','g_green','g_yellow','g_pink','g_orange','g_mint','g_choc','g_white']
    n=9 if not lod() else 5
    for i in range(n): x=-1.10+2.2*i/(n-1); s=.21 if i%2==0 else .16; o+=heart(s).at(x,1.80-.06*(i%2),.90); o+=bar((x,1.86,.905),(x,2.10,.90),.006,.006,'g_red') if not lod() else Part()
    for i in range(7 if not lod() else 4): o+=jar(.070,.21,FI[i%8],['g_red','g_gold'][i%2],i).at(-1.32+.165*i if not lod() else -1.32+.33*i,1.05,.50)
    for i in range(3): o+=ghouse().x(R(-10+10*i)).at(.18+.42*i if i<2 else 1.16,1.05,.56)
    for x,k in ((-1.12,0),(-.42,1),(.30,2)):       # trays of biscuits
        t=Bag([tray(.64,.34)]); a,b=(6,3) if not lod() else (3,1)
        for u in range(a):
            for v in range(b):
                X,Z=(u-(a-1)/2)*(.60/a),(v-(b-1)/2)*.105
                if k==0: t+=star(.047 if not lod() else .10,'m_icing' if (u+v)%2 else 'm_ginger',.30).x(R(-90,'x')).at(X,.026,Z)
                elif k==1: t+=lathe([(.040,.018),(.044,.03),(.036,.042),(0,.046)],8 if not lod() else 5,['m_ginger','g_choc','g_pink'][v%3]).at(X,0,Z)
                else: t+=ball(.030 if not lod() else .06,['g_choc','g_white','g_caramel'][(u+v)%3],6,3).at(X,.040,Z)
        o+=t.x(R(14,'x')).at(x,1.085,.92)
    # toffee apples and canes in buckets
    t=Bag([tray(.42,.30)]); 
    for u in range(4 if not lod() else 2):
        for v in range(3 if not lod() else 1): X,Z=(u-1.5)*.095,(v-1)*.09; t+=ball(.038,'g_red',8,5).at(X,.052,Z); t+=bar((X,.08,Z),(X,.16,Z),.007,.007,'w_pale') if not lod() else Part()
    o+=t.at(.90,1.05,.92)
    for x,k in ((1.28,0),(-.13,1)):
        o+=lathe([(.055,0),(.070,.12),(.074,.125)],10,'g_red' if k==0 else 'g_mint').at(x,1.05,.90 if k==0 else .55)
        for i in range(9 if not lod() else 3): a=i*2.4; o+=(cane(.24) if k==0 else tube([(0,0,0),(0,.20,0)],.004,3,'g_white',caps=False)+lathe([(.034,-.008),(.036,0),(.034,.008)],9,FI[i%8]).x(R(90,'x')).at(0,.21,0)+cap(ngon(6,.034),.0,FI[i%8]).x(R(90,'x')).at(0,.21,.008)).x(R(np.degrees(a))).x(R(10*np.sin(a),'x')@R(10*np.cos(a),'z')).at(x+.035*np.cos(a),1.10,(.90 if k==0 else .55)+.035*np.sin(a))
    for i in range(5 if not lod() else 3): o+=gman(.17).at(-1.0+.34*i if False else -1.28+.62*i,1.25,-.755) if False else Part()
    for y in (.65,1.13,1.61):
        for j,x in enumerate(np.arange(-1.24,1.3,.19 if not lod() else .42)):
            if y==1.13: o+=gman(.23).x(R(-8,'x')).at(x,y,-.80) if j%2==0 else jar(.062,.24,FI[(j*3)%8],'g_gold',j).at(x,y,-.86)
            elif y>1.5: o+=pack_(.14,.14+.06*(j%3),.14,['g_pink','g_mint','g_cream','g_red'][j%4],'g_white').at(x,y,-.86)
            else: o+=pack_(.16,.20,.16,'g_kraft','g_green').at(x,y,-.88)
    holly_edge(o,42); return o.part()
def pan(r,m,fill): return lathe([(0,.0),(r*.92,0),(r,.065),(r+.012,.066),(r+.006,.058)],18 if not lod() else 8,m)+cap(plan(ngon(14,r*.955)),.045,fill)+sum((bar((s*r,.06,-.06),(s*(r+.06),.075,-.06),.012,.012,m)+bar((s*r,.06,.06),(s*(r+.06),.075,.06),.012,.012,m)+bar((s*(r+.06),.075,-.066),(s*(r+.06),.075,.066),.014,.014,m) for s in (-1,1)),Part()) if not lod() else cyl(r,.06,fill,8)
def menu(k,w=.52,h=.52): return box(w+.05,h+.05,.025,'w_dark',0,0,-.014,bottom=True)+tq(w,h,'paint_menu',(k/2,0,(k+1)/2,1),0,.025,.0)
def aboard(k):
    o=Bag(); f=menu(k,.50,.50)+box(.55,.30,.02,'w_dark',0,-.28,-.014)+sum((box(.04,.36,.03,'w_dark',s*.255,-.36,-.014) for s in (-1,1)),Part())
    for s in (0,180): o+=f.at(0,.38,0).x(R(-9,'x')).at(0,0,.115).x(R(s))
    return o.part()
def stall_food():
    o=chalet(300,'g_green'); rng=np.random.default_rng(12)
    o+=box(2.86,.012,.70,'p_steel',0,1.052,.72); o+=box(.72,.17,.50,'p_steel',-.92,1.06,.66,.01); o+=box(.72,.17,.50,'p_steel',-.08,1.06,.66,.01)       # burners
    for x in (-.92,-.08):
        for i in range(3): o+=lathe([(.018,0),(.018,.02),(0,.022)],7,'g_black').x(R(90,'x')).at(x-.2+.2*i,1.13,.912) if not lod() else Part()
    p=pan(.33,'p_dark','m_potato').at(-.92,1.235,.66); o+=p
    for i in range(34 if not lod() else 6): a=i*2.4; q=.29*np.sqrt((i+.5)/34) if not lod() else .18; o+=ball(.034+.008*rng.random() if not lod() else .08,['m_potato','m_bread','m_potato'][i%3],5,3,.8).at(-.92+q*np.cos(a),1.295,.66+q*np.sin(a))
    o+=pan(.33,'p_dark','m_sausage').at(-.08,1.235,.66)
    for i in range(12 if not lod() else 5):
        z=-.24+.044*i if not lod() else -.2+.1*i; w=np.sqrt(max(.29**2-z*z,.004)); t=np.linspace(-1,1,5); 
        for s in (-1,1): 
            if w*.5<.05: continue
            o+=tube(np.column_stack([s*w*.5+t*min(.075,w*.45),.012*(1-t*t),0*t]),[.010,.017,.018,.017,.010],5,['m_sausage','m_rind'][(i+(s>0))%2]).at(-.08,1.298,.66+z)
    # toasted cheese: half wheel under a heater
    c=Bag(); c+=lathe([(0,0),(.20,0),(.212,.02),(.212,.11),(.20,.13)],16,'m_rind',-90,90)+lathe([(.20,.13),(0,.13)],16,'m_cheese',-90,90)+quad((.20,.0,0),(-.20,.0,0),(-.20,.13,0),(.20,.13,0),'m_cheese'); o+=c.part().x(R(90,'x')).at(.72,1.33,.60); o+=box(.50,.03,.30,'p_steel',.72,1.06,.66,.006); o+=box(.03,.62,.03,'p_steel',.46,1.06,.56); o+=box(.42,.05,.10,'p_steel',.66,1.60,.64,.006,bottom=True); o+=box(.36,.012,.06,'emit_heat',.68,1.585,.64,bottom=True); o+=box(.44,.02,.10,'p_steel',.72,1.30,.60)
    for i in range(5 if not lod() else 2): o+=lathe([(0,.0),(.045,.005),(.060,.035),(.045,.065),(0,.075)],8,'m_bread',sy=1.5).x(R(30*i)).at(1.12+.11*(i%3),1.055+.07*(i//3),.50+.13*(i%2))
    o+=lathe([(.17,0),(.20,.10),(.205,.11),(.19,.105),(.16,.02)],14,'w_pale').at(1.22,1.052,.86) 
    for i in range(7 if not lod() else 2): a=i*2.4; o+=ball(.050,'m_bread',7,4,.75).at(1.22+.10*np.cos(a)*(i>0),1.13+.05*(i==0),.86+.10*np.sin(a)*(i>0))
    for i in range(8 if not lod() else 3): o+=mug(['g_red','g_cream','g_green'][i%3],None).x(R(40*i)).at(.48+.095*(i%4),1.06+.094*(i//4)*0,.94+.095*(i//4))
    for x,m in ((-.46,'g_red'),(-.40,'g_yellow')): o+=lathe([(.026,0),(.027,.13),(.010,.15),(.004,.19)],8,m).at(x,1.06,.98)
    o+=lathe([(.03,0),(.035,.10)],8,'p_steel').at(-.30,1.06,1.0); o+=menu(0).x(R(6,'x')).at(-1.12,1.50,.90) if False else Part(); o+=aboard(0).at(1.12,0,1.42)
    o+=menu(0,.60,.60).at(0,1.18,-.72)
    for i in range(4): o+=bar((-.55+.35*i,2.10,.70),(-.55+.35*i,1.82,.70),.008,.008,'p_steel') if not lod() else Part(); o+=lathe([(.0,0),(.045,.02),(.05,.055)],8,'p_steel').at(-.55+.35*i,1.77,.70)
    for y in (.65,1.13,1.61):
        for j,x in enumerate(np.arange(-1.22,1.3,.24 if not lod() else .48)):
            if y==1.13 and abs(x)<.42: continue
            o+=(lathe([(.075,0),(.08,.17),(.078,.18),(0,.185)],10,'p_steel') if j%3==0 else crate(.21,.15,.19,'w_a')+sum((ball(.045,'m_bread',6,3,.8).at(-.05+.10*q,.155,.0) for q in range(2)),Part()) if j%3==1 else pack_(.17,.19,.16,'g_kraft','g_red')).at(x,y,-.88)
    holly_edge(o,43); return o.part()
def urn_(r=.155,h=.46):
    n=20 if not lod() else 8; o=lathe([(r*.80,0),(r*.84,.03),(r*.74,.05),(r*.98,.10),(r,.18),(r,h*.78),(r*1.03,h*.79),(r*1.03,h*.82),(r*.92,h*.86),(r*.55,h*.96),(r*.16,h),(r*.10,h*1.02)],n,'p_copper')+ball(.024,'p_brass',7,4).at(0,h*1.06,0)
    if not lod(): 
        o=o+tube([(0,.13,r*.96),(0,.13,r+.07),(0,.085,r+.075)],.012,6,'p_brass')+bar((-.03,.155,r+.045),(.03,.155,r+.045),.010,.010,'p_brass',ends=True)+lathe([(r+.004,h*.30),(r+.010,h*.31),(r+.004,h*.32)],n,'p_brass')
        for s in (-1,1): t=np.linspace(-1.3,1.3,6); o=o+tube(np.column_stack([s*(r+.045*np.cos(t)),h*.55+.055*np.sin(t),0*t]),.009,5,'p_brass')
    return o
def orange(cut=False): return ball(.040,'g_orange',7,4) if not cut else lathe([(0,0),(.036,.004),(.040,.018),(.038,.022),(0,.023)],8,'g_orange')
def stall_drink():
    o=chalet(400,'g_red'); 
    for i,x in enumerate((-1.02,-.52,.0)): o+=urn_(.165,.50 if i!=1 else .56).at(x,1.05,.62)
    o+=lathe([(.10,0),(.17,.04),(.20,.14),(.20,.22),(.215,.225),(.205,.235),(.19,.22)],18 if not lod() else 8,'p_copper').at(.52,1.05,.66); o+=cap(plan(ngon(14,.192)),1.262,'g_wine').at(.52,0,.66)       # open cauldron of mulled wine
    for i in range(6 if not lod() else 2): a=i*1.7; o+=orange(True).at(.52+.11*np.cos(a),1.258,.66+.11*np.sin(a))
    o+=tube([(.52,1.26,.62),(.62,1.42,.52),(.66,1.50,.50)],.008,5,'p_steel') if not lod() else Part()
    M=['g_red','g_cream','g_green','g_blue']
    for i in range(14 if not lod() else 5): o+=mug(M[(i*3)%4],'g_wine' if i%3 else 'g_choc').x(R(35*i)).at(-1.32+.108*i if not lod() else -1.3+.33*i,1.05,1.0)
    for i in range(6 if not lod() else 2): o+=mug(M[i%4]).x(R(60*i)).at(1.18+.10*(i%2),1.05+.094*(i//2 if False else i%3),.52+.0*i)
    c=crate(.40,.17,.28,'w_a').at(1.18,1.05,.80); o+=c
    for i in range(12 if not lod() else 3): o+=orange().at(1.18-.135+.09*(i%4) if not lod() else 1.08+.1*i,1.05+.185,.80-.08+.08*(i//4))
    for i in range(5 if not lod() else 1): a=i*.9; o+=tube([(-.024*np.sin(a),0,-.024*np.cos(a)),(.02*np.sin(a),.16,.02*np.cos(a))],.008,5,'m_ginger2').at(.88,1.06,.92)
    o+=lathe([(.045,0),(.05,.09)],9,'g_cream').at(.88,1.05,.92)
    for i in range(12 if not lod() else 4): x=-1.15+2.3*i/(11 if not lod() else 3); o+=mug(M[i%4]).x(R(180,'z')).at(x,2.02-.02,.72) if not lod() else mug(M[i%4]).at(x,1.90,.72)
    o+=bar((-1.36,2.05,.72),(1.36,2.05,.72),.016,.016,'w_dark'); o+=menu(1,.60,.60).at(0,1.18,-.72); o+=aboard(1).at(-1.12,0,1.42)
    for y in (.65,1.13,1.61):
        for j,x in enumerate(np.arange(-1.24,1.3,.125 if not lod() else .36)):
            if y==1.13 and abs(x)<.42: continue
            if y>1.5: o+=lathe([(.036,0),(.038,.16),(.014,.21),(.014,.27),(0,.272)],8,['g_wine','g_green','g_choc'][j%3]).at(x,y,-.88)
            elif y>1.: o+=mug(M[(j*2)%4]).x(R(50*j)).at(x,y,-.84); o+=mug(M[(j*2+1)%4]).x(R(50*j)).at(x,y+.094,-.84) if not lod() else Part()
            elif j%2==0: o+=crate(.22,.20,.20,'w_a').at(x+.06,y,-.88)
    holly_edge(o,44); return o.part()
def wheel_(r,m,w=.045):
    n=22 if not lod() else 9; o=lathe([(r,-w/2),(r,w/2),(r-.035,w/2),(r-.035,-w/2),(r,-w/2)],n,m)+lathe([(.05,-w*.8),(.05,w*.8),(0,w*.85)],9,'g_black')+lathe([(0,-w*.85),(.05,-w*.8)],9,'g_black')
    for k in range(10 if not lod() else 4): a=k*2*np.pi/(10 if not lod() else 4); o=o+bar((0,0,0),(r*.97*np.sin(a),0,r*.97*np.cos(a)),.026,.030,m)
    return o
def cart_chestnut():
    """hand cart: brazier drum with a pan of chestnuts, glowing coals, paper cones and a striped awning"""
    o=Bag(); W='w_barrel'
    o+=box(1.12,.05,.72,'w_b',-.02,.62,0,.01,bottom=True); 
    for s in (-1,1): o+=box(1.12,.20,.03,'g_red',-.02,.44,s*.345,bottom=True); o+=box(.03,.20,.66,'g_red',-.02+s*.545,.44,0,bottom=True); o+=wheel_(.34,'g_gold').x(R(90,'x')).at(-.22,.34,s*.41); o+=box(1.12,.022,.02,'g_gold',-.02,.47,s*.362)
    o+=bar((-.22,.34,-.42),(-.22,.34,.42),.04,.04,'g_black'); 
    for z in (-.27,.27): o+=tube([(-.55,.60,z),(-.70,.66,z),(-.80,.86,z)],.018,6,W); o+=box(.045,.50,.045,W,.46,0,z)
    o+=tube([(-.80,.86,-.30),(-.80,.86,.30)],.017,6,W)
    # drum: slotted fire box, coals, pan
    n=20 if not lod() else 9; X=-.20; o+=lathe([(.27,.67),(.29,.69),(.29,.76)],n,'p_dark').at(X,0,0); o+=lathe([(.268,.76),(.268,.90)],n,'emit_heat').at(X,0,0); o+=lathe([(.29,.90),(.29,.94),(.315,.955),(.315,.975),(.28,.975),(.27,.95)],n,'p_dark').at(X,0,0)
    for k in range(20 if not lod() else 9): a=k*2*np.pi/(20 if not lod() else 9); o+=box(.040,.145,.016,'p_dark',0,.758,.281).x(R(np.degrees(a))).at(X,0,0)
    rng=np.random.default_rng(2)
    for i in range(20 if not lod() else 5): a=i*2.4; q=.25*np.sqrt((i+.5)/20); o+=ball(.036,'emit_heat' if i%3 else 'm_soot',5,3,.7).at(X+q*np.cos(a),.955,q*np.sin(a))
    o+=lathe([(0,1.0),(.235,1.0),(.262,1.045),(.268,1.045),(.262,1.035)],n,'p_dark').at(X,0,0)
    for i in range(46 if not lod() else 9): a=i*2.4; q=.215*np.sqrt((i+.5)/46) if not lod() else .19*np.sqrt((i+.5)/9); o+=ball((.025+.004*rng.random())*(1 if not lod() else 2),'m_chestnut' if i%5 else 'm_bread',5,3,.75).at(X+q*np.cos(a),1.025+.018*(i<14),q*np.sin(a))
    o+=tube([(X+.20,1.05,.06),(X+.42,1.12,.16)],.010,5,'p_dark')
    # paper cones, sacks
    for i in range(6 if not lod() else 3): o+=lathe([(0,0),(.042,.15)],7,'m_paper').at(.22+.10*(i%3),.68,-.12+.22*(i//3)); o+=ball(.036,'m_chestnut',5,3).at(.22+.10*(i%3),.835,-.12+.22*(i//3))
    o+=lathe([(.13,.67),(.155,.74),(.14,.86),(.10,.90),(.13,.93)],10,'m_paper',sy=.9).at(.42,0,0) if False else Part()
    # awning on four posts with scalloped edge
    P=(.50,.31); 
    for sx in (-1,1):
        for sz in (-1,1): o+=box(.028,1.20,.028,'g_gold',-.02+sx*P[0],.66,sz*P[1])
    k=10; 
    for i in range(k):
        x0,x1=-.70+1.36*i/k,-.70+1.36*(i+1)/k; m='c_red' if i%2 else 'c_cream'
        for s in (-1,1):
            q=quad((x0,1.86,s*.47),(x1,1.86,s*.47),(x1,2.10,0),(x0,2.10,0),m); o+=q if s>0 else q.flip(); o+=q.flip().at(0,-.004,0) if s>0 else q.at(0,-.004,0)
            v=flat([(x0,1.86),(x0,1.80),((x0+x1)/2-.03,1.765),((x0+x1)/2+.03,1.765),(x1,1.80),(x1,1.86)],(),m,s*.47) if not lod() else flat([(x0,1.86),(x0,1.78),(x1,1.78),(x1,1.86)],(),m,s*.47); o+=v+v.flip()
    for sx in (-1,1): f=flat([(-.47,1.86),(.47,1.86),(0,2.10)],(),'c_red',0).x(R(90)).at(-.02+sx*.68,0,0); o+=f+f.flip()
    o+=rope([(-.70,1.855,.485),(.66,1.855,.485)],.026,.12,.020,3); o+=lantern(.24).at(.46,1.56,.31); o+=lantern(.24).at(-.5,1.56,.31)
    return o.part()
def table_high():
    """wine barrel with a round top and two mugs"""
    n=18 if not lod() else 8; y=np.linspace(0,.94,7 if not lod() else 4); r=.235+.055*np.sin(np.pi*y/.94); o=Bag(); ms=['w_barrel','w_b','w_barrel','w_dark'] if not lod() else ['w_barrel']
    if lod(): o+=lathe(np.column_stack([r,y]),n,'w_barrel')
    else:
        for k in range(n): o+=lathe(np.column_stack([r,y]),1,ms[(k*7)%4] if (k*7)%4!=3 else 'w_a',360/n*k,360/n*(k+1))
        for h in (.06,.28,.66,.88): q=.235+.055*np.sin(np.pi*h/.94); o+=lathe([(q+.002,h-.022),(q+.008,h-.02),(q+.008,h+.02),(q+.002,h+.022)],n,'p_dark')
    o+=lathe([(.0,.955),(.30,.955),(.31,.965),(.31,.990),(.30,1.0),(0,1.0)],24 if not lod() else 10,'w_c'); o+=mug('g_red','g_wine').x(R(30)).at(-.11,1.0,.07); o+=mug('g_cream','g_choc').x(R(200)).at(.10,1.0,-.05); o+=candle(.030,.07,'m_wax').at(.02,1.0,.17); o+=lathe([(.043,0),(.046,.09)],9,'glass_jar').at(.02,1.0,.17) if not lod() else Part(); return o.part()
def festoon_pole():
    """3.6 m pole standing in a planter, eye for the bulb strings at 3.5 m"""
    o=Bag(); o+=crate(.46,.40,.46,'w_b'); 
    for s in (-1,1): o+=box(.48,.05,.48,'w_dark',0,.02 if s<0 else .33,0,0,bottom=True) if not lod() else Part()
    o+=box(.42,.02,.42,'m_earth',0,.36,0); o+=lathe([(.040,.36),(.040,3.52),(.055,3.53),(.055,3.57),(0,3.60)],10 if not lod() else 6,'w_dark'); o+=lathe([(.05,3.44),(.055,3.45),(.055,3.49),(.05,3.50)],8,'p_dark')
    if not lod():
        for k in range(4): a=k*np.pi/2; t=np.linspace(0,2*np.pi,7); o+=tube(np.column_stack([.075*np.sin(a)+.020*np.cos(t)*np.sin(a),3.47+.020*np.sin(t),.075*np.cos(a)+.020*np.cos(t)*np.cos(a)]),.004,3,'p_dark',caps=False)
    t=np.linspace(0,1,40 if not lod() else 14); a=t*2*np.pi*6; o+=rope(np.column_stack([.062*np.cos(a),.45+2.85*t,.062*np.sin(a)]),.030,.14,.018,5,.030); o+=needles([(0,.40,0)],.21,.16,90,7); return o.part()
def needles(c,r,h,k,seed,m=('m_fir','m_fir2')):
    """low cushion of fir sprigs"""
    if lod(): return lathe([(r,0),(r*.7,h*.7),(0,h)],6,m[0]).at(*c[0])
    rng=np.random.default_rng(seed); a=rng.random(k)*2*np.pi; q=r*np.sqrt(rng.random(k)); b=np.column_stack([q*np.cos(a),0*a,q*np.sin(a)])+c[0]; d=np.column_stack([np.cos(a)*.7,.6+.6*rng.random(k),np.sin(a)*.7]); return sprigs(b,d,h,m)
def sprigs(b,d,L,m=('m_fir','m_fir2'),w=.16):
    """flat twigs: a serrated leaf of two triangles, both sides"""
    k=len(b); d=d/np.linalg.norm(d,axis=1,keepdims=True); L=np.broadcast_to(L,(k,))[:,None]; e=np.cross(d,[0,1,0]); e/=np.maximum(np.linalg.norm(e,axis=1,keepdims=True),1e-6); mid=b+d*L*.42; V=np.stack([b,mid-e*L*w,b+d*L,mid+e*L*w],1).reshape(-1,3); I=np.arange(4*k).reshape(-1,4); F=np.concatenate([I[:,[0,1,2]],I[:,[0,2,3]]]); up=np.cross(e,d); up*=np.sign(up[:,1:2]+1e-9); N=np.repeat(up*.6+d*.4+[0,.35,0],4,0); N/=np.linalg.norm(N,axis=1,keepdims=True); o=Bag(); s=np.tile(np.arange(k)%2==0,2)
    for q,mm in ((s,m[0]),(~s,m[1])): o+=from_tris(V,np.concatenate([F[q],F[q][:,::-1]]),mm,N)
    return o.part()
def crate_tree():
    """small fir in a crate, 1.75 m"""
    o=Bag(); o+=crate(.44,.36,.44,'w_a')
    if not lod():
        for z in (-1,1):
            for y in (.03,.15,.27): o+=box(.46,.09,.02,W4[int(y*10)%4],0,y,z*.225,bottom=True); o+=box(.02,.09,.46,W4[int(y*10+1)%4],z*.225,y,0,bottom=True)
    o+=box(.40,.02,.40,'m_earth',0,.31,0); o+=lathe([(.030,.3),(.022,1.2),(.006,1.66)],6,'m_bark'); rng=np.random.default_rng(6)
    if lod():
        for y,r,h in ((.42,.42,.52),(.75,.32,.48),(1.08,.21,.40),(1.36,.11,.32)): o+=lathe([(r*.35,y+.02),(r,y),(r*.42,y+h*.55),(0,y+h)],8,'m_fir')
    else:
        o+=lathe([(.12,.46),(.27,.52),(.16,.95),(.05,1.5),(0,1.62)],8,'m_fir'); B_=[];D=[];L=[]
        for i in range(330):
            t=((i+.5)/330)**.72; y=.44+1.18*t; R0=.44*(1-t)**.85+.02; a=i*2.39996; f=.45+.45*rng.random(); B_.append((R0*f*np.cos(a),y+.03,R0*f*np.sin(a))); D.append((np.cos(a+.5*rng.normal()*.6),-.05+.55*t+.25*rng.random(),np.sin(a+.5*rng.normal()*.6))); L.append(.10+.11*(1-t))
        o+=sprigs(np.array(B_),np.array(D),np.array(L),w=.20)
    k=46 if not lod() else 12
    for i in range(k): t=(i+.5)/k; a=i*2.39996; R0=(.46*(1-t)**.85+.035); o+=octa(.016 if not lod() else .030,'emit_fairy').at(R0*np.cos(a),.50+1.12*t,R0*np.sin(a))
    if not lod():
        for i in range(14): t=(i+.5)/14; a=i*2.39996+.7; R0=.45*(1-t)**.85+.03; o+=ball(.030,['b_red','b_gold','b_silver'][i%3],7,4).at(R0*np.cos(a),.50+1.02*t,R0*np.sin(a))
    o+=star(.085,'emit_star',.3).at(0,1.70,0); return o.part()
ITEMS=dict(stall_a=stall_a,stall_b=stall_b,stall_c=stall_c,stall_food=stall_food,stall_drink=stall_drink,cart_chestnut=cart_chestnut,table_high=table_high,festoon_pole=festoon_pole,crate_tree=crate_tree)
def light(m):
    L=[]
    for k,n in m.nodes.items():
        x=n['pivot'][0]
        if k.startswith('stall'): L+=[((x+a,2.04,.42),.62,WARM,.10) for a in (-.95,0,.95)]+[((x+a,2.02,1.06),.34,WARM,.08) for a in (-1.2,-.4,.4,1.2)]+[((x+a,2.75,1.62),.10,WARM,.08) for a in (-.8,.8)]
        elif k=='cart_chestnut': L+=[((x-.20,1.16,0),.16,(1,.42,.16),.12),((x-.20,.83,.34),.05,(1,.30,.08),.05),((x-.20,.83,-.34),.05,(1,.30,.08),.05),((x+.46,1.62,.31),.16,WARM,.05),((x-.5,1.62,.31),.16,WARM,.05),((x,1.80,.1),.12,WARM,.05)]
        elif k=='crate_tree': L+=[((x+.6*np.cos(a),h,.6*np.sin(a)),.07,WARM,.1) for a in (0,2.1,4.2) for h in (.6,1.2)]
        elif k=='table_high': L+=[((x+.02,1.10,.17),.05,WARM,.03)]
        else: L+=[((x+.3*np.cos(a),h,.3*np.sin(a)),.05,WARM,.1) for a in (0,2.1,4.2) for h in (.8,1.6,2.4,3.2)]
    return L
def build(m):
    it={}
    for k,f in ITEMS.items(): it[k]=f(); log(k,it[k].tris)
    m.kit(it,1.6)
SHOTS=[((0,1.7,5.2),(0,1.55,0),52),((9.8,1.7,5.0),(9.8,1.5,0),52),((4.8,1.6,3.6),(4.9,1.45,0),52),((14.8,1.6,3.6),(14.9,1.45,0),52),((19.6,1.6,3.6),(19.7,1.45,0),52),((23.4,1.6,3.6),(23.8,1.1,0),50),((-.6,1.65,2.0),(.2,1.45,.3),60),((26.6,1.7,5.2),(27.2,1.5,0),50)]
def make(L,dest,budget=None):
    reset(); m=Model('market_kit',L,0); 
    for k,b in (('b_','paint_bauble'),('c_','tri_fabric_goods'),('p_','metal_pans')):
        for n in MATS:
            if n.startswith(k) and MATS[n]['vc']: MATS[n]['vc']=b if L==0 else 'paint_goods'
    build(m); m.finalize(); m.ao(rays=48,dist=2.5); m.vlight(light(m)); m.write(dest=dest,budget=budget); return m
def vw(f,shots,out,day): view([dict(glb=f,row=0)],shots,out,day=day,w=1200,h=750)
if __name__=='__main__':
    mode=sys.argv[1] if len(sys.argv)>1 else 'fast'
    if mode=='fast': make(0,f'{TMP}/market_kit.fast.glb'); vw(f'{TMP}/market_kit.fast.glb',SHOTS,f'{TMP}/market_kit_f.png',0)
    elif mode=='fast1': make(1,f'{TMP}/market_kit.fast.glb',{'*':.5,'err':.03}); vw(f'{TMP}/market_kit.fast.glb',SHOTS,f'{TMP}/market_kit_f.png',0)
    else:
        m=make(0,f'{OUT}/market_kit.glb'); m.meta(kit=True,vertexLight='_LIGHT: linear light of the stall\'s own lamps; add baseColor * COLOR_0 * _LIGHT * k to the outgoing light',signs={k:dict(**SIGN,face='+Z') for k in ITEMS if k.startswith('stall')},title='Christmas market')
        n=make(1,f'{OUT}/market_kit_lod1.glb',{**{k:1700 for k in ITEMS if k.startswith('stall')},'cart_chestnut':1100,'table_high':220,'festoon_pole':420,'crate_tree':360,'err':.04}); m.meta(lod1='market_kit_lod1.glb',lod1Tris=n.info['tris'],lod1Kb=n.info['kb']); vw(f'{OUT}/market_kit.glb',SHOTS,f'{TMP}/market_kit_v.png',0); vw(f'{OUT}/market_kit_lod1.glb',SHOTS[:4],f'{TMP}/market_kit_l1.png',0)
