import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'lib'))
from sdf import *
# Landseer lion, metres; +Z = forward, lying on y=0
AX0=np.array([0,2.72,1.62]); AX1=np.array([0,1.25,-.55]); AXd=(AX1-AX0)/np.linalg.norm(AX1-AX0)
def field(p):
    q=p.copy(); sx=np.sign(q[...,0]); q[...,0]=abs(q[...,0]); x,y,z=q[...,0],q[...,1],q[...,2]
    # trunk
    d=cap2(q,(0,1.18,-1.95),(0,1.10,-.75),.70,.62); d=smin(d,ell(q,(0,1.24,.10),(.76,.86,1.15)),.25)
    d=smin(d,ell(q,(.0,1.70,.35),(.50,.42,.70)),.2)                              # withers
    d=smin(d,ell(q,(.50,1.28,.38),(.36,.74,.52),rotm(12,'x')),.12)                 # shoulder blade
    d=smin(d,ell(q,(.60,.66,.34),(.30,.44,.44)),.12)                              # elbow
    # haunch: thigh, knee, folded shank
    d=smin(d,ell(q,(.62,1.02,-1.86),(.40,.80,.86),rotm(-20,'x')),.10); d=smin(d,ell(q,(.70,.62,-1.22),(.30,.50,.42),rotm(25,'x')),.09)
    # forelegs
    fl=chain(q,[(.56,.50,.45),(.55,.36,1.25),(.53,.30,2.0)],[.33,.27,.215],.12); fl=smin(fl,ell(q,(.53,.27,2.36),(.27,.25,.42)),.10)
    for i,tx in enumerate((-.205,-.07,.07,.205)):
        fl=smin(fl,cap2(q,(.53+tx*.9,.27,2.42),(.53+tx,.16,2.66+(.05 if i in(1,2) else 0)),.105,.105),.035)
    d=smin(d,fl,.12)
    # hind feet
    hl=chain(q,[(.80,.34,-2.2),(.93,.26,-1.45),(.98,.22,-.85)],[.24,.20,.17],.1); hl=smin(hl,ell(q,(1.0,.21,-.60),(.23,.20,.40)),.08)
    for i,tx in enumerate((-.17,-.058,.058,.17)): hl=smin(hl,cap2(q,(1.0+tx*.9,.2,-.5),(1.0+tx,.13,-.30+(.04 if i in(1,2) else 0)),.088,.088),.03)
    d=smin(d,hl,.05)
    # muscle/rib relief
    body=d; rib=.018*np.sin((z*1.0+y*.35)*13)*ss(-.95,-.6,z)*ss(.35,.0,z)*ss(.45,.65,x)*ss(1.75,1.3,y); d=d-rib
    # mane mass
    mane=cap2(q,(0,2.48,1.12),(0,1.72,.42),.68,.88); mane=smin(mane,ell(q,(0,1.35,.86),(.72,.92,.62)),.25); mane=smin(mane,ell(q,(0,2.62,1.18),(.78,.74,.50)),.18); mane=smin(mane,ell(q,(0,1.95,.05),(.62,.55,.75)),.2)
    r=q-AX0; ax=r@AXd; pr=r-ax[...,None]*AXd; phi=np.arctan2(pr[...,0],pr[...,1]*.8-pr[...,2]*.6); rho=_len(pr)
    s=ax+rho*.60; wob=noise3(q*1.7,3)*.50
    lock=phi*7.0/np.pi*(1+.55*ss(.5,1.6,rho+ax*.3))+wob; li=np.floor(lock+.5); fr=lock-li; ph=np.sin(li*12.9898)*43758.5453; ph=ph-np.floor(ph)
    along=(s*1.15+ph+.22*fr)%1.0; tip=ss(0,.62,along)*(1-ss(.90,1.,along)); w=.5*(1-.45*ss(.55,1.,along)); ridge=np.sqrt(np.clip(1-(fr/w)**2,0,1)); fine=np.cos((fr+.12*np.sin(along*5))*2*np.pi*3.2)*.13*ridge
    disp=.15*((ridge*.75+fine)*(.40+.60*tip))-.05
    face=ell(q,(0,2.70,1.72),(.40,.47,.50)); mask=ss(.0,.16,face); mane=mane-disp*mask
    d=smin(d,mane,.05)
    # head
    h=ell(q,(0,2.80,1.50),(.43,.45,.52)); h=smin(h,ell(q,(.24,2.66,1.70),(.21,.24,.27)),.10)        # skull, cheek
    mz=rbox(q,(0,2.66,2.02),(.235,.165,.27),.13,rotm(6,'x')); mz=smin(mz,ell(q,(.13,2.58,2.10),(.155,.15,.21)),.06)     # muzzle + whisker pads
    h=smin(h,mz,.10); h=smin(h,cap2(q,(0,2.92,1.80),(0,2.80,2.22),.13,.105),.08)          # bridge of nose
    h=smin(h,ell(q,(0,2.745,2.285),(.125,.085,.07)),.04)                                    # nose leather
    h=smin(h,cap2(q,(.10,2.99,1.94),(.34,2.98,1.76),.085,.07),.06)                           # brow
    h=smin(h,ell(q,(0,2.40,2.00),(.175,.13,.21)),.06)                                       # chin
    h=smax(h,-ell(q,(.215,2.85,1.985),(.125,.075,.11)),.035); h=np.minimum(h,ell(q,(.205,2.85,1.905),(.088,.080,.082)))  # eye
    h=smin(h,chain(q,[(.10,2.83,2.0),(.20,2.905,1.985),(.31,2.86,1.88)],[.022,.028,.022],.02),.02); h=smin(h,chain(q,[(.10,2.83,2.0),(.20,2.79,1.985),(.31,2.86,1.88)],[.018,.022,.018],.02),.02)
    slit=np.maximum(rbox(q,(0,2.485,2.16),(.24,.013,.24),.01),0)+0; h=smax(h,-(abs(y-(2.492+.10*np.clip(x-.05,0,.2)))-.012+np.maximum(1.92-z,0)*2+np.maximum(x-.235,0)*3),.02)
    h=smax(h,-(np.maximum(abs(x)-.010,abs(y-2.60)-.10)+np.maximum(2.18-z,0)*3),.015)            # philtrum
    h=smax(h,-ell(q,(.065,2.725,2.345),(.030,.024,.05)),.015)
    d=smin(d,h,.035)
    ear=ell(q,(.46,3.16,1.42),(.155,.17,.085),rotm(-25,'z')@rotm(15,'y')); ear=smax(ear,-ell(q,(.46,3.15,1.52),(.095,.11,.07),rotm(-25,'z')),.03); d=smin(d,ear,.04)
    # beard under the jaw
    d=smin(d,ell(q,(0,2.18,1.72),(.24,.30,.25))-disp*.5,.10)
    # tail (one side only)
    X=q[...,0]*sx; t=np.stack([X,y,z],-1); tl=chain(t,[(0,.75,-2.62),(.45,.22,-2.95),(1.05,.13,-2.55),(1.34,.12,-1.7),(1.36,.12,-1.05)],[.14,.11,.095,.085,.075],.06); tl=smin(tl,ell(t,(1.35,.15,-.72),(.15,.15,.42))-.02*np.sin(X*40+z*8),.06); d=smin(d,tl,.05)
    d=d-.006*noise3(q*7,9)-.010*noise3(q*2.6,2)
    return np.maximum(d,-y+.0)
def _len(v): return np.sqrt((v*v).sum(-1))
def keep(V): return .85*(1-ss(.42,.80,np.linalg.norm((V-np.array([0,2.72,1.95]))/np.array([1,1.1,1]),axis=1)))
def lion(n,m,h=.03): return sculpt(field,(-1.4,-.08,-3.2),(1.6,3.7,3.0),h,n,m,cut_below=.01,e=.012,keep=keep)
