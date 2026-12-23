"""London Eye. Wheel plane = XY, axis = Z; +Z faces the river and Westminster, the A-frame stands on the bank behind (-Z). Sizes from the detailed map model."""
import sys; sys.path.insert(0,'lib')
from pipe import *; from core import *; from classical import *; import classical, core
mat('paint_eye',(.74,.76,.78),.32); mat('glass_capsule',(.62,.74,.82),.05,alpha=.22,double=True); mat('emit_eye',emit=(1,.035,.09),strength=7.); mat('emit_capsule',emit=(1,.86,.74),strength=2.4); mat('metal_cable',(.55,.57,.60),.35,.8); mat('rubber',(.02,.02,.022),.7)
mat('tri_concrete',(.36,.36,.35),.8); mat('tri_deck_grey',(.18,.185,.19),.7); mat('glass_rail',(.6,.7,.75),.05,alpha=.18,double=True); mat('metal_steel',(.42,.43,.45),.35,.7); mat('emit_strip',emit=(1,.90,.78),strength=5.); mat('paint_dark',(.05,.055,.065),.5)
W,EY='paint_eye','emit_eye'; HY=69.; RO,RI,ZR,RC=60.7,55.0,4.1,65.35; N=32
pol=lambda r,a,z=0.:(r*np.sin(a),r*np.cos(a),z)
def ring(r,z,rad,m,seg,n=5): t=np.linspace(0,2*np.pi,seg,endpoint=False); return tube([pol(r,a,z) for a in t],rad,n,m,closed=True)
def capsule():
    """glass ovoid, axis along Z, 8 x 4 m; hoops, ribs, end rings"""
    o=Bag(); a=np.linspace(-np.pi/2*.93,np.pi/2*.93,9 if not lod() else 5); rr=2.0*np.cos(a)**.62; zz=4.0*np.sin(a)/np.sin(a[-1]); o+=lathe(np.column_stack([rr,zz]),14 if not lod() else 10,'glass_capsule'); f=lambda z:np.interp(z,zz,rr)
    for z,r,h in ((-1.35,.07,1),(1.35,.07,1),(-3.05,.05,0),(3.05,.05,0),(0,.045,0)):
        if lod() and not h: continue
        q=f(z)+.02; o+=lathe([(q,z-r*1.5),(q+r,z),(q,z+r*1.5)],14,W)
    for s in (-1,1): o+=lathe([(f(s*4.)+.0,0),(f(s*4.)+.05,.05),(0,.16)] if s>0 else [(0,-.16),(f(s*4.)+.05,-.05),(f(s*4.),0)],10,W).at(0,s*3.98,0)
    if not lod():
        for k in range(7): o+=tube(np.column_stack([0*zz,zz,rr+.015]),.035,3,W,caps=False).x(R(360/7*k))
    # lamps along the inside of the crown and round the ends: seen as a warm glow from every side
    for s in (-1,1): o+=lathe([(f(3.3)-.32,s*3.3-.05),(f(3.3)-.16,s*3.3),(f(3.3)-.32,s*3.3+.05)],10,'emit_capsule')
    return o.part().x(R(90,'x'))
def floor():
    """level parts of a capsule: floor, bench, belly with the plant underneath, ceiling light"""
    o=Bag(); z=np.linspace(-3.3,3.3,9); w=1.72*np.sqrt(np.clip(1-(z/3.95)**2,0,1)); p=[(w[i],z[i]) for i in range(9)]+[(-w[i],z[i]) for i in range(8,-1,-1)]; o+=cap(plan(p),-.95,'tri_deck_grey')
    pr=[(-.75,-2.12),(-.35,-1.95),(-.05,-1.5),(0,-1.0),(-.03,-.95)]; o+=sweep(pr,plan(p),W,closed=True); o+=cap(plan(np.array(p)*[.55,.80]),-2.12,W,down=True)
    if not lod(): o+=box(.95,.12,2.6,'tri_wood',0,-.52,0,.02,bottom=True); o+=box(.6,.42,2.1,W,0,-.95,0); o+=box(.10,.05,4.4,'emit_capsule',0,1.62,0,bottom=True)
    return o.part()
