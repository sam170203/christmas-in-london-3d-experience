"""Nelson's Column. Pedestal/step heights from OSM building parts, totals from the 2006 survey (51.6 m)."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'lib')); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from pipe import *; from classical import *; from sdf import *; import lion as LN
mat('tri_granite_light',(.47,.445,.405),.72)
G,GL,BZ='tri_granite','tri_granite_light','metal_bronze'
def nelson_field(p):
    x,y,z=p[...,0],p[...,1],p[...,2]; q=p.copy(); q[...,0]=abs(x); X=q[...,0]        # human units: metres at 1.80 m tall, bicorne top 1.86
    d=chain(q,[(.115,.02,.0),(.105,.45,.005),(.095,.86,.0)],[.052,.062,.088],.04); d=smin(d,cap2(q,(.115,.045,.0),(.135,.035,.15),.047,.040),.03)      # legs, shoes
    d=smin(d,ell(q,(0,1.18,.0),(.185,.33,.125)),.05); d=smin(d,ell(q,(0,1.35,.01),(.205,.16,.125)),.05)                                      # torso
    coat=ell(q,(0,.80,-.075),(.21,.56,.095)); coat=smax(coat,-(z+.005+.25*(y-.80)*0),.03); coat=smin(coat,ell(q,(.13,.98,-.02),(.085,.24,.12)),.05); d=smin(d,coat-.008*np.sin(X*70)*ss(1.,.6,y),.03)
    d=smin(d,ell(q,(.20,1.445,.0),(.085,.045,.075)),.02)                               # epaulettes
    r=np.stack([x,y,z],-1); la=chain(r,[(.215,1.42,.0),(.285,1.16,-.015),(.20,.96,.13)],[.062,.052,.040],.03); la=smin(la,ell(r,(.185,.945,.15),(.045,.042,.05)),.02); d=smin(d,la,.03)   # left arm to the hilt
    ra=chain(r,[(-.215,1.42,.0),(-.275,1.18,.02),(-.10,1.20,.135)],[.062,.052,.034],.03); d=smin(d,ra,.03)          # empty right sleeve pinned across the chest
    d=smin(d,cap2(r,(.19,.97,.16),(.21,.03,.19),.014,.011),.008); d=smin(d,cap2(r,(.14,.93,.16),(.24,.93,.16),.012),.008)      # sword held upright
    d=smin(d,cap2(q,(0,1.46,.0),(0,1.58,.01),.058,.052),.03); hd=ell(q,(0,1.655,.015),(.073,.105,.090)); hd=smin(hd,ell(q,(0,1.645,.108),(.014,.026,.05)),.02); hd=smin(hd,ell(q,(0,1.585,.06),(.035,.025,.035)),.02); d=smin(d,hd,.02)
    hat=ell(q,(0,1.745,.0),(.235,.105,.075)); hat=smax(hat,-ell(q,(0,1.655,.0),(.35,.055,.2)),.02); hat=smin(hat,cap2(q,(0,1.80,.02),(.21,1.715,.015),.030,.018),.02); d=smin(d,hat,.012)
    lap=cap2(q,(.035,1.44,.115),(.075,1.02,.115),.018,.02); d=smin(d,lap,.02); d=np.minimum(d,ell(r,(.09,1.27,.13),(.03,.03,.012)))
    rope=smin(ell(r,(0,.12,-.22),(.17,.11,.13)),cap2(r,(0,.0,-.22),(0,.35,-.2),.07),.04)-.008*np.sin(y*150); d=smin(d,rope,.02)
    b=rbox(r,(0,-.02,-.03),(.26,.03,.30),.01); return np.minimum(d,b)
def relief(seed,m,W=5.,n=58):
    """bronze battle relief as a displaced sheet: crowded figures, mast, rigging, flag"""
    rng=np.random.default_rng(seed); figs=[]
    for row,(y0,cnt,sc,dep) in enumerate(((2.75,6,1.25,.06),(1.30,6,1.32,.15),(.12,4,1.42,.28))):
        for i in range(cnt):
            x=-W/2+W*(i+.5)/cnt+rng.uniform(-.13,.13); figs.append((x,y0+rng.uniform(-.1,.1),sc*rng.uniform(.93,1.05),rng.uniform(-.45,.45) if row<2 else rng.uniform(-.7,.7),rng.uniform(0,1,6),dep))
    def seg(P,a,b,r): a,b=np.array(a),np.array(b); d=b-a; h=np.clip(((P-a)@d)/(d@d),0,1); q=np.linalg.norm(P-a-h[...,None]*d,axis=-1)/r; return np.sqrt(np.clip(1-q*q,0,1))*r
    def H(P):
        x,y=P[...,0],P[...,1]; h=.03+.02*np.sin(y*7+np.sin(x*3)*1.2)*(y<3.4)+.03*np.maximum(noise3(np.dstack([x*1.6,y*1.6,x*0]),seed),0)*(y>3)
        h=np.maximum(h,seg(P,(-1.05,.2),(-.75,4.95),.19)); h=np.maximum(h,seg(P,(1.35,1.2),(1.7,4.95),.16)); h=np.maximum(h,seg(P,(-2.3,4.35),(.9,4.05),.11))
        for k in range(5): h=np.maximum(h,seg(P,(-.75,4.9),(-2.5+k*.35,2.4),.05)); h=np.maximum(h,seg(P,(1.7,4.9),(.4+k*.42,2.6),.05))
        fl=np.clip(1-abs((x-.45)/.85)**4-abs((y-4.42-.1*np.sin(x*5))/.42)**4,0,1); h=np.maximum(h,fl*(.12+.05*np.sin(x*9+y*2)))
        for (fx,fy,s,ln,r,dep) in figs:
            hip=np.array([fx,fy+.85*s]); ch=hip+np.array([np.sin(ln),np.cos(ln)])*.45*s; hd=ch+np.array([np.sin(ln*1.3),np.cos(ln*1.3)])*.30*s; f=np.zeros(P.shape[:2]) if P.ndim==3 else np.zeros(len(P))
            f=np.maximum(f,seg(P,hip,ch,.155*s)); f=np.maximum(f,seg(P,ch+[-.15*s,-.03],ch+[.15*s,-.03],.12*s)); f=np.maximum(f,seg(P,hip+[-.05*s,-.05],hip+[.05*s,-.3*s],.17*s)*.8); e_=seg(P,hd,hd+[.0,.035],.125*s); f=np.maximum(f,e_+.03*(e_>0))
            for sd,q in ((-1,0),(1,1)):
                kn=hip+np.array([sd*(.07+.22*r[q]),-.40])*s; ft=kn+np.array([sd*(.04-.20*r[q+2]),-.42])*s; f=np.maximum(f,seg(P,hip+[sd*.06*s,0],kn,.105*s)); f=np.maximum(f,seg(P,kn,ft,.075*s))
                el=ch+np.array([sd*(.22+.1*r[q]),-.18+.36*r[q+4]])*s; ha=el+np.array([sd*(.20-.42*r[q+2]),.22*(r[q+4]*2-.7)])*s; f=np.maximum(f,seg(P,ch+[sd*.14*s,.05],el,.075*s)); f=np.maximum(f,seg(P,el,ha,.058*s))
            h=np.maximum(h,np.where(f>0,f*1.0+dep,0))
        return h
    if lod(): n=8
    u=np.linspace(-W/2,W/2,n+1); v=np.linspace(0,W,n+1); g=np.stack(np.meshgrid(u,v),-1); e=.02
    h=H(g); hx=(H(g+[e,0])-H(g-[e,0]))/(2*e); hy=(H(g+[0,e])-H(g-[0,e]))/(2*e); N=np.stack([-hx,-hy,np.ones_like(hx)],-1); N/=np.linalg.norm(N,axis=-1,keepdims=True)
    p=grid(np.dstack([g,h]),m); 
    if not lod(): p.N=N.reshape(-1,3)
    return p
def build(m):
    o=Bag(); L=lod()
    # platform with four diagonal lion plinths (outline measured on the map, regularised)
    a,wd,re=6.33,1.46,16.45; s2=np.sqrt(.5)
    def outline(e=0.):
        pts=[]
        for k in range(4):
            c,s=np.cos(np.radians(-90*k)),np.sin(np.radians(-90*k)); A=a+e; W=wd+e; t=A-W*np.sqrt(2)     # points of the front side then the front-right arm
            loc=[(t,A)]; u=np.array([s2,s2]); v=np.array([s2,-s2]); loc+= [tuple(u*(re+e)-v*W),tuple(u*(re+e)+v*W)]
            pts+= [(x*c-z*s,x*s+z*c) for x,z in loc]
        return np.array(pts)
    H1=1.75; top=2.45
    o+=prism(outline(.55),0,.16,G,.02); o+=prism(outline(.28),.16,.32,G,.02,mx=6)
    pr=mould(('l',0,.18),('cy',-.07,.09),('l',0,H1-.32-.27-.24),('cv',.05,.07),('l',.03,0),('l',0,.12),('cr',-.02,.05)); o+=sweep(pr+[.0,.32],plan(outline()),G,closed=True,mx=5.); o+=cap(outline(-.02),.32+pr[-1][1],G)
    yb=.32+pr[-1][1]
    # upper course of the lion plinths
    for k in range(4):
        P=Bag(); w=2.62; l=6.75; q=core_ch(rectp(w,l),.03); P+=sweep(mould(('l',0,.10),('cy',-.06,.07),('l',0,top-yb-.36),('cy',.07,.08),('l',0,.08),('l',-.05,.03)),plan(q),GL,closed=True); P+=cap(q*.96,top-yb,GL); o+=P.at(0,yb,13.05).x(R(45+90*k))
    # great steps
    z0=yb
    for i in range(6): hs=5.45-.36*i; o+=prism(core_ch(rectp(2*hs,2*hs),.03),z0+i*.49,z0+(i+1)*.49,GL,.03)
    yp=z0+6*.49
    # pedestal
    hs=3.32; q=rectp(2*hs,2*hs); o+=sweep(np.vstack([mould(('l',0,.62),('l',-.05,.05),('to',0,.24),('l',-.06,0),('l',0,.06),('cv',-.20,.24),('l',-.05,.0),('l',0,.05))]),plan(q),GL,closed=True); o[-1]=o[-1].at(y=yp)
    yd=yp+1.26; hd=2.94; yt=11.95; 
    for k in range(4):
        F=Bag(); W=5.0; y0=yd+.42; F+=flat([(-hd,yd),(hd,yd),(hd,yt),(-hd,yt)],[[(-W/2,y0),(W/2,y0),(W/2,y0+W),(-W/2,y0+W)]],GL,hd); r=np.array([(W/2,y0),(W/2,y0+W),(-W/2,y0+W),(-W/2,y0)]); F+=reveal([(-W/2,y0),(W/2,y0),(W/2,y0+W),(-W/2,y0+W)],.16,GL,hd)
        F+=relief(11+k,BZ).at(0,y0,hd-.15); o+=F.x(R(90*k))
        fr=around(np.array([(W/2,y0),(W/2,y0+W),(-W/2,y0+W),(-W/2,y0)]),mould(('l',-.12,0),('l',0,.05),('ov',.10,.05),('l',.02,-.04),('l',0,-.06)),BZ,hd-.02,closed=True); o+=fr.x(R(90*k))
    q=plan(rectp(2*hd,2*hd)); c=mould(('cy',.07,.12),('l',.02,0),('l',0,.30),('cy',.10,.12),('ov',.10,.10),('l',.24,0),('l',0,.17),('l',.03,0),('cr',.13,.17),('l',0,.05),('l',-.45,.10)); o+=sweep(c+[0,yt],q,GL,closed=True); yc=yt+c[-1][1]
    o+=dentils(q,True,yt+.66,.09,.09,.13,.09,GL,.20)
    o+=prism(rectp(5.4,5.4),yc,yc+.42,GL,.04); o+=prism(rectp(4.9,4.9),yc+.42,14.0,GL,.03)
    # oak-leaf torus + Attic base, shaft, bronze capital
    D=3.05; H=30.4; m.add(o.part()); o=Bag(); b,hb=attic_base(D,GL); o+=b.at(y=14.); hc=3.45
    o+=shaft(D,H-hb-hc,GL,24,5,7,top=.86).at(y=14+hb); o+=corinthian_cap(D,BZ,hc).at(y=14+H-hc); yq=14+H
    o+=prism(rectp(3.75,3.75),yq,yq+.28,GL,.04,bottom=True); o+=lathe(mould(('l',0,.16),('to',0,.14),('l',-.06,0),('l',0,.78),('l',.05,0),('ov',.10,.12),('l',0,.10),('l',-1.5,.03))+[1.42,yq+.28],28,GL)
    m.add(o.part()); ys=yq+.28+1.33
    st=sculpt(nelson_field,(-.42,-.06,-.42),(.42,1.95,.36),.011,(900 if L else 7000),'tri_portland',e=.006); k=(51.6-ys)/1.875; m.add(st.x(T(0,ys+.05*k,0)@S(k)))
    ln=LN.lion(500 if L else 11500,BZ,.05 if L else .028)
    for i in range(4): m.add(ln.x(R(45+90*i)@T(0,top+.10,13.3)@S(1.0))); m.add(prism(core_ch(rectp(2.3,6.35),.04),top-.02,top+.12,BZ,.02).at(0,0,13.1).x(R(45+90*i)))
    # floodlighting: distant masts for the shaft and statue, uplighters set in the paving between the lions
    for k in range(4):
        a=np.radians(20+90*k); p=(30*np.sin(a),7,30*np.cos(a)); m.flood(p,(0,25,0),.36,3500,52,1.); m.flood(p,(0,44.5,0),.42,3500,22,1.); m.flood(p,(0,8,0),.20,3000,50,1.)
        t=R(90*k)[:3,:3]
        for s in (-1,1): m.flood(tuple(t@np.array([s*3.4,.3,13.5])),tuple(t@np.array([s*.8,9.5,3])),.34,2700,62,1.,.15)
        t=R(45+90*k)[:3,:3]
        for s in (-1,1): m.flood(tuple(t@np.array([s*7.5,.3,21.5])),tuple(t@np.array([0,3.9,13.4])),.75,3000,70,1.,.12)
if __name__=='__main__':
    J=16.2; q=lambda k:R(k)[:3,:3]
    run('nelson',build,[((9,1.7,48),(0,27,0),88),((15,1.7,22),(8,4.2,8),52),((2.5,2.2,14),(0,9,0),70),((3,40,9),(0,45,0),60)],world=(469.1,0,255.1),yaw=15.6,light=(2048,512),
      meta=dict(title="Nelson's Column",collision=[dict(poly=[[round(float(x),2),round(float(z),2)] for x,z in np.array([(4.27,6.33),(10.6,12.66),(12.66,10.6),(6.33,4.27),(6.33,-4.27),(12.66,-10.6),(10.6,-12.66),(4.27,-6.33),(-4.27,-6.33),(-10.6,-12.66),(-12.66,-10.6),(-6.33,-4.27),(-6.33,4.27),(-12.66,10.6),(-10.6,12.66),(-4.27,6.33)])],height=1.75)],
      viewpoints=[dict(pos=[9,1.7,36],look=[0,24,0]),dict(pos=[16,1.7,24],look=[9,4,9])]))
