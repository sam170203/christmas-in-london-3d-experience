"""One of the two Trafalgar Square fountains (basin outline from the map: quatrefoil lobes on a square). Local axes follow the square."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'lib'))
from pipe import *; from classical import *; from sdf import *
G='tri_granite'; GL='tri_granite_light'; mat(GL,(.47,.445,.405),.72); mat('metal_bronze_green2',(.075,.115,.095),.45,.55); BZ='metal_bronze_green2'
mat('tri_basin',(.10,.26,.34),.5); mat('glass_water',(.02,.07,.09),.04,0.,alpha=.38); mat('emit_water',(.5,.7,.8),.3,0.,emit=(.62,.86,1.),strength=.55,alpha=.34)
def quatre(e=0.,n=14):
    """outline ccw offset outward by e; half square 9.1, lobe radius 3.75 centred 10.25 out"""
    pts=[]; h=9.1+e; r=3.75+e; c=10.25
    a0=-np.degrees(np.arcsin(min(1,(h-c)/r)))      # where the lobe meets the side
    for k in range(4):
        th=np.radians(np.linspace(-90-a0*-1 if False else -(90+a0*-1*-1) ,(90+a0*-1*-1),2*n+1)) if False else np.linspace(-1,1,2*n+1)*(np.pi/2+np.arcsin(min(1,(c-h)/r)))
        L=[(-h,h)] if False else []; L+=[(r*np.sin(t),c+r*np.cos(t)) for t in th]; L.append((h,h)); a=np.radians(90*k); co,s=np.cos(a),np.sin(a); pts+=[(x*co+z*s,-x*s+z*co) for x,z in L]
    return np.array(pts)
def dolphin_f(p):
    """heraldic dolphin: head low at front (+Z), body arching back and up, tail in the air"""
    P=np.array([(0,.36,.42),(0,.40,.10),(0,.62,-.22),(0,1.05,-.30),(0,1.42,-.10),(0,1.70,.12)]); r=[.24,.27,.22,.155,.10,.055]; q=p.copy(); q[...,0]=abs(q[...,0]); d=chain(q,P.tolist(),r,.12)
    d=smin(d,ell(q,(0,.44,.55),(.21,.22,.24)),.08); d=smin(d,cap2(q,(0,.40,.68),(0,.42,.98),.12,.07),.06); d=smin(d,cap2(q,(0,.27,.62),(0,.22,.86),.09,.055),.04)
    d=smin(d,ell(q,(.15,.53,.66),(.05,.05,.05)),.02); d=smin(d,cap2(q,(.05,.62,.60),(.19,.60,.55),.05,.04),.04)
    d=smin(d,ell(q,(.30,.30,.22),(.20,.04,.12),rotm(-35,'z')),.05)
    for i,(y,z) in enumerate(((.68,.28),(.80,.06),(.98,-.02),(1.18,-.06),(1.38,.02))): d=smin(d,ell(q,(0,y,z),(.035,.13,.10),rotm(-20*i,'x')),.05)
    d=smin(d,chain(q,[(0,1.66,.10),(.18,1.86,.16),(.36,1.92,.10)],[.05,.06,.02],.05),.04); return d-.006*np.sin(q[...,1]*46)*np.sin(np.arctan2(q[...,0],q[...,2]+.1)*13)*(p[...,1]>.5)
def triton_f(p):
    """half-figure rising from the water holding a dolphin: broad simplified bronze"""
    q=p.copy(); x=q[...,0]; q[...,0]=abs(x); d=chain(q,[(0,.0,-.1),(0,.45,-.02),(0,.95,.02)],[.34,.22,.27],.15); d=smin(d,ell(q,(.14,1.05,.08),(.17,.15,.13)),.06); d=smin(d,ell(q,(.30,1.16,0),(.12,.12,.12)),.06); d=smin(d,cap2(q,(0,1.15,0),(0,1.36,.03),.085),.05)
    h=ell(q,(0,1.52,.05),(.115,.155,.135)); h=smin(h,ell(q,(0,1.49,.18),(.025,.04,.035)),.03); h=smin(h,ell(q,(0,1.60,-.02),(.145,.13,.15))-.012*np.sin(x*60)*np.sin(q[...,1]*55),.03); d=smin(d,h,.03)
    r=p; d=smin(d,chain(r,[(.36,1.16,0),(.55,.95,.18),(.38,.80,.48)],[.09,.075,.055],.05),.05); d=smin(d,chain(r,[(-.36,1.16,0),(-.60,1.22,.22),(-.36,1.44,.42)],[.09,.075,.05],.05),.05); d=smin(d,chain(r,[(-.03,1.47,.20),(-.22,1.52,.38),(-.46,1.64,.60),(-.58,1.78,.66)],[.022,.05,.10,.125],.04),.03); d=smax(d,-ell(r,(-.62,1.86,.70),(.09,.11,.09)),.02)
    for s in (-1,1): d=smin(d,chain(r,[(s*.12,.15,-.1),(s*.55,.12,-.45),(s*.95,.05,-.30),(s*1.15,.30,-.05),(s*1.30,.62,.0)],[.24,.19,.14,.09,.05],.1),.12); d=smin(d,chain(r,[(s*1.29,.60,0),(s*1.16,.80,.05),(s*1.02,.86,.10)],[.05,.055,.012],.02),.03); d=smin(d,chain(r,[(s*1.29,.60,0),(s*1.48,.74,-.03),(s*1.62,.72,-.05)],[.05,.055,.012],.02),.03)
    return d-.004*np.sin(q[...,1]*50)*np.sin(np.arctan2(x,q[...,2])*14)*(q[...,1]<.5)
def arc(p0,p1,h,n=9):
    t=np.linspace(0,1,n); p0,p1=np.array(p0,float),np.array(p1,float); P=p0+(p1-p0)*t[:,None]; P[:,1]+=4*h*t*(1-t); return P
def build(m):
    set_det(3); L=lod(); o=Bag(); wall_=mould(('l',0,.10),('l',-.06,.03),('l',0,.42),('cy',.07,.07),('to',0,.16),('l',-.06,0)); n=14 if not L else 5
    out=plan(quatre(.55,n)); o+=prism(quatre(.95,n),0,.07,G,.02,holes=[plan(quatre(.3,n))]); o+=sweep(wall_+[0,.07],out,GL,closed=True,mx=5); inn=plan(quatre(0,n)); top=.07+wall_[-1][1]; q=np.vstack([out-offs(out,1,True)*-wall_[-1][0],]); 
    a=np.vstack([q,q[:1]]); c=np.vstack([inn,inn[:1]]); P=np.stack([np.column_stack([a[:,0],np.full(len(a),top),a[:,1]]),np.column_stack([c[:,0],np.full(len(c),top-.02),c[:,1]])]); o+=grid(P,GL); o+=sweep([(0,top-.02),(0,.10)],inn,'tri_basin',closed=True) if False else grid(np.stack([np.column_stack([c[:,0],np.full(len(c),top-.02),c[:,1]]),np.column_stack([c[:,0],np.full(len(c),.04),c[:,1]])]),'tri_basin')
    for r in (inn,): 
        o+=cap(r,.04,'tri_basin')
    w=Bag(); w+=cap(inn*.999,.50,'glass_water'); m.add(w.part(),'water')
    # centre: stepped octagon, clustered stem, tazza, upper basin
    o+=prism(ngon(8,3.1),.04,.62,GL,.05); o+=prism(ngon(8,1.75),.62,.95,GL,.05); o+=sweep(mould(('l',0,.20),('cy',-.10,.12),('l',0,.42),('cv',.12,.14),('l',0,.08),('l',-.14,.05)),plan(ngon(8,1.15)),GL,closed=True).at(y=.95); y=.95+1.01
    o+=lathe(mould(('l',0,.08),('to',0,.12),('l',-.05,0),('cv',-.22,.26),('l',0,.30),('to',0,.10),('l',0,.06))+[.62,y],24,GL); yb=y+.92
    a=np.linspace(0,1,9); o+=lathe(np.vstack([np.column_stack([.36+1.62*a**.72,yb+.62*a**1.7]),[(2.02,yb+.64),(2.06,yb+.70),(2.02,yb+.76),(1.92,yb+.77),(1.86,yb+.66),(1.2,yb+.42),(.3,yb+.36)]]),36,GL)
    for k in range(16): o+=slab(.10,.16,.05,GL,0,yb+.42,1.70).x(R(22.5*k)) if False else Part()
    o+=lathe([(.34,yb+.36),(.26,yb+.55),(.20,yb+.95),(.26,yb+1.02),(.30,yb+1.08),(.62,yb+1.26),(.70,yb+1.34),(.70,yb+1.40),(.60,yb+1.36),(.12,yb+1.30),(.10,yb+1.55),(0,yb+1.58)],24,GL)
    dl=sculpt(dolphin_f,(-.6,-.02,-.65),(.6,2.1,1.1),.022,300 if L else 2600,BZ); 
    for k in range(4): o+=dl.at(0,.93,1.18,ry=0,s_=.72).x(R(45+90*k))
    tr=sculpt(triton_f,(-1.75,-.2,-.9),(1.75,2.05,.95),.028,350 if L else 3400,BZ)
    for k in range(4): o+=prism(ngon(8,1.0),.04,.56,G,.04).at(0,0,9.3).x(R(90*k)); o+=tr.at(0,.52,9.3,s_=.95).x(R(90*k))
    m.add(o.part())
    # water in the air: lit jets (own node so it can sway or be switched off)
    j=Bag(); E='emit_water'; yj=yb+1.5
    hh=2.9; t=np.linspace(0,1,8); j+=tube(np.column_stack([0*t,yj+hh*t,0*t]),.05+.16*t**1.6*(1-t**6*.6),9,E,caps=False)
    for k in range(10): a=np.radians(36*k); j+=tube(arc((.03*np.sin(a),yj+hh*.93,.03*np.cos(a)),(.62*np.sin(a),yb+1.42,.62*np.cos(a)),.25,8),np.linspace(.09,.03,8),5,E,caps=False)
    for k in range(4):
        for s in (-1,0,1): a=np.radians(90*k+s*9); b_=np.radians(90*k+s*16); j+=tube(arc((8.7*np.sin(a),1.75,8.7*np.cos(a)),(3.9*np.sin(b_),.5,3.9*np.cos(b_)),2.1+.3*(s==0),11),np.linspace(.025,.075,11),5,E,caps=False)
        a=np.radians(45+90*k); j+=tube(arc((1.9*np.sin(a),1.42,1.9*np.cos(a)),(4.9*np.sin(a),.5,4.9*np.cos(a)),.9,9),np.linspace(.03,.07,9),5,E,caps=False)
    for k in range(40):
        a=np.radians(9*k+(k%3)*1.5); r0=2.03; j+=tube([(r0*np.sin(a),yb+.68,r0*np.cos(a)),(1.05*r0*np.sin(a),yb*.72,1.05*r0*np.cos(a)),(1.09*r0*np.sin(a),.66,1.09*r0*np.cos(a))],[.030,.022,.036+.012*(k%4)],3,E,caps=False)
    for R0,rad in ((0,2.6),): j+=lathe([(rad+.35,.505),(rad,.53),(rad-.45,.515)],30,E)
    for k in range(4): a=np.radians(90*k); j+=lathe([(.75,.505),(.4,.56),(0,.52)],12,E).at(3.95*np.sin(a),0,3.95*np.cos(a)); a+=np.pi/4; j+=lathe([(.55,.505),(.3,.55),(0,.52)],12,E).at(4.9*np.sin(a),0,4.9*np.cos(a))
    m.add(j.part(),'jets')
    for k in range(4):
        c,s=np.cos(np.radians(90*k)),np.sin(np.radians(90*k)); f=lambda x,z:(x*c+z*s,-x*s+z*c)
        for x,z in ((0,12.3),(6.8,6.8),(-2.4,6.4),(2.4,6.4)): X,Z=f(x,z); m.point((X,.33,Z),22,(.18,.62,1.),.12)
        X,Z=f(1.6,4.4); m.flood((X,.45,Z),(0,2.6,0),1.0,(.55,.82,1.),80); X,Z=f(0,7.0); m.flood((X,.5,Z),(X*1.33,1.6,Z*1.33),1.1,(.6,.85,1),85); X,Z=f(3.1,10.4); m.flood((X,.5,Z),(X*.5,1.4,Z*.9),.7,3000,90)
        X,Z=f(0,1.4); m.point((X,yb+.75,Z),7,(.5,.8,1.),.05)
if __name__=='__main__':
    pl=quatre(.55,3); c=[[round(float(x),2),round(float(z),2)] for x,z in plan(pl)]
    run('fountain',build,[((8,1.7,24),(0,1.8,0),62),((3.5,1.7,16.2),(0,1.5,7),60)],world=(436.7,0,228.2),yaw=15.3,light=(1024,512),vk=dict(),
      meta=dict(title='Trafalgar Square fountain',instances=[dict(position=[436.7,0,228.2],yaw=0.267),dict(position=[485.5,0,215.3],yaw=0.267)],collision=[dict(poly=c,height=.75)],nodes=dict(water='basin surface',jets='water in the air')))