def wheel():
    o=Bag(); seg=96 if not lod() else 32
    for z in (-ZR,ZR): o+=ring(RO,z,.32,W,seg,6)
    o+=ring(RI,0,.36,W,seg,6)
    for z in (-ZR,ZR): o+=ring(RO-.42,z*.97,.07 if not lod() else .16,EY,seg,4)
    o+=ring(RI+.46,0,.07 if not lod() else .16,EY,seg,4)
    n=64 if not lod() else 32
    for k in range(n):
        a=2*np.pi*k/n; b=2*np.pi*(k+.5)/n; c=2*np.pi*(k+1)/n; q=4 if not lod() else 3
        o+=tube([pol(RO,a,-ZR),pol(RO,a,ZR)],.16,q,W,caps=False)
        for s in (-1,1):
            o+=tube([pol(RO,a,s*ZR),pol(RI,b if not lod() else a)],.15,q,W,caps=False)
            if not lod(): o+=tube([pol(RI,b),pol(RO,c,s*ZR)],.15,q,W,caps=False)
        if not lod(): o+=tube([pol(RO,a,-ZR*(-1)**k),pol(RO,c,ZR*(-1)**k)],.10,3,W,caps=False)
    if not lod():
        for k in range(64):      # spokes and rotation cables
            a=2*np.pi*(k+.5)/64; o+=tube([pol(2.1,a,(-1)**k*4.0),pol(RI-.2,a)],.045,3,'metal_cable',caps=False)
        for k in range(16): a=2*np.pi*k/16; o+=tube([pol(2.3,a+1.3*(-1)**k,(-1)**(k//2)*2.2),pol(RI-.2,a)],.05,3,'metal_cable',caps=False)
    else:
        for k in range(16): a=2*np.pi*k/16; o+=tube([pol(2.,a),pol(RI,a)],.10,3,'metal_cable',caps=False)
    # hub
    o+=lathe([(0,-5.2),(1.5,-5.2),(1.5,-4.6),(2.35,-4.5),(2.35,-3.7),(1.65,-3.5),(1.65,3.5),(2.35,3.7),(2.35,4.5),(1.5,4.6),(1.3,5.4),(.6,5.7),(0,5.75)],24,W).x(R(90,'x')); o+=lathe([(2.38,-4.15),(2.46,-4.1),(2.38,-4.05)],24,EY).x(R(90,'x')); o+=lathe([(2.38,4.05),(2.46,4.1),(2.38,4.15)],24,EY).x(R(90,'x'))
    c=capsule(); F=Bag(); fl=floor()
    for k in range(N):
        a=2*np.pi*(k+.31)/N; p=pol(RC,a); o+=c.at(*p).dens(.8); F+=fl.at(*p).dens(.6)
        if not lod():     # two mounting rings and their brackets
            for z in (-1.75,1.75):
                M=T(*p)@R(-np.degrees(a),'z'); o+=lathe([(2.10,-.10),(2.32,-.10),(2.32,.10),(2.10,.10)],14,W).x(R(90,'x')).at(0,0,z).x(M)
                for s in (-1,1): o+=tube([(s*1.55,-1.65,z),(s*2.1,RO-RC,np.sign(z)*ZR)],.12,4,W,caps=False).x(M)
    return o.part(),F.part()
def frame_():
    """A-frame legs, spindle, back stays, anchorages"""
    o=Bag(); n=22
    for s in (-1,1):
        P=np.array([(s*12.6,.4,-37.0),(s*11.6,6.,-34.6),(s*6.2,37.6,-20.9),(s*4.0,51.,-14.4),(s*1.25,67.2,-6.9)]); t=np.linspace(0,1,9 if not lod() else 4); a,b=P[0],P[-1]; q=a+(b-a)*t[:,None]; r=np.interp(t,[0,.12,.45,.8,1],[.85,1.15,1.38,1.05,.62]); o+=tube(q,r,n,W); o+=box(4.6,.5,4.6,'tri_concrete',s*12.7,0,-37.2,.05); o+=lathe([(1.3,.5),(1.3,.7),(1.0,.9),(.9,1.6)],20,'metal_steel').at(s*12.55,0,-36.9)
        o+=tube([(s*1.3,67.0,-7.0),(s*.3,69.,-7.4)],.62,12,W)
        for d in (-.55,.55): o+=tube([(s*.5+d*.2,68.8,-18.6),(s*1.2+d,1.9,-75.0)],.085 if not lod() else .12,5 if not lod() else 3,'metal_cable',caps=False)
    o+=lathe([(0,-19.4),(.7,-19.3),(1.0,-18.8),(1.0,-8.4),(1.35,-8.2),(1.35,-6.2),(1.05,-6.0),(1.05,-5.)],20,W).x(R(90,'x')).at(0,HY,0); o+=prism(rectp(4.4,5.2,.1,-75.6),0,1.3,'tri_concrete',.06); o+=box(3.2,.9,2.0,'metal_steel',0,1.2,-75.2,.05); return o.part()
def platform():
    """boarding platform, canopy and the drive towers that hold the rim"""
    o=Bag(); D='tri_deck_grey'
    o+=prism(rectp(50.6,8.4,-3.9,-9.7),.55,1.0,D,.04,bottom=True); o+=prism(rectp(12.4,3.2,0,-5.3),1.0,1.6,W,.04); 
    for x,w in ((-10.4,9),(10.6,9)): o+=prism(rectp(w,3.0,x,-5.4),1.0,1.45,W,.03)
    for i in range(3): o+=box(50.6 if i<2 else 0.01,.45,.8,'paint_dark',-3.9,.1,-13.2+3.5*i,bottom=True)
    for x in np.arange(-26,30,8.4):
        for z in (-12.6,-7.0): o+=lathe([(.42,-8),(.42,.6)],12,'paint_dark').at(x,0,z)
    o+=quad((21.4,1.0,-6.9),(31.6,.12,-6.9),(31.6,.12,-13.7),(21.4,1.0,-13.7),D); o+=quad((21.4,.4,-6.9),(31.6,-.4,-6.9),(31.6,.12,-6.9),(21.4,1.0,-6.9),W)
    # canopy
    o+=prism(rectp(60.6,5.8,1.3,-9.9),4.40,4.56,W,.03,bottom=True); 
    for z in (-8.2,-11.6): o+=box(58,.04,.10,'emit_strip',1.3,4.37,z,bottom=True)
    for x in np.arange(-26.6,31,8.2): o+=lathe([(.11,.9),(.09,2.8),(.09,4.4)],10,W).at(x,0,-9.9); [o.append(tube([(x,3.4,-9.9),(x,4.38,-9.9+s*2.4)],.05,5,W,caps=False)) for s in (-1,1)]
    if not lod():
        for z,x0,x1 in ((-13.6,-28.9,21.2),(-6.9,-28.9,-15.4),(-6.9,15.4,21.2)):
            o+=quad((x0,1.05,z),(x1,1.05,z),(x1,2.05,z),(x0,2.05,z),'glass_rail'); o+=bar((x0,2.10,z),(x1,2.10,z),.07,.05,'metal_steel')
            for x in np.arange(x0,x1+.1,2.1): o+=bar((x,1.0,z),(x,2.1,z),.05,.05,'metal_steel')
    # rim restraint and drive towers
    for s in (-1,1):
        X=24.95*s; o+=prism(rectp(6.7,12.9,X,-.9),.3,4.3,W,.08); o+=prism(rectp(7.2,13.4,X,-.9),4.3,4.55,'metal_steel',.03,bottom=True); o+=prism(rectp(7.4,13.6,X,-.9),-.4,.3,'paint_dark',.03,bottom=True)
        for x in (-2.3,2.3):
            for z in (-4.2,3.2): o+=lathe([(.55,-8),(.55,-.4)],12,'paint_dark').at(X+x,0,z)
        for z in (-5.5,5.5):
            for x,h in ((28.1*s,13.4),(21.7*s,10.9)): o+=box(.8,h-4.5,.8,W,x,4.5,z,.05)
            a,b=(31.*s,14.6,z*1.0),(17.2*s,8.9,z*1.0); o+=bar(a,b,1.5,1.15,W,ends=True); o+=tube([(21.7*s,4.6,z),(28.1*s,12.4,z)],.16,6,W,caps=False)
            if not lod(): 
                for k in range(4): t=(k+.5)/4; c=np.array(a)+(np.array(b)-np.array(a))*t; o+=lathe([(0,-.16),(.52,-.16),(.60,-.08),(.60,.08),(.52,.16),(0,.16)],16,'rubber').x(R(90,'x')).at(c[0]+.2*s,c[1]+.95,z*.86)
        for z in (-7.36,5.56): 
            if not lod(): [o.append(box(1.4,.9,.06,'paint_dark',X+x,2.4,z-.03 if z<0 else z-.03)) for x in (-2,0,2)]
    return o.part()
def build(m):
    set_det(2); core.TMIN=.0 if not lod() else .09; w,f=wheel(); m.add(w.at(0,HY,0),'wheel',pivot=(0,HY,0)); m.add(f.at(0,HY,0),'capsule_floors'); m.add(frame_()+platform(),'body')
    red=(1,.10,.15)
    for k in range(32):
        a=2*np.pi*(k+.5)/32; p=np.array(pol(57.6,a))+[0,HY,0]; m.point(tuple(p),520,red,.25); 
        q=np.array(pol(RC-.2,a))+[0,HY,0]
    for s in (-1,1):
        m.flood((s*13.5,.8,-30.),(s*9.,22,-28.8),1.1,4300,60,.8,.3); m.flood((s*19,.8,-36.),(s*8.6,26,-26.),1.1,4300,45,.8,.3); m.flood((s*4,.8,-34.),(s*5.,46,-17.),1.0,4300,40,.8,.3); m.flood((s*9,60,-24),(0,HY,-10),.8,4300,50)
    for x in (-22,-12,-3,6,15,25): m.point((x,4.1,-9.9),150,K[4300],.2)
    m.flood((0,50,26),(0,HY,4),1.3,4300,50)
    for s in (-1,1): m.flood((s*25,1.,12),(s*25,8,5.5),.7,4300,85); m.flood((s*25,5.2,0),(s*25,10,5),.6,4300,110)
if __name__=='__main__':
    c=[dict(name='leg foot',poly=[[s*12.7-2.3,-39.5],[s*12.7+2.3,-39.5],[s*12.7+2.3,-34.9],[s*12.7-2.3,-34.9]],height=8) for s in (-1,1)]+[dict(name='back stay anchorage',poly=[[-2.2,-78.3],[2.4,-78.3],[2.4,-73],[-2.2,-73]],height=2),dict(name='boarding platform',poly=[[-29.3,-13.9],[31.8,-13.9],[31.8,6],[-29.3,6]],height=5)]
    run('london_eye',build,[((-70,1.7,-62),(0,58,0),75),((10,1.7,-24),(2,16,0),80),((-150,2,190),(0,64,0),48),((12,9,18),(4,8,0),60),((-3,120,18),(6,126,0),60),((30,1.7,-60),(0,45,-14),80)],world=(1040.9,0,746.2),yaw=-97.3,light=(1024,512),rays=(8,14),far={'*':.55,'err':.12},
     meta=dict(title='The London Eye',nodes=dict(wheel='spins about its local Z (hub at y=69); real speed 0.2 degrees per second',capsule_floors='level floors of the 32 capsules in the rest position: hide this node while the wheel is turned away from rest',emit_eye='rim lighting, tint freely'),collision=c,viewpoints=[dict(pos=[-70,1.7,-62],look=[0,58,0]),dict(pos=[-150,2,190],look=[0,64,0])],note='The boarding platform stands over the water; bank edge at z=-13.9.'))
