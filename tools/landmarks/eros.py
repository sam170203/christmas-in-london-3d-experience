"""Shaftesbury Memorial Fountain, Piccadilly Circus (Alfred Gilbert, 1893): octagonal steps, bronze fountain, aluminium winged archer."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'lib'))
from pipe import *; from classical import *; from human import human; from sdf import *; from fountain import dolphin_f
B='metal_bronze_pat'; AL='metal_aluminium'; mat(B,(.115,.105,.075),.42,.6); mat(AL,(.60,.61,.62),.34,.45); mat('metal_bronze_basin',(.07,.075,.06),.5,.5)
G='tri_granite'; mat('emit_water',(.5,.7,.8),.3,0.,emit=(.75,.88,1.),strength=.45,alpha=.32); mat('glass_water',(.02,.05,.06),.04,0.,alpha=.45)
bump=lambda x,w:np.exp(-(x/w)**2)
def rev(prof,rel,nt,ny,m,flute=1.):
    """surface of revolution with relief: prof [(r,y)] smooth, rel(theta,y,t)->offset"""
    pr=np.array(prof,float); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(pr,axis=0),axis=1))]); from scipy.interpolate import PchipInterpolator as I
    if lod(): nt,ny=max(16,nt//6),max(4,ny//4)
    fr,fy=I(s,pr[:,0]),I(s,pr[:,1]); dfr,dfy=fr.derivative(),fy.derivative(); S1=s[-1]
    def ev(TH,T):
        r,y,dr,dy=fr(T),fy(T),dfr(T),dfy(T); d=rel(TH,y,T/S1) if not lod() else 0*TH; q=r+d*dy; return np.stack([q*np.sin(TH),y-d*dr,q*np.cos(TH)],-1)
    t=np.linspace(0,S1,ny); th=np.linspace(0,2*np.pi,nt+1); TH,T_=np.meshgrid(th,t); P=ev(TH,T_); p=grid(P,m)
    if lod(): return p
    e=.012; a=e/np.maximum(np.abs(fr(T_)),.05); dT=ev(TH,np.minimum(T_+e,S1))-ev(TH,np.maximum(T_-e,0)); dA=ev(TH+a,T_)-ev(TH-a,T_); N=np.cross(dA,dT); N=-N if (N*np.stack([np.sin(TH),0*TH,np.cos(TH)],-1)).sum(-1).mean()<0 else N; 
    n=p.N.copy() if p.N is not None else None; N=(N/np.maximum(np.linalg.norm(N,axis=-1,keepdims=True),1e-9)).reshape(-1,3); from scipy.spatial import cKDTree; _,i=cKDTree(P.reshape(-1,3)).query(p.V); p.N=N[i]; return p
def loc(th,n): return ((th*n/(2*np.pi)+.5)%1-.5)*2      # -1..1 across each of n sectors
def oct_(th,k=.6): u=loc(th,8)*np.pi/8; return (np.cos(np.pi/8)/np.cos(u)-1)*k+(1-np.cos(np.pi/8))*k
def feather(L,w,m,c=.10,n=6):
    t=np.linspace(0,1,n); W=w*np.array([.45,.85,1.,.95,.72,.08]) if n==6 else w*np.interp(t,[0,.3,.6,.9,1],[.5,1,1,.7,.05]); P=np.zeros((3,n,3))
    for i,s in enumerate((-1,0,1)): P[i,:,0]=s*W/2; P[i,:,1]=L*t-(abs(s)*.0); P[i,:,2]=-c*L*t**2+(.016 if s==0 else 0)
    return grid(P,m)+grid(P[::-1]-[0,0,.006],m)
def wing(m,side):
    """raised bird wing in the XY plane, root at the origin, spreading to +X and up; facing +Z"""
    o=Bag(); arm=np.array([(0,0,0),(.22,.30,-.03),(.50,.52,-.08),(.84,.66,-.12),(1.05,.62,-.15)]); from scipy.interpolate import CubicSpline as CS; f=CS(np.linspace(0,1,5),arm); k=0
    o+=tube([f(t) for t in np.linspace(0,1,9)],np.array([.085,.095,.09,.075,.065,.055,.045,.035,.012]),7,m)
    for n,L0,L1,w,a0,a1,z in ((15,.42,1.12,.150,-172,-28,-.02),(13,.26,.62,.125,-170,-36,.015),(12,.15,.34,.105,-168,-44,.045)):
        n=n if not lod() else 5
        for i in range(n): t=i/(n-1); p=f(.06+.94*t); L=L0+(L1-L0)*t**.8; a=a0+(a1-a0)*t**1.15; o+=feather(L,w*(1 if not lod() else 2.6),m,.10+.05*(1-t)).x(R(a,'z')).at(p[0],p[1],p[2]+z)
    o=o.part(); return o if side>0 else o.mirx()
def figure(m):
    L_=lod(); pose=dict(pelvis=(0,.95,.20),spine_01=(0,.94,.34),spine_02=(.02,.91,.40),spine_03=(.03,.94,.32),neck_01=(.05,.95,.28),head=(.06,.98,.10),
      clavicle_l=(.8,.18,.40),upperarm_l=(.42,.10,.95),lowerarm_l=(.10,.08,1),hand_l=(.04,.02,1),clavicle_r=(-.9,.22,-.25),upperarm_r=(-.93,.12,-.40),lowerarm_r=(-.30,.22,.92),hand_r=(.10,.50,.80),
      thigh_l=(.02,-1,.10),calf_l=(-.04,-1,-.07),foot_l=(0,-.85,.45),thigh_r=(-.10,-.80,-.50),calf_r=(-.02,-.30,-.95),foot_r=(0,-.35,-.93))
    for f in ('index','middle','ring','pinky'): pose.update({f+'_01_l':(-.75,-.05,.65),f+'_02_l':(-.75,0,-.65),f+'_03_l':(.3,0,-.95)})
    for i,f in enumerate(('middle','ring','pinky')): pose.update({f+'_02_r':(.55,.2,.6),f+'_03_r':(.75,-.3,.3)})
    b,J=human([('macrodetails/universal-male-young-averagemuscle-averageweight',.75),('macrodetails/universal-male-young-maxmuscle-averageweight',.25),('macrodetails/caucasian-male-young',1.)],pose,height=2.25,tris=700 if L_ else 6500,m=m); o=Bag([b]); h=J['head']; ht=J['head_t']; hd=(ht-h)/np.linalg.norm(ht-h)
    # curls + small winged cap
    def cap_f(p):
        q=p-(h+hd*.215+np.array([0,.0,.0])); d=ell(q,(0,.035,-.012),(.108,.112,.128)); d=d-.013*np.sin(q[...,0]*75+2*np.sin(q[...,1]*40))*np.sin(q[...,2]*70+q[...,1]*60); return smax(d,-(q[...,1]+.02+q[...,2]*-.55),.02)
    c=h+hd*.22; o+=sculpt(cap_f,tuple(c-[.16,.16,.20]),tuple(c+[.16,.19,.20]),.0095,160 if L_ else 1100,m)
    for s in (-1,1):
        for i in range(4): o+=feather(.17-.02*i,.05,m,.3).x(R(-s*(18+20*i),'z')@R(-40,'x')).at(c[0]+s*.105,c[1]+.03,c[2]-.02)
    # wings from the shoulder blades
    sp=J['spine_03_t']; back=sp+np.array([0,-.10,-.115])
    for s in (-1,1): o+=wing(m,s).x(R(-s*-24)).x(R(-6,'x')).at(back[0]+s*.075,back[1],back[2])
    # bow held upright in the left hand, the arrow already gone
    g=(J['hand_l_t']*.75+J['middle_01_l']*.25)+np.array([-.035,0,.02]); t=np.linspace(-1,1,25 if not L_ else 9); yb=.78*t; zb=.19-.30*np.abs(t)**1.55-.10*bump(t,.16)+.12*np.clip(abs(t)-.80,0,1)*3.; tilt=R(-24,'z')
    bw=np.column_stack([0*t,yb,zb-.09]); o+=tube(bw,.011+.017*(1-abs(t)**2)+.006*bump(abs(t)-.95,.05),6,m).x(tilt).at(*g); o+=tube([bw[1],(0,0,-.31),bw[-2]],.0045,4,m).x(tilt).at(*g)
    # scarf across the hips streaming behind
    p=J['pelvis']+np.array([0,.02,0]); a=np.linspace(0,2*np.pi,25); rx,rz=.215,.165
    for w0,ph in ((.0,0),(.055,.5)): 
        ring=np.array([[(p[0]+(rx+.018*np.sin(6*x+ph)*(j%2)+.01*j)*np.sin(x),p[1]+w0+.055*(j-1.5)+.05*np.sin(x),p[2]+(rz+.02*np.sin(5*x+ph)*(j%2)+.01*j)*np.cos(x)-.0) for x in a] for j in range(4)]); o+=grid(ring,m)
    u=np.linspace(0,1,14); P=np.zeros((5,14,3))
    for j in range(5): v=(j-2)/2; P[j,:,0]=p[0]-.19-.42*u+.05*np.sin(7*u+v); P[j,:,1]=p[1]+.05+v*(.05+.13*u)-.18*u+.10*np.sin(5.5*u+.7*v); P[j,:,2]=p[2]-.06-.55*u+.055*np.sin(9*u+2.2*v)
    o+=grid(P,m)+grid(P[::-1]+[0,.004,.004],m); 
    # the toe is the pivot
    v=b.V; f=v[v[:,1]<.03]; return o.part().at(-f[:,0].mean(),0,-f[:,2].mean())
def build(m):
    set_det(3); L_=lod(); o=Bag(); o+=steps(ngon(8,4.35),5,.17,.38,G); y0=.85; o+=prism(ngon(8,2.42),y0,y0+.16,G,.025); y0+=.16
    # lower octagonal basin: cartouches, swags and fish-scale band
    def r1(th,y,t):
        u=loc(th,8); d=2.05*oct_(th,1.)*np.clip(1.15-abs(t-.5)*.3,0,1); v=(t-.5)*2; q=np.hypot(u/.55,v/.62); mk=np.maximum(0,.075*(1-(q/.72)**2)); mk=mk+.05*bump(np.hypot(u,(v+.12)/.9)-.0,.14)-.035*(bump(np.hypot(abs(u)-.20,v-.22),.075))-.03*bump(np.hypot(u/1.6,v+.42),.07)+.02*np.sin(11*np.arctan2(v,u))*np.clip(q-.35,0,.3)*3*(q<.8); d+=.055*bump(q-1,.11)+mk; d+=.05*bump(abs(u)-.93,.10)*(1+.4*np.cos(t*40)); sw=v+.62-.55*u*u; d+=.05*bump(sw,.10)*(abs(u)<.9)*(1+.4*np.sin(u*42)); d+=.018*np.sin(t*70)*bump(t-.93,.05); return d
    o+=rev([(1.86,y0),(1.94,y0+.05),(1.90,y0+.14),(1.72,y0+.22),(1.70,y0+.34),(1.82,y0+.55),(2.02,y0+.82),(2.10,y0+.98),(2.16,y0+1.04),(2.20,y0+1.12),(2.14,y0+1.19),(2.03,y0+1.20),(1.98,y0+1.12)],r1,224,52,B)
    o+=rev([(1.99,y0+1.13),(1.90,y0+.95),(1.2,y0+.82)],lambda th,y,t:2.05*oct_(th,1.)*(1-t),96,5,'metal_bronze_basin'); w=Bag([cap(ngon(8,1.93),y0+1.03,'glass_water')])
    # cistern: shells and waves
    def r2(th,y,t):
        u=loc(th,8); v=t*2-1; d=.10*(1-u*u)*np.sin(np.pi*t)**.7; fan=np.arctan2(u*.9,t+.12); d+=.045*np.cos(fan*13)*np.clip(1-((t-.28)/.36)**2,0,1); d+=.07*bump(abs(u)-1,.13)*np.sin(np.pi*t); d+=.045*np.sin(4*np.pi*t+3*u)*bump(t-.72,.2); return d
    y1=y0+.80; o+=rev([(1.32,y1),(1.36,y1+.12),(1.22,y1+.35),(.94,y1+.70),(.70,y1+1.05),(.58,y1+1.35),(.60,y1+1.55),(.78,y1+1.78),(1.12,y1+1.98),(1.42,y1+2.10)],r2,192,44,B); yb=y1+2.10
    # upper bowl: scalloped rim, ribbed underside
    def r3(th,y,t): u=loc(th,8); return (.13*np.cos(np.pi*u)*np.clip(t*1.5,0,1)*np.clip((1-t)*3+.35,0,1)+.022*np.cos(u*np.pi*7)*np.sin(np.pi*np.clip(t*1.3,0,1)))
    o+=rev([(1.35,yb-.02),(1.60,yb+.06),(1.70,yb+.16),(1.66,yb+.22),(1.56,yb+.20),(1.35,yb+.12),(.8,yb+.06)],r3,176,14,B); w+=cap(ngon(24,1.52),yb+.17,'glass_water')
    def r4(th,y,t):
        u=loc(th,4); s=np.sin(4*th+t*13); d=.055*np.maximum(s,0)**1.5*bump(t-.42,.22); d+=.10*(1-abs(u))*bump(t-.10,.10)*(1+.35*np.cos(u*24)); d+=.05*np.cos(8*th)*bump(t-.60,.05)+.04*np.cos(12*th)*bump(t-.86,.06); return d
    o+=rev([(.98,yb+.05),(.92,yb+.22),(.66,yb+.45),(.44,yb+.75),(.34,yb+1.15),(.30,yb+1.55),(.40,yb+1.78),(.47,yb+1.92),(.38,yb+2.05),(.24,yb+2.20),(.22,yb+2.55),(.30,yb+2.78),(.50,yb+2.95),(.52,yb+3.04),(.40,yb+3.10),(.27,yb+3.20),(.24,yb+3.32),(.13,yb+3.42),(0.02,yb+3.45)],r4,112,64,B); yt=yb+3.43
    # fish: four diving under the bowl, four on the upper mound
    d=sculpt(dolphin_f,(-.6,-.02,-.65),(.6,2.1,1.1),.024,260 if L_ else 1900,B)
    for k in range(4): o+=d.at(0,y0+1.0,.98,s_=.66).x(R(90*k)); o+=d.at(0,yb+.12,.60,s_=.40).x(R(45+90*k))
    # putti seated on the basin
    ps=dict(spine_01=(0,.96,.2),spine_02=(0,.94,.3),neck_01=(0,.95,.3),head=(.15,.95,.2),thigh_l=(.42,-.25,.88),thigh_r=(-.42,-.15,.88),calf_l=(.10,-.95,.20),calf_r=(.12,-.85,-.35),foot_l=(.1,-.3,.9),foot_r=(-.1,-.6,.7),upperarm_l=(.80,.15,.45),lowerarm_l=(.10,.85,.40),upperarm_r=(-.70,-.55,.30),lowerarm_r=(.25,-.15,.95))
    try: c,J=human([('macrodetails/universal-male-baby-averagemuscle-averageweight',1.),('macrodetails/caucasian-male-baby',1.)],ps,height=.95,tris=240 if L_ else 1700,m=B); hs=J['pelvis'][1]; c=c.at(0,-hs+.06,0)
    except Exception as e: print('putto',e); c=Part()
    for k in range(4): o+=c.at(0,y0+1.26,1.60).x(R(45+90*k))
    # rail of masks on the plinth and drinking cups
    for k in range(8): o+=lathe([(.10,0),(.12,.03),(.07,.06),(.035,.10),(.03,.16),(.09,.22),(.12,.32),(.11,.32),(0,.24)],10,B).at(0,y0+1.18,2.08).x(R(45*k)) if False else Part()
    m.add(o.part()); m.add(figure(AL).at(0,yt,0),'archer'); 
    j=Bag(); from fountain import arc
    for k in range(4):
        q=np.array(arc((0,y0+1.27,1.63),(0,y0+1.03,1.86),.10,6)); 
        a=np.radians(90*k); f=lambda P:np.column_stack([P[:,2]*np.sin(a),P[:,1],P[:,2]*np.cos(a)]); j+=tube(f(arc((0,yb+.17,1.62),(0,y0+1.03,1.95),.02,8)),np.linspace(.03,.05,8),5,'emit_water',caps=False); a+=np.pi/4; j+=tube(f(arc((0,yb+.22,.98),(0,yb+.18,1.35),.16,7)),np.linspace(.015,.03,7),4,'emit_water',caps=False); j+=tube(f(arc((0,yb+.17,1.70),(0,y0+1.03,1.9),.02,8)),np.linspace(.025,.045,8),5,'emit_water',caps=False)
    m.add(j.part(),'jets'); m.add(w.part(),'water')
    for k in range(8):
        a=np.radians(45*k+22.5); f=lambda r,y:(r*np.sin(a),y,r*np.cos(a)); m.flood(f(3.2,.95),f(1.6,2.6),.55,3000,95,1.,.08)
        if k%2: m.flood(f(1.35,yb+.28),f(.3,yb+2.0),.85,3000,100,1.,.05)
    for k in range(3): a=np.radians(25+120*k); m.flood((15*np.sin(a),14,15*np.cos(a)),(0,yt+1.2,0),1.05,4000,18,1.,.2); m.flood((11*np.sin(a+.6),6,11*np.cos(a+.6)),(0,2.6,0),.35,3000,44,1.)
if __name__=='__main__':
    o8=lambda r:[[round(float(x),2),round(float(z),2)] for x,z in plan(ngon(8,r))]
    run('eros',build,[((4.5,1.7,14.5),(0,5.0,0),52),((-3.0,1.9,4.6),(0,2.6,0),66),((3.4,8.2,5.2),(0,9.2,0),44),((-5.5,7.6,-1.8),(0,9.3,0),44)],world=(14.8,0,17.2),yaw=9.8,light=(1024,512),
      meta=dict(title='Shaftesbury Memorial Fountain',collision=[dict(poly=o8(2.45),height=2.2)],steps=dict(note='five 0.17 m steps, walkable; treads 0.38 m',outer=o8(4.35),inner=o8(2.83),height=.85),nodes=dict(archer='aluminium figure',jets='water in the air',water='water surfaces'),viewpoints=[dict(pos=[3.5,1.7,11.5],look=[0,5.5,0])]))
