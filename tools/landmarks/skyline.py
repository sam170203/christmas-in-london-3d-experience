"""Distant London: python3 skyline.py 0 <st_pauls|shard|city_cluster|tower_of_london|royal_festival_hall|hungerford|actors_church>. One light file each, footprints and heights from the open map."""
import sys; sys.path.insert(0,'lib')
from pipe import *; from core import *; from classical import *; from gothic import *; from decor import *; import classical, core
from PIL import Image, ImageDraw
P='tri_portland_sk'; mat(P,(.62,.585,.50),.75); mat('tri_lead_sk',(.20,.225,.24),.5,.2); mat('tri_slate_sk',(.09,.095,.105),.5); mat('tri_rag',(.47,.425,.335),.85); mat('tri_granite_sk',(.27,.26,.245),.75); mat('tri_paving_sk',(.22,.215,.20),.75)
mat('gold_sk',(.86,.60,.24),.28,1.); mat('metal_sk_white',(.62,.64,.66),.4,.3); mat('metal_sk_iron',(.12,.135,.13),.5,.5); mat('tri_copper_sk',(.20,.40,.34),.6)
mat('emit_window',emit=(1,.62,.28),strength=1.2); mat('emit_window_dim',emit=(1,.60,.28),strength=.22); mat('emit_lamp',emit=(1,.78,.50),strength=8.); mat('emit_blue',emit=(.22,.42,1.),strength=3.); mat('emit_beacon',emit=(1,.06,.03),strength=9.); mat('emit_crown',emit=(.95,.97,1.),strength=1.6)
E1,E2,DK='emit_window','emit_window_dim','win_dark'
def facade(name,cols,rows,lit,base,warm,mull=1,floor=2,seed=0,groups=3):
    """office tower at night: rows of windows, whole floors and runs lit"""
    r=np.random.RandomState(seed); px,py=8,10; a=np.zeros((rows*py,cols*px,3)); a[:]=base
    for y in range(rows):
        f=r.rand(); p=lit*(2.6 if f>.86 else .35 if f<.35 else 1.); x=0
        while x<cols:
            n=r.randint(1,2*groups); on=r.rand()<p; c=np.array(warm if r.rand()<.72 else (.80,.90,1.))*(r.uniform(.35,1.)) if on else np.array(base)*r.uniform(1.1,2.2)
            a[y*py+floor:(y+1)*py-1,x*px:min(x+n,cols)*px]=c; x+=n
    for x in range(cols): a[:,x*px:x*px+mull]=np.array(base)*.6
    p=f'{TMP}/sk_{name}.png'; Image.fromarray((np.clip(a,0,1)**(1/2.2)*255).astype('uint8')).save(p); return p
def tower_mat(name,strength,rough=.12,**k): mat('emit_fac_'+name,(.03,.04,.05),rough,.0,emit=(1,1,1),strength=strength,tex=facade(name,**k)); return 'emit_fac_'+name
def skin(poly0,y0,poly1,y1,m,w=48.,h=64.,seg=1,fn=None):
    """textured storeys between two plan outlines of equal length; fn(t) scales about the centroid"""
    a,b=np.asarray(plan(poly0),float),np.asarray(plan(poly1),float); o=Bag(); n=len(a); u=np.concatenate([[0],np.cumsum(np.linalg.norm(np.roll(a,-1,0)-a,axis=1))])/w; C=a.mean(0)
    P_=lambda i,t:(lambda q:(q[0],y0+(y1-y0)*t,q[1]))(((a[i%n]*(1-t)+b[i%n]*t)-C)*(fn(t) if fn else 1)+C)
    for s in range(seg):
        t0,t1=s/seg,(s+1)/seg; v0,v1=[(y0+(y1-y0)*t)/h for t in (t0,t1)]
        for i in range(n): o+=quad(P_(i,t0),P_(i+1,t0),P_(i+1,t1),P_(i,t1),m,t0=[(u[i],1-v0),(u[i+1],1-v0),(u[i+1],1-v1),(u[i],1-v1)])
    return o.part()
def beacon(x,y,z): return lathe([(.6,0),(.6,1.0),(0,1.3)],6,'emit_beacon').at(x,y,z)
# ------------------------------------------------------------------ St Paul's Cathedral: origin under the dome, +Z = west front
def st_pauls(m):
    set_det(1); o=Bag(); H1,H2=15.4,28.2
    def storey(w,y,h,win):
        q=Bag(); holes=[]
        if win: A=arch_pts(3.0,h*.62,'round',6,0,y+h*.16); holes=[A]; q+=reveal(A,.7,P); q+=flat(A,(),E2,-.7); q+=around([tuple(p) for p in A[1:]]+[tuple(A[0])],[(0,0),(0,.25),(.4,.25),(.4,0)],P)
        else: A=arch_pts(2.4,h*.52,'round',6,0,y+h*.20); q+=flat(A,(),DK,.04); q+=slab(4.6,.4,.7,P,0,y+h*.14,0); q+=panel([(-2.4,0),(2.4,0),(0,1.3)],.7,P).at(0,y+h*.80,0); q+=slab(.7,h*.6,.4,P,-1.9,y+h*.18,0)+slab(.7,h*.6,.4,P,1.9,y+h*.18,0)
        q+=flat(rect(-w/2,y,w/2,y+h),holes,P,0)
        for x in (-w/2+.75,w/2-.75): q+=slab(1.0,h-2.0,.45,P,x,y+.4,0); q+=slab(1.35,1.2,.65,P,x,y+h-2.6,0)
        q+=sweep([(0,y+h-1.5),(.55,y+h-1.4),(.55,y+h-.6),(1.3,y+h-.3),(1.3,y+h),(0,y+h+.1)],[(-w/2,0),(w/2,0)],P); return q.part()
    memo={}
    def wall_(L,h2=True):
        n=max(1,int(round(L/7.6))); w=L/n; k=round(w,2)
        if k not in memo: memo[k]=storey(w,0,H1,True)+storey(w,H1,H2-H1,False)+slab(w,.5,.9,P,0,H2,-.4)+slab(w,.35,.6,P,0,H2+1.7,-.25)+join([slab(.38,1.3,.35,P,-w/2+w*(i+.5)/6,H2+.5,-.2) for i in range(6)])+slab(1.0,2.3,.8,P,-w/2+.5,H2,-.3)
        return join([memo[k].at(-L/2+w*(i+.5),0,0) for i in range(n)])
    pl=[(18.5,68),(18.5,20.5),(23.9,20.5),(23.9,10.5),(37.2,10.5),(37.2,-10.5),(23.9,-10.5),(23.9,-20.5),(18.5,-20.5),(18.5,-58)]
    out=[(26.5,82),(26.5,68)]+pl; full=out+[(-x,z) for x,z in out[::-1]]        # west to east along the south side, back along the north
    for a,b in zip(full,full[1:]):
        L=math.dist(a,b); d=(np.array(b)-a)/L
        if L<3: continue
        ang=math.degrees(math.atan2(-d[1],d[0]))+0; q=wall_(L); nx=(-d[1],d[0])   # outward: right-hand side
        o+=q.x(R(ang)).at((a[0]+b[0])/2,0,(a[1]+b[1])/2)
    o+=cap(plan(np.array(full)),H2+.1,'tri_lead_sk')
    o+=join([slab(7.5,H1,.01,P)]) if False else sweep([(0,0),(0,H2),(1.0,H2+.2),(1.0,H2+.8),(0,H2+1)],[(9.5*math.sin(a)*-1,-58-9.0*math.cos(a)) for a in np.linspace(-math.pi/2,math.pi/2,9)][::-1],P); o+=cap(plan(np.array([(9.5*math.sin(a),-58-9.0*math.cos(a)) for a in np.linspace(-math.pi/2,math.pi/2,9)])),H2+.2,'tri_lead_sk')
    for z0,z1 in ((20,84),(-60,-20)): o+=gable_roof(15.8,H2,7.2,z0,z1,'tri_lead_sk')
    o+=(gable_roof(15.8,H2,7.2,-37,37,'tri_lead_sk')).x(R(90)); o+=panel([(-8.6,0),(8.6,0),(0,6.6)],.8,P).x(R(90)).at(36.8,H2+.6,0)+panel([(-8.6,0),(8.6,0),(0,6.6)],.8,P).x(R(-90)).at(-36.8,H2+.6,0)
    for s in (-1,1): o+=sweep([(0,0),(0,14),(.7,14.2),(.7,15),(0,15.2)],[(7*math.cos(a),7*math.sin(a)) for a in np.linspace(math.pi/2,-math.pi/2,9)],P).x(R(0 if s>0 else 180)).at(s*37.2,0,0); o+=join([lathe([(.62,0),(.55,12.6),(.85,13.2),(.85,14)],8,P).at(s*(37.2+6.6*math.cos(a)),0,6.6*math.sin(a)) for a in np.linspace(-1.3,1.3,6)]); o+=cap(plan(np.array([(s*(37.2+7.4*math.cos(a)),7.4*math.sin(a)) for a in np.linspace(math.pi/2,-math.pi/2,9)])),15.1,'tri_lead_sk')
    # west portico: two orders of paired columns and the pediment
    o+=box(31,2.2,5,P,0,0,85.5)
    for y,h,n in ((2.2,13.2,6),(16.6,11.0,4)):
        c=lathe([(.95,0),(.95,.5),(.78,.7),(.68,h-1.6),(1.0,h-.5),(1.05,h)],10,P); L=27.5 if n==6 else 18.5
        for i in range(n):
            x=-L/2+L*i/(n-1)
            for e in (-.95,.95): o+=c.at(x+e,y,86.4)
        o+=box(L+5,2.0,5.0,P,0,y+h,84.6); o+=flat(rect(-L/2-1,0,L/2+1,h),(),P,81.9).at(0,y,0); o+=flat(arch_pts(3.6,9.4 if n==6 else 6.5,'round',6),(),E1,82.0).at(0,y,0); o+=join([flat(rect(-1.1,0,1.1,6.0),(),DK,82.0).at(s*6.4,y,0) for s in (-1,1)])
    o+=panel([(-11.6,0),(11.6,0),(0,5.6)],4.6,P).at(0,29.6,82.2); o+=panel([(-9.0,.7),(9.0,.7),(0,4.5)],.1,'tri_rag').at(0,29.6,86.75); o+=join([lathe([(.6,0),(.5,1.2),(.7,2.2),(.3,3.6),(0,4.)],6,P).at(x,y,86) for x,y in ((0,35.2),(-11.3,29.8),(11.3,29.8))])
    for i in range(8): o+=box(36+i*.9,.28,3.2+i*.8,P,0,2.0-.28*(i+1),88.5+i*.4)
    for s in (-1,1):     # west towers
        t=Bag(); t+=prism(ngon(4,6.9),0,41,P); t+=wall_(13.4).at(0,0,7.0); t+=wall_(13.4).x(R(90*s)).at(s*7.0,0,0)
        for y in (31,40.2): t+=sweep([(0,y),(1.0,y+.4),(1.0,y+.9),(0,y+1)],plan(ngon(4,6.95)),P,closed=True)
        for k in range(4): t+=(flat(ngon2(2.0),(),'emit_window_dim',7.0).at(0,35.8,0)).x(R(90*k))
        r=4.6
        t+=lathe([(3.4,41),(3.4,52)],16,P); t+=join([lathe([(.55,41),(.45,49.6),(.75,50.4)],7,P).at((r+.3)*math.cos(a)+e*.75*-math.sin(a),0,(r+.3)*math.sin(a)+e*.75*math.cos(a)) for a in np.arange(4)*np.pi/2+np.pi/4 for e in (-1,0,1)]); t+=join([flat(arch_pts(1.8,7.4,'round',5),(),DK,3.45).at(0,42.4,0).x(R(90*k)) for k in range(4)])
        t+=lathe([(5.4,50.4),(5.7,51.0),(5.7,52),(3.7,52.2),(3.7,57),(4.1,57.3),(4.1,58)],16,P); t+=join([lathe([(.35,52),(.3,55.6),(.5,56.2),(0,57.5)],6,P).at(4.6*math.cos(a),0,4.6*math.sin(a)) for a in np.arange(8)*np.pi/4+.39])
        t+=lathe([(3.2,58),(3.3,59),(2.9,60.4),(2.0,61.6),(1.5,62.4),(1.4,64),(.9,64.6),(.3,65.4)],14,'tri_lead_sk'); t+=lathe([(.3,65.2),(.75,66),(.5,67),(.1,67.6),(0,68)],8,'gold_sk'); o+=t.part().at(s*20.4,0,77.4)
    # crossing, drum, peristyle, dome, lantern
    o+=prism(plan(ngon(8,23)),H2,33.5,P); o+=lathe([(21.4,33.5),(21.4,38.6),(22.0,39),(22.0,40),(20.6,40.4),(20.6,41)],48,P); o+=lathe([(16.6,41),(16.6,66)],48,P)
    c=lathe([(.85,41),(.85,41.5),(.68,41.8),(.60,50.2),(.95,51.2),(1.0,51.8)],8,P)
    for k in range(32):
        a=math.radians(k*11.25+5.6); o+=c.at(19.6*math.sin(a),0,19.6*math.cos(a))
        if k%4==3: o+=slab(3.0,10.8,3.2,P,0,41,16.6).x(R(k*11.25+11.25)); 
        else: o+=flat(arch_pts(1.6,6.6,'round',4,0,43),(),DK,16.68).x(R(k*11.25+11.25))
    o+=lathe([(16.6,51.6),(20.4,51.8),(20.5,53.0),(21.3,53.6),(21.3,54.2),(20.4,54.3),(20.4,56.0),(20.0,56.0),(20.0,54.4),(16.6,54.4)],48,P)
    for k in range(32): o+=slab(1.0,7.2,.35,P,0,56.4,16.6).x(R(k*11.25+5.6))+flat(rect(-.75,58.2,.75,61.6),(),DK,16.66).x(R(k*11.25))
    o+=lathe([(16.6,63.6),(17.4,64.2),(17.4,65.2),(16.4,65.6),(16.4,67)],48,P); th=np.linspace(0,1.30,13); o+=lathe([(16.2*math.cos(t)**.92,66.6+18.6*math.sin(t)) for t in th],64,'tri_lead_sk')
    for k in range(32): 
        a=math.radians(k*11.25); o+=tube([(16.3*math.cos(t)**.92*math.sin(a),66.6+18.7*math.sin(t),16.3*math.cos(t)**.92*math.cos(a)) for t in th[::3]],.26,4,'tri_lead_sk',caps=False)
    o+=lathe([(4.6,83.6),(4.9,84.2),(4.9,85.6),(4.6,85.6),(4.6,84.6),(3.0,84.6),(3.0,94)],24,P); o+=join([slab(1.3,7.6,1.6,P,0,86,2.6).x(R(90*k+45))+flat(arch_pts(1.5,6.4,'round',4,0,86.6),(),E1,3.05).x(R(90*k)) for k in range(4)])
    o+=lathe([(3.1,93.6),(4.1,94.2),(4.1,95),(2.8,95.3),(2.8,97)],20,P); o+=lathe([(2.8,97),(2.7,98.6),(2.0,100.4),(1.0,101.6),(.55,102.2),(.55,104)],16,'tri_lead_sk'); o+=sphere(1.0,14,'gold_sk').at(0,104.9,0); o+=bar((0,105.6,0),(0,111,0),.34,.34,'gold_sk',ends=True)+bar((-1.3,109.4,0),(1.3,109.4,0),.34,.34,'gold_sk',up=(0,0,1),ends=True)
    m.add(o.part(),'body')
    for x0,z0 in [(38,z) for z in (75,62,50,38,28)]+[(38,z) for z in (-28,-42,-55)]+[(58,0),(52,18),(52,-18)]:
        for s in (-1,1): m.flood((s*x0,1.,z0),(s*(20 if abs(z0)>20 else 33),17,z0*.92),1.0,3300,85,.8,.5)
    for x in (-22,-8,8,22): m.flood((x,1.,112),(x*.95,20,84),1.0,3200,80,.8,.5)
    for s in (-1,1): m.flood((s*34,30,96),(s*20.4,50,78),1.0,3300,60); m.flood((s*40,30,60),(s*20.4,48,77),.9,3300,60)
    m.flood((0,1,-92),(0,16,-66),1.0,3300,90)
    for k in range(12): a=math.radians(30*k+15); m.flood((33*math.sin(a),31,33*math.cos(a)),(18*math.sin(a),47,18*math.cos(a)),1.05,3700,85,.8,.5); m.flood((23.5*math.sin(a),56.5,23.5*math.cos(a)),(11*math.sin(a),78,11*math.cos(a)),1.25,4300,100,.9,.5)
    for k in range(4): a=math.radians(90*k+20); m.flood((8*math.sin(a),84.7,8*math.cos(a)),(2.5*math.sin(a),94,2.5*math.cos(a)),.8,3400,100)
def ngon2(r,n=12): a=np.arange(n)*2*np.pi/n; return np.c_[r*np.cos(a),r*np.sin(a)]
# ------------------------------------------------------------------ The Shard: origin at the footprint centre, axes of the world
def shard(m):
    F=tower_mat('shard',1.5,cols=48,rows=56,lit=.22,base=(.010,.017,.028),warm=(1.,.80,.52),seed=4,groups=4); o=Bag(); C=np.array([-1.5,-3.])
    S_=[[(-35.65,1.61),(-16.84,13.69),235],[(-17.36,13.83),(2.86,27.36),310],[(2.86,27.36),(19.95,16.39),254],[(21.31,15.04),(29.18,-4.24),290],[(28.95,-11.03),(31.78,-17.75),262],[(31.78,-17.75),(15.51,-32.24),303],[(16.73,-35.42),(-2.97,-45.57),252],[(-2.97,-45.57),(-26.58,-24.83),310],[(-25.09,-21.98),(-35.01,.19),260]]
    T_=lambda p,y:C+(np.array(p)-C)*(1-y/325.)
    for a,b,h in S_:
        L=math.dist(a,b); n=8
        for i in range(n):
            y0,y1=h*i/n,h*(i+1)/n; q=[T_(a,y0),T_(b,y0),T_(b,y1),T_(a,y1)]; u=lambda p,y:(np.linalg.norm(p-(q[0]+q[1])/2)*np.sign(np.dot(p-(q[0]+q[1])/2,np.array(b)-a))/72.+.37*S_.index([a,b,h]),1-y/215.)
            pts=[(q[0][0],y0,q[0][1]),(q[1][0],y0,q[1][1]),(q[2][0],y1,q[2][1]),(q[3][0],y1,q[3][1])]; o+=quad(*pts,F,t0=[u(q[0],y0),u(q[1],y0),u(q[2],y1),u(q[3],y1)]); o+=quad(pts[1],pts[0],pts[3],pts[2],'metal_sk_iron')
        for p in (a,b): o+=bar((*T_(p,0)[:1],0,T_(p,0)[1]),(T_(p,h)[0],h,T_(p,h)[1]),.5,.5,'metal_sk_white')
    core_=[T_(p,0) for p in [(-26,2),(-12,10),(3,22),(16,12),(24,-6),(26,-16),(14,-26),(-3,-38),(-22,-22)]]; q=lambda k,y:np.array([T_(C+(np.array(p)-C)*.93,y) for p in core_])
    o+=skin(q(0,0),0,q(0,245),245,F,72,215,seg=6); o+=join([bar((*[T_((-14,8),y)[0]],y,T_((-14,8),y)[1]),(T_((14,-14),y)[0],y,T_((14,-14),y)[1]),.5,.8,'metal_sk_iron') for y in np.arange(246,300,6.)])
    for y,s in ((250,.55),(262,.5),(274,.42),(286,.36)): o+=prism(plan(np.array([T_(C+(np.array(p)-C)*.8,y) for p in core_])),y,y+1.2,'emit_crown')
    o+=beacon(-1.8,308,1.)+beacon(-3,246,-3); m.add(o.part(),'body')
# ------------------------------------------------------------------ City towers: origin (3640,-450) of the map, axes of the world
def city_cluster(m):
    o=Bag(); O=np.array([3640.,-450.]); G=lambda *p:np.array(p,float)-O
    A=tower_mat('cityA',1.3,cols=40,rows=40,lit=.21,base=(.010,.015,.022),warm=(1.,.82,.56),seed=1); B=tower_mat('cityB',1.25,cols=32,rows=40,lit=.26,base=(.012,.016,.021),warm=(1.,.86,.64),seed=2,groups=5); D=tower_mat('cityC',1.2,cols=40,rows=40,lit=.15,base=(.014,.014,.016),warm=(1.,.76,.46),seed=3,groups=2,mull=3)
    top=lambda poly,y,h=2.,mm='metal_sk_iron':prism(plan(np.asarray(poly)),y,y+h,mm)
    # egg-shaped tower with spiral bands
    c=G(3767,-492.3); prof=lambda t:28.3*(.87+.52*t-.62*t*t-.0*t) if t<.5 else 28.3*(.975*math.sqrt(max(0,1-((t-.42)/.585)**2)))
    ys=np.linspace(0,1,17); n=18
    for i in range(16):
        for k in range(n):
            tw=lambda j,k_:(lambda a,r:(c[0]+r*math.sin(a),180*ys[j],c[1]+r*math.cos(a)))(2*math.pi*(k_+j*.5)/n,max(prof(ys[j]),.3)); q=[tw(i,k),tw(i,k+1),tw(i+1,k+1),tw(i+1,k)]; mm=A if (k//1)%3 else 'win_dark'; o+=quad(*q,mm,t0=[(k/9,1-ys[i]*2.2),((k+1)/9,1-ys[i]*2.2),((k+1)/9,1-ys[i+1]*2.2),(k/9,1-ys[i+1]*2.2)]) if mm==A else quad(*q,mm)
            o+=bar(q[0],q[3],.55,.35,'metal_sk_white')+bar(q[1],q[3],.45,.3,'metal_sk_white')
    o+=beacon(c[0],179,c[1])
    # wedge tower: south face leans back
    a=G(3607,-397); w=48; 
    for i in range(6):
        y0,y1=224.5*i/6,224.5*(i+1)/6; z=lambda y:a[1]-46*(y/224.5)*.94; q=[(a[0],y0,z(y0)),(a[0]+w,y0,z(y0)),(a[0]+w,y1,z(y1)),(a[0],y1,z(y1))]; o+=quad(*q,A,t0=[(0,1-y0/140),(1,1-y0/140),(1,1-y1/140),(0,1-y1/140)])
        for s in (0,1): x=a[0]+w*s; r=[(x,y0,z(y0)),(x,y0,a[1]-46),(x,y1,a[1]-46),(x,y1,z(y1))]; t=[((p[2]-a[1])/48,1-p[1]/140) for p in r]; o+=quad(*r,A,t0=t) if s else quad(*r[::-1],A,t0=t[::-1])
        for s in (0,1): o+=bar((a[0]+w*(s if i%2 else 1-s),y0,z(y0)+.2),(a[0]+w*.5,y1,z(y1)+.2),.8,.5,'metal_sk_white')
        o+=bar((a[0],y1,z(y1)+.2),(a[0]+w,y1,z(y1)+.2),.8,.5,'metal_sk_white')
    o+=skin(rectp(50,12,a[0]+24,a[1]-52),0,rectp(50,12,a[0]+24,a[1]-52),216,B); o+=top(rectp(50,12,a[0]+24,a[1]-52),216,3); o+=beacon(a[0]+24,219,a[1]-52)
    p22=[(3595,-529),(3583,-522),(3541,-465),(3540,-450),(3568,-449),(3593,-460),(3602,-484),(3618,-504),(3625,-514),(3616,-520)]
    p22=np.array([G(*p) for p in p22]); C=p22.mean(0); o+=skin(p22,0,p22,240,B); q=C+(p22-C)*.86; o+=skin(q,240,q,278,B); o+=top(p22,240,1.); o+=top(q,278,1.5); o+=beacon(*[C[0],279,C[1]])
    t42=np.array([G(*p) for p in [(3490,-592),(3486,-582),(3511,-563),(3521,-548),(3532,-547),(3545,-561),(3550,-578),(3545,-586),(3521,-589),(3495,-600)]]); o+=skin(t42,0,t42,176,D); o+=top(t42,176,7,'metal_sk_iron'); o+=join([bar((*t42[i][:1],0,t42[i][1]),(t42[i][0],183,t42[i][1]),1.,1.,'metal_sk_white') for i in range(10)]); o+=beacon(t42[4][0],183,t42[4][1])
    he=np.array([G(*p) for p in [(3696,-680),(3740,-664),(3757,-690),(3711,-716)]]); C=he.mean(0); o+=skin(he,0,he,176,A); q=C+(he-C)*[.7,.8]; o+=skin(q,176,q,202,A); o+=top(he,176,1.); o+=top(q,202,1); o+=bar((C[0]+8,202,C[1]),(C[0]+8,230,C[1]),1.2,1.2,'metal_sk_white')+beacon(C[0]+8,230,C[1])
    b1=np.array([G(*p) for p in [(3730,-636),(3679,-661),(3647,-619),(3697,-595)]]); o+=skin(b1,0,b1,172,B); o+=top(b1,172,2)
    s0=np.array([G(*p) for p in [(3680,-374),(3709,-330),(3738,-330),(3743,-372)]]); s1=np.array([G(*p) for p in [(3708,-371),(3712,-366),(3736,-352),(3742,-371.5)]]); o+=skin(s0,0,s1,190,A,seg=5); o+=join([bar((s0[i][0],0,s0[i][1]),(s1[i][0],190,s1[i][1]),1.,1.,'metal_sk_white') for i in range(4)]); o+=beacon(s1[3][0]-1,190,s1[3][1]+1)
    sh=rectp(37,37,*G(3678.5,-473.5)); o+=skin(sh,0,sh,118,D); o+=top(sh,118,2)
    for h,pp in ((104,[(3597,-676),(3591,-661),(3590,-642),(3624,-636),(3629,-651),(3630,-669),(3610,-676)]),(125,[(3650,-294),(3680,-284),(3701,-287),(3711,-313),(3698,-329),(3670,-343),(3666,-314)])): q=np.array([G(*p) for p in pp]); o+=skin(q,0,q,h,D if h<110 else B); o+=top(q,h,2)
    # flared tower with a garden roof
    wt=np.array([G(*p) for p in [(3514,-104),(3540,-98),(3563,-96),(3574,-131),(3576,-160),(3550,-168),(3526,-170),(3516,-141)]]); o+=skin(wt*1.0,0,wt,150,B,seg=8,fn=lambda t:.80+.24*t**1.6); C=wt.mean(0); q=C+(wt-C)*1.04; q2=C+(wt-C)*[.98,.72]; o+=loft([np.c_[plan(q)[:,0],np.full(8,150.),plan(q)[:,1]],np.c_[plan(q2)[:,0],np.full(8,160.),plan(q2)[:,1]]],'emit_window_dim',capt=True)
    r=np.random.RandomState(8)      # lower offices between the towers
    for x,z in [(3560,-400),(3580,-330),(3650,-350),(3720,-420),(3700,-540),(3650,-560),(3560,-620),(3780,-400),(3800,-560),(3600,-250),(3660,-230),(3510,-220),(3480,-480),(3470,-380),(3780,-640),(3540,-700),(3640,-720)]:
        w,d,h=r.uniform(26,44),r.uniform(26,44),r.uniform(38,78); q=rectp(w,d,*G(x,z)); o+=skin(q,0,q,h,(A,B,D)[r.randint(3)]); o+=top(q,h,1.5)
    m.add(o.part(),'body')
# ------------------------------------------------------------------ White Tower: origin at its centre, +Z = south, towards the river
def tower_of_london(m):
    set_det(2); o=Bag(); W,D_,H=36.0,34.6,26.0; S1='tri_rag'; b=.55
    def front(L,n,entr=False):
        q=Bag(); w=(L-5.2)/n; hs=[]
        for i in range(n):
            x=-L/2+2.6+w*(i+.5)
            for y,ww,h,k in ((3.0,.9,1.7,0),(8.6,1.9,3.4,1),(14.4,1.9,3.6,1),(20.3,1.8,2.7,1)):
                A=arch_pts(ww,h,'round',6,x,y); hs.append(A); q+=reveal(A,.8,P); e=(E1,DK,E2,DK,E2)[(i*3+int(y)+n)%5]; q+=flat(A,(),e,-.8); q+=around([tuple(p) for p in A[1:]]+[tuple(A[0])],[(0,0),(0,.10),(.36,.10),(.36,0)],P)
                if k: q+=slab(.16,h-.05,.18,P,x,y,-.72)+slab(ww,.14,.16,P,x,y+h*.55,-.72)
        q+=flat(rect(-L/2,0,L/2,H),hs,S1,0)
        for i in range(n+1): x=-L/2+2.6+w*i; q+=slab(1.5,H-4.2,.55,S1,x,0,0) if 0<i<n else slab(3.4,H,.9,S1,-L/2+1.6 if i==0 else L/2-1.6,0,0); q+=quad((x-.75,H-4.2,.55),(x+.75,H-4.2,.55),(x+.75,H-3.2,0),(x-.75,H-3.2,0),P) if 0<i<n else Part()
        q+=sweep([(1.5,-.3),(1.5,1.1),(.25,3.2),(0,3.3)],[(-L/2,0),(L/2,0)],S1); q+=sweep([(0,H-.5),(.22,H-.4),(.22,H-.15),(0,H)],[(-L/2,0),(L/2,0)],P); q+=battle([(-L/2,.05),(L/2,.05)],H,S1,1.75,.7,1.7,.85); return q.part()
    fr,sd=front(W,6),front(D_,5); o+=fr.at(0,0,D_/2)+fr.x(R(180)).at(0,0,-D_/2)+sd.x(R(90)).at(W/2,0,0)+sd.x(R(-90)).at(-W/2,0,0)
    o+=cap(rectp(W,D_),H-.6,'tri_lead_sk'); o+=gable_roof(12.5,H-.6,2.6,-14.5,14.5,'tri_lead_sk').at(-7.2,0,0)+gable_roof(11,H-.6,2.6,-14.5,14.5,'tri_lead_sk').at(6.6,0,0)
    apse=[(5.6*math.sin(a),5.6*math.cos(a)) for a in np.linspace(0,math.pi,11)]; q=sweep([(.9,0),(.9,1.),(0,2.6),(0,H-.4),(.22,H-.3),(.22,H-.1),(0,H)],apse,S1)+battle([(x*1.0,z) for x,z in apse],H,S1,1.75,.6,1.5,.8)+cap(plan(np.array(apse)),H-.2,'tri_lead_sk')
    for a in (30,65,115,150): A=arch_pts(1.3,3.6,'round',6,0,14.2); q+=flat(A,(),E2,5.66).x(R(a))+around([tuple(p) for p in A[1:]]+[tuple(A[0])],[(0,0),(0,.12),(.32,.12),(.32,0)],P,5.58).x(R(a))+flat(arch_pts(1.2,2.8,'round',6,0,8.6),(),DK,5.66).x(R(a))
    o+=q.at(W/2+.2,0,D_/2-8.4)
    def turret_(sq,x,z):
        t=Bag(); p=plan(ngon(4,2.7)) if sq else plan(ngon(20,3.5)); y0=0 if not sq else H-1; t+=sweep([(.5,0),(.5,1.),(0,2.6)] if not sq else [(0,y0)],p,S1,closed=True) if not sq else Part(); t+=sweep([(0,y0),(0,33.0),(.25,33.1),(.25,33.4),(0,33.5)],p,S1,closed=True,split_corners=True); r=2.7 if sq else 3.5
        t+=battle([tuple(v) for v in p]+[tuple(p[0])],33.4,S1,1.3,.45,1.05,.6); t+=cap(p,33.4,'tri_lead_sk')
        for k in range(4):
            for y in ((29.3,) if sq else (8.6,14.4,20.3,29.3)): A=arch_pts(.95,2.4,'round',5,0,y); t+=flat(A,(),DK,r+.03).x(R(90*k))+around([tuple(v) for v in A[1:]]+[tuple(A[0])],[(0,0),(0,.10),(.26,.10),(.26,0)],P,r-.02).x(R(90*k))
        t+=lathe([(2.05,33.4),(2.05,34.2),(2.3,34.5),(2.45,35.3),(2.2,36.3),(1.5,37.2),(.7,37.9),(.28,38.7),(.16,39.6),(.10,40.2)],20,'tri_lead_sk'); t+=sphere(.32,10,'gold_sk').at(0,40.3,0)+tube([(0,40.4,0),(0,43.6,0)],.05,5,'gold_sk')+panel([(0,0),(1.3,.12),(1.5,.55),(1.1,.7),(0,.62)],.04,'gold_sk').at(.02,42.3,-.02); t+=lathe([(.55,41.2),(.55,41.35),(.45,41.35),(.45,41.2)],10,'gold_sk'); return t.part().at(x,0,z)
    o+=turret_(True,-W/2+1.6,D_/2-1.6)+turret_(True,W/2-1.6,D_/2-1.6)+turret_(True,-W/2+1.6,-D_/2+1.6)+turret_(False,W/2-1.6,-D_/2+1.6)
    # timber stair to the raised door on the south side
    x=-9.4; o+=flat(arch_pts(1.7,3.0,'round',6,x,5.1),(),'emit_window',D_/2+.03); o+=around([tuple(p) for p in arch_pts(1.7,3.0,'round',6,x,5.1)[1:]]+[(x-.85,5.1)],[(0,0),(0,.25),(.45,.25),(.45,0)],P,D_/2); mat('tri_wood_sk',(.20,.13,.08),.8); w_='tri_wood_sk'; z=D_/2+2.1
    o+=box(3.4,.18,3.2,w_,x,4.9,z); o+=join([box(1.7,.12,.34,w_,x+1.9+.36*i,4.9-.245*(i+1),z,bottom=True).x(np.eye(4)) for i in range(19)]); o+=join([bar((x-1.6,0,z+e),(x-1.6,6.0,z+e),.18,.18,w_)+bar((x+1.6,0,z+e),(x+1.6,6.0,z+e),.18,.18,w_)+bar((x+1.6,5.9,z+e),(x+8.7,1.2,z+e),.10,.12,w_)+bar((x+1.6,4.8,z+e),(x+8.7,.1,z+e),.12,.30,w_)+bar((x+8.7,0,z+e),(x+8.7,1.3,z+e),.16,.16,w_) for e in (-.9,.9)])
    m.add(o.part(),'body')
    for x in (-14,-5,5,14):
        for s in (-1,1): m.flood((x,.4,s*(D_/2+9)),(x,13,s*D_/2),1.0,2900,95,.8,.4)
    for z in (-11,0,11):
        for s in (-1,1): m.flood(((W/2+18) if s>0 and z>8 else s*(W/2+9),.4,z),(W/2+6 if s>0 and z>8 else s*W/2,13,z),1.0,2900,95 if not(s>0 and z>8) else 70,.8,.4)
    for sx in (-1,1):
        for sz in (-1,1): m.flood((sx*8,26.2,sz*8),(sx*(W/2-2),35,sz*(D_/2-2)),.9,3100,90); m.flood((sx*(W/2+12),.5,sz*(D_/2+12)),(sx*(W/2-1),31,sz*(D_/2-1)),.9,2900,50)
# ------------------------------------------------------------------ Royal Festival Hall: +Z = the river front
def royal_festival_hall(m):
    set_det(1); o=Bag(); W,D_=72.,66.; F=tower_mat('rfh',1.6,cols=36,rows=8,lit=1.6,base=(.07,.055,.04),warm=(1.,.80,.52),seed=6,groups=5)
    o+=box(W+8,4.6,D_+10,P,0,0,-1); o+=flat(rect(-W/2-2,.3,W/2+2,4.0),(),F,D_/2+4.05,t0=True) if False else tq(W+4,3.6,F,(0,0,2,.25),0,.4,D_/2+4.06); o+=slab(W+9,.5,2.2,P,0,4.4,D_/2+3.2); o+=join([box(.5,4.2,.5,P,-W/2-2+(W+4)*i/12,0,D_/2+5.) for i in range(13)])
    o+=box(W,17.5,D_-6,P,0,4.6,-3); z=D_/2-6
    o+=tq(46,13.2,F,(0,.1,1.4,.9),0,6.2,z+2.6); o+=box(47.5,15.6,2.5,P,0,5.4,z+1.2); 
    for i in range(13): o+=slab(.45,13.4,.7,P,-23+46*i/12,6.1,z+2.5)
    for y in (9.4,12.8,16.2): o+=slab(46.4,.35,.75,P,0,y,z+2.5)
    for s in (-1,1):
        for i in range(4):
            for y in (7.2,11.4,15.6): o+=slab(2.6,2.6,.12,'metal_sk_white',s*(26.0+2.9*i),y,z)+flat(rect(-1.05,.3,1.05,2.3),(),(E1,E2,DK)[(i+int(y))%3],z+.14).at(s*(26.0+2.9*i),y,0)
    for s in (-1,1): o+=tq(D_-14,11,F,(0,.1,1.3,.8),0,7.2,W/2+.06).x(R(90*s))
    o+=slab(W+1.5,.7,1.2,P,0,21.9,z-.2); o+=box(W-3,.7,D_-9,P,0,22.1,-3)
    a=np.linspace(-1,1,17); ar=[(23.5*t,25.6+6.4*(1-t*t)) for t in a]; o+=box(47,3.4,D_-14,P,0,22.4,-5); zz=(D_/2-12,-D_/2+2); o+=grid(np.array([[(x,y,q) for x,y in ar] for q in zz]),'tri_copper_sk'); 
    for q,s in ((zz[0],1),(zz[1],-1)): pf=[(x*s,y) for x,y in (ar if s<0 else ar[::-1])]; pf=pf if area2(np.array(pf))>0 else pf[::-1]; o+=flat(np.array(pf),(),P,0).x(R(0 if s>0 else 180)).at(0,0,q)
    o+=join([tube([(x,y+.08,q) for x,y in ar[::2]],.10,4,'tri_copper_sk',caps=False) for q in np.linspace(*zz,12)]); o+=slab(47.5,.4,1.6,P,0,25.5,zz[0]-.4)
    import text
    o+=text.text('ROYAL FESTIVAL HALL',1.7,'emit_crown',depth=.2).at(0,24.2,zz[0]+.35)
    # the great Christmas tree of lights on the terrace is left to the scene; terrace rail and lamps here
    o+=join([bar((-W/2-3.5,y,D_/2+3.6),(W/2+3.5,y,D_/2+3.6),.06,.06,'metal_sk_iron') for y in (5.3,5.9)]); o+=join([lathe([(.06,4.6),(.05,8.0),(.22,8.1),(.26,8.5),(0,8.7)],6,'metal_sk_white').at(x,0,D_/2+2.6)+box(.34,.28,.34,'emit_lamp',x,8.12,D_/2+2.6) for x in np.linspace(-W/2,W/2,11)])
    m.add(o.part(),'body')
    for x in np.linspace(-32,32,8): m.flood((x,5.2,D_/2+2),(x,17,z),.8,3100,110,.9,.4)
    for x in (-16,0,16): m.flood((x,23.6,D_/2-7),(x,31,D_/2-14),.7,3300,110)
    for s in (-1,1):
        for q in (-24,-4,16): m.flood((s*(W/2+3.4),4.8,q),(s*W/2,16,q),.9,3000,110)
# ------------------------------------------------------------------ Hungerford railway bridge with the two footbridges: X along the bridge
DECK_X=(-113.,132.)
def hungerford(m):
    o=Bag(); L=300.; yd=6.6; wh='metal_sk_white'
    # railway: lattice girders on brick and iron piers
    for z in (-9.5,9.5):
        o+=bar((-L/2,yd-1.2,z),(L/2,yd-1.2,z),.9,.7,'metal_sk_iron')+bar((-L/2,yd+2.8,z),(L/2,yd+2.8,z),.9,.6,'metal_sk_iron'); n=60
        for i in range(n): a,b=-L/2+L*i/n,-L/2+L*(i+1)/n; o+=bar((a,yd-1,z),(b,yd+2.6,z),.26,.16,'metal_sk_iron')+bar((b,yd-1,z),(a,yd+2.6,z),.26,.16,'metal_sk_iron')
    o+=box(L,.7,20,'metal_sk_iron',0,yd-1.6,0,bottom=True)
    piers=[-125,-78,-31,16,63,110]
    for x in piers: o+=join([lathe([(2.3,-9),(2.2,yd-2.4),(2.7,yd-2),(2.7,yd-1.5)],14,'tri_granite_sk').at(x,0,z) for z in (-9.5,9.5)]); o+=box(2.6,3.0,16,'tri_granite_sk',x,yd-5,0,bottom=True)
    # footbridges: 5 m decks hung from leaning masts by fans of rods, a flight of stairs at each end
    X0,X1,RUN,RISE,yg,N=DECK_X[0],DECK_X[1],14.,6.48,.12,40; go,ri=RUN/N,RISE/N; ln=lambda u:yd-RISE*u/RUN; pav='tri_paving_sk'
    def lampost(x,y,z): return lathe([(.09,0),(.09,.12),(.05,.16),(.04,3.6),(.14,3.7),(.14,4.0),(0,4.1)],6,wh).at(x,y,z)+box(.26,.20,.26,'emit_lamp',x,y+3.65,z)
    def rail(a,b,z,n,blue,out=0):
        """handrail, wires, lit rail and posts between a=(x,y) and b; out = side of the string of bulbs"""
        q=Bag(); f=lambda t,h,dz=0.:(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t+h,z+dz); k=1 if z>0 else -1
        q+=bar(f(0,1.1),f(1,1.1),.09,.09,wh)+bar(f(0,.35,.02*k),f(1,.35,.02*k),.04,.05,'emit_blue' if blue else wh)+join([bar(f(0,h),f(1,h),.02,.02,wh) for h in (.6,.85)])
        q+=join([bar(f(i/n,-.02),f(i/n,1.1),.05,.07,wh,up=(1,0,0)) for i in range(n+1)])
        if out:
            dip=lambda t:-.03-.15*4*(t%1)*(1-t%1); ts=np.arange(n*4+1)/4; q+=bulbs([f(t/n,1.1+dip(t),.075*k) for t in ts],.022,'emit_lamp'); q+=tube([f(t/n,1.115+dip(t),.075*k) for t in ts[::2]],.006,3,'metal_sk_iron',caps=False)
        return q.part()
    def flight(side):
        """straight stairs going down along +X from the deck edge at x=0; steps follow the straight line within half a riser; side = z sign of the bulbs"""
        q=Bag(); w=2.5; q+=quad((0,yd,w),(go/2,yd,w),(go/2,yd,-w),(0,yd,-w),pav)
        for i in range(1,N+1):
            u=go*(i-.5); y1,y0=yd-ri*(i-1),(yd-ri*i if i<N else 0.); q+=quad((u,y0,w),(u,y0,-w),(u,y1,-w),(u,y1,w),pav); q+=quad((u-.055,y1+.004,w-.12),(u+.004,y1+.004,w-.12),(u+.004,y1+.004,-w+.12),(u-.055,y1+.004,-w+.12),wh)
            if i<N: q+=quad((u,y0,w),(u+go,y0,w),(u+go,y0,-w),(u,y0,-w),pav)
        st=np.array([(0,yd-.85),(12.6,0),(RUN,0),(RUN,yg+.14),(.3,yd),(0,yd)]); q+=panel(st,.10,wh,back=True).at(0,0,w)+panel(st,.10,wh,back=True).at(0,0,-w-.10); q+=quad((0,yd-.85,-w),(12.6,0,-w),(12.6,0,w),(0,yd-.85,w),wh)
        for e in (-1,1): q+=rail((0,yd),(RUN-.12,ln(RUN-.12)),e*2.4,8,True,e==side); q+=lampost(RUN-.12,0,e*2.47)
        for e in (-1,1): q+=lathe([(.17,-9),(.17,yd-RISE*6./RUN-.80)],10,wh).at(6.,0,e*1.75)
        q+=box(.30,.22,4.4,wh,6.,yd-RISE*6./RUN-.96,0,bottom=True); return q.part()
    masts=piers[1:]; lx=np.linspace(X0+.5,X1-.5,17); np_=int(round((X1-X0)/12.25)); pw_=(X1-X0)/np_
    for s in (-1,1):
        z=s*24.5; o+=join([box(pw_,.35,5.0,pav,X0+pw_*(i+.5),yd-.35,z)+box(pw_,.5,4.2,wh,X0+pw_*(i+.5),yd-.85,z,bottom=True) for i in range(np_)])
        for e in (-1,1): o+=rail((X0,yd),(X1,yd),z+e*2.4,int(round((X1-X0)/2.6)),e==s,e==s)
        o+=flight(s).at(X1,0,z)+flight(-s).x(R(180)).at(X0,0,z)
        for x in (X0+1.1,X1-1.1): o+=lathe([(1.25,-9),(1.05,yd-1.45)],14,'tri_granite_sk').at(x,0,z)+box(1.3,.60,4.4,'tri_granite_sk',x,yd-1.45,z,bottom=True)
        for x in masts:
            b=np.array([x,yd-3.,z+s*4.2]); t=np.array([x,yd+20.5,z+s*11.0]); o+=lathe([(2.4,-9),(2.2,yd-4.4),(1.4,yd-3.2)],12,'tri_granite_sk').at(x,0,z+s*4.2)
            o+=tube([b,b*.55+t*.45,t],.44,8,wh); o+=tube([t,t+[0,1.2,.35*s]],.10,5,wh); o+=sphere(.25,6,'emit_crown').at(*(t+[0,1.5,.4*s]))
            for k in (-1,1):       # every rod is fixed on the outer edge, so none crosses the walk
                for d in (7.,14.5,22.): o+=tube([t-[0,.4,0],(x+k*d,yd-.2,z+s*2.56)],.05,4,wh,caps=False)
                o+=tube([t-[0,.4,0],(x+k*3.,yd-.6,z+s*2.56)],.05,4,wh,caps=False)
            o+=tube([t-[0,.6,0],(x,-1.5,z+s*17.)],.06,4,wh,caps=False)
        o+=join([lampost(x,yd,z-s*2.47) for x in lx]); o+=lampost(lx[0],yd,z+s*2.47)+lampost(lx[-1],yd,z+s*2.47)
    m.add(o.part(),'body')
    W_=(1,.72,.45)
    for x in piers:
        for s in (-1,1): m.flood((x,1.5,s*20),(x,-1,s*10),.6,3000,110)
    for s in (-1,1):
        z=s*24.5
        for x in masts: m.flood((x+4,yd+.2,z),(x,yd+14,s*33),1.0,4200,80,.5,.3); m.flood((x-4,yd+.2,z),(x,yd+14,s*33),1.0,4200,80,.5,.3)
        for x in lx: m.point((x,yd+3.35,z-s*2.2),230,W_,.12)
        for d,x0 in ((1,X1),(-1,X0)):
            for e in (-1,1):
                m.point((x0+d*(RUN-.35),3.35,z+e*2.2),130,W_,.12)
                for u in (2.,5.,8.,11.): m.point((x0+d*u,ln(u)+.95,z+e*2.25),20,W_,.10)      # small lights under the handrail
# ------------------------------------------------------------------ The actors' church: Tuscan portico over the piazza, +Z = the piazza
def actors_church(m):
    set_det(2); o=Bag(); W=19.6; S1=P; mat('tri_brick_sk',(.36,.19,.125),.85)
    o+=flat(rect(-W/2,0,W/2,9.4),[arch_pts(1.9,4.2,'round',8,-6.1,2.6),arch_pts(1.9,4.2,'round',8,6.1,2.6),rect(-1.5,.35,1.5,5.4)],'tri_brick_sk',-6.2)
    for x in (-6.1,6.1): A=arch_pts(1.9,4.2,'round',8,x,2.6); o+=reveal(A,.4,S1,-6.2)+sash(1.9,4.2,'paint_sk_cream',E1,3,5,-.3,'round').at(x,2.6,-6.25)+around([tuple(p) for p in A[1:]]+[tuple(A[0])],[(0,0),(0,.12),(.30,.12),(.30,0)],S1,-6.2)
    o+=reveal(rect(-1.5,.35,1.5,5.4),.35,S1,-6.2); o+=flat(rect(-1.5,.35,1.5,5.4),(),'paint_sk_door',-6.5); o+=join([slab(1.1,1.35,.05,'paint_sk_door',s*.72,.7+1.55*k,-6.5) for s in (-1,1) for k in range(3)]); o+=slab(3.9,.5,.5,S1,0,5.4,-6.2)+slab(.42,5.05,.22,S1,-1.75,.35,-6.2)+slab(.42,5.05,.22,S1,1.75,.35,-6.2)
    o+=join([slab(.9,9.4,.25,S1,s*(W/2-.45),0,-6.2) for s in (-1,1)])
    for i in range(3): o+=box(W+1.4-.7*i,.16,7.4-.35*i,'tri_paving_sk',0,.16*i-.02,-2.4,bev=.02)
    y=.44; H=8.3
    for x in (-3.27,3.27): o+=column('tuscan',1.25,H,S1,q=2).at(x,y,0)
    for s in (-1,1): o+=cbox(1.35,H-.55,1.35,S1,s*9.0,y,0,.03)+cbox(1.55,.35,1.55,S1,s*9.0,y,0)+cbox(1.6,.22,1.6,S1,s*9.0,y+H-.55,0)+cbox(1.75,.33,1.75,S1,s*9.0,y+H-.33,0)
    y+=H; o+=box(W+.2,.75,1.25,S1,0,y,0,bottom=True)+join([box(1.2,.75,5.6,S1,s*9.0,y,-3.3,bottom=True) for s in (-1,1)]); o+=box(W-2.,.06,5.6,'tri_wood_sk2',0,y+.5,-3.3,bottom=True)
    e=2.0; o+=box(W+2*e,.22,1.25+2*e,S1,0,y+.95,0,bottom=True) if False else box(W+2*e,.24,41.2,S1,0,y+1.0,-18.3,bottom=True); o+=join([box(.42,.42,2.3,S1,x,y+.62,1.45,bottom=True) for x in np.linspace(-W/2-.9,W/2+.9,19)])+join([box(2.3,.42,.42,S1,s*(W/2+1.0),y+.62,z,bottom=True) for s in (-1,1) for z in np.linspace(-38.4,1.,32)])
    yb=y+1.24; hw=W/2+e; rh=4.6; o+=panel([(-hw+1.7,0),(hw-1.7,0),(0,rh-.75)],.25,'tri_brick_sk').at(0,yb,.42); L=math.hypot(hw,rh); a=math.degrees(math.atan2(rh,hw))
    for s in (-1,1): o+=bar((s*(hw+.05),yb+.10,-18.3),(0,yb+rh+.12,-18.3),41.4,.30,S1,up=(0,1,0)) ; o+=bar((s*(hw+.1),yb+.40,-18.3),(0,yb+rh+.42,-18.3),41.3,.12,'tri_slate_sk',up=(0,1,0))
    o+=lathe([(1.15,0),(1.15,.16),(1.0,.22),(.98,.08)],28,'gold_sk').x(R(90,'x')).at(0,yb+1.75,.66); o+=flat(ngon2(1.0,28),(),'emit_clock_sk',.70).at(0,yb+1.75,0); o+=join([slab(.05,.16,.02,'paint_sk_black',0,.76,0).x(R(-30*k,'z')).at(0,yb+1.75,.71) for k in range(12)]); o+=slab(.06,.70,.02,'paint_sk_black',0,0,0).x(R(-60,'z')).at(0,yb+1.75,.725)+slab(.09,.48,.02,'paint_sk_black',0,0,0).x(R(110,'z')).at(0,yb+1.75,.725)
    # the body of the church behind
    n=5; bw=31.8/n; A=arch_pts(2.0,5.2,'round',8,0,2.8); arc=around([tuple(p) for p in A[1:]]+[tuple(A[0])],[(0,0),(0,.12),(.32,.12),(.32,0)],S1)
    one=flat(rect(-bw/2,0,bw/2,9.6),[A],'tri_brick_sk',0)+reveal(A,.35,S1)+sash(2.0,5.2,'paint_sk_cream',E2,3,6,-.28,'round').at(0,2.8,.02)+arc+slab(bw,.6,.14,S1,0,0,0)
    for s in (-1,1): o+=join([one.at(-15.9+bw*(k+.5),0,0) for k in range(n)]).x(R(90*s)).at(s*W/2,0,-22.1)
    back=flat([(-W/2,0),(W/2,0),(W/2,9.6),(hw-2.4,yb),(0,yb+rh-.4),(-hw+2.4,yb),(-W/2,9.6)],[A],'tri_brick_sk',0)+reveal(A,.35,S1)+flat(A,(),E1,-.3)+arc+slab(W,.6,.14,S1,0,0,0); o+=back.x(R(180)).at(0,0,-38.0)
    # greenery and lanterns
    for x0,x1 in ((-8.4,-3.9),(-2.65,2.65),(3.9,8.4)): o+=garland(swag((x0,y-.15,.75),(x1,y-.15,.75),.9,9),.15,per=.34)
    for x in (-3.27,3.27,-9.0,9.0): o+=bow(.75).at(x,y-.55,.80)
    for x in (-5.85,0,5.85): o+=tube([(x,y+.5,-2.8),(x,y-1.7,-2.8)],.02,4,'metal_sk_iron')+lathe([(.05,-1.7),(.26,-1.85),(.30,-1.9)],6,'metal_sk_iron').at(x,y,-2.8)+lathe([(.16,-2.55),(.27,-1.92)],6,'emit_lamp').at(x,y,-2.8)+lathe([(0,-2.68),(.17,-2.56)],6,'metal_sk_iron').at(x,y,-2.8)
    m.add(o.part(),'body')
    for x in (-5.85,0,5.85): m.point((x,y-2.85,-2.8),130,(1,.72,.45),.16)
    for x in (-6,6): m.flood((x,.6,2.8),(x*.8,y+1,.3),.55,2900,110)
    for s in (-1,1): m.flood((s*4,y+1.4,2.2),(s*2.5,yb+2.4,.4),.35,3000,120)
mat('paint_sk_cream',(.72,.68,.58),.5); mat('paint_sk_door',(.05,.13,.10),.4); mat('paint_sk_black',(.02,.02,.02),.4); mat('emit_clock_sk',emit=(1,.90,.70),strength=.8); mat('tri_wood_sk2',(.52,.47,.38),.8); mat('leaf_fir',(.03,.10,.05),.75); mat('emit_fairy',emit=(1,.72,.36),strength=7.); mat('paint_ribbon',(.42,.02,.03),.45)
SHIFT=np.array([-1950.,0,-290.])     # the eastern district stands this far from its true place
def far_(x,z,yaw=0.,title=''): return dict(title=title,skyline=True,yaw=round(math.radians(yaw),5),fromWest=[x,0,z],fromEast=[round(x+SHIFT[0],1),0,round(z+SHIFT[2],1)],note='Distant view only, no position: place it at fromWest while the walker is in the western districts and at fromEast in the eastern one.')
rc=lambda n,x0,x1,z0,z1,h:dict(name=n,poly=[[x0,z0],[x1,z0],[x1,z1],[x0,z1]],height=h)
ALL=dict(
 st_pauls=dict(build=st_pauls,shots=[((-190,2,300),(0,48,0),42),((20,2,190),(0,38,60),50),((150,1.7,60),(10,40,20),62),((95,60,130),(0,60,20),50)],light=(1024,512),near={'*':.5,'err':.05},meta=far_(2521.3,-415.6,-83.85,"St Paul's Cathedral")),
 shard=dict(build=shard,shots=[((420,2,300),(0,150,0),42),((140,2,120),(0,110,0),70)],light=(0,0),meta=far_(3343.9,627.7,0,'The Shard')),
 city_cluster=dict(build=city_cluster,shots=[((520,2,560),(-10,110,0),45),((-420,2,420),(-20,100,0),48),((-60,220,760),(0,90,0),45)],light=(0,0),meta=far_(3640,-450,0,'City of London')),
 tower_of_london=dict(build=tower_of_london,shots=[((-34,1.7,56),(2,17,0),58),((48,1.7,44),(0,17,0),58),((-14,1.7,33),(-8,8,17),62),((40,34,52),(4,24,0),48)],world=(2111.6,0,-70.0),yaw=-5.3,light=(1024,512),near={'*':.8,'err':.02},far={'*':.25,'err':.25},meta=dict(title='White Tower',collision=[rc('keep',-19.2,19.2,-18.4,18.4,33),rc('apse',18,25,2,16,26),rc('stair',-11.4,-.4,17,21,5)],viewpoints=[dict(pos=[-34,1.7,56],look=[2,17,0])])),
 royal_festival_hall=dict(build=royal_festival_hall,shots=[((-60,1.7,95),(0,14,10),58),((70,1.7,70),(0,14,0),62),((0,60,130),(0,12,0),45)],world=(1241.2,0,472.2),yaw=-124.,light=(512,256),meta=dict(title='Royal Festival Hall',collision=[rc('hall',-41,41,-39,38.5,26)],viewpoints=[dict(pos=[-60,1.7,95],look=[0,14,10])])),
 hungerford=dict(build=hungerford,shots=[((60,8.3,24.5),(-60,7.4,24.5),66),((152,1.8,24.5),(134,5.6,24.5),66),((156,1.8,44),(136,3.6,24.5),60),((-150,1.7,130),(0,8,0),60)],world=(1000.,0,429.),yaw=-26.3,light=(1024,256),ground=-6.,meta=dict(title='Hungerford and footbridges',decks=[dict(name='footbridge',y=6.6,z=s*24.5,x=list(DECK_X),width=4.6) for s in (-1,1)],stairs=[dict(name=n,z=s*24.5,x=[x0,x1],y=[6.6,.12],width=4.6) for s in (-1,1) for n,x0,x1 in (('north',-113.,-127.),('south',132.,146.))],note='X runs along the bridge. Walking height on the stairs is the straight line from (x[0],y[0]) to (x[1],y[1]).')),
 actors_church=dict(build=actors_church,shots=[((-9,1.7,17),(0,6,0),62),((13,1.7,9),(0,6,-1),66),((3,1.7,4.5),(0,4.5,-4),74),((-34,9,-52),(0,5,-20),58)],world=(778.45,0,-178.4),yaw=125.5,light=(512,256),near={'*':.9,'err':.003},far={'*':.35,'err':.05},meta=dict(title="The actors' church",collision=[rc('column',-4.0,-2.6,-.7,.7,9),rc('column',2.6,4.0,-.7,.7,9),rc('pier',-9.8,-8.2,-.8,.8,9),rc('pier',8.2,9.8,-.8,.8,9),rc('church',-9.9,9.9,-38.1,-6.2,15)],viewpoints=[dict(pos=[-9,1.7,17],look=[0,6,0])],note="The whole church: it replaces the plain building of that name in the city data, whose outline includes the portico.")))
if __name__=='__main__':
    os.environ.setdefault('LM_MODE',sys.argv[1] if len(sys.argv)>1 else 'fast')
    for n in sys.argv[2:]:
        k=dict(ALL[n]); two=k.get('far') is not None; run(n,k.pop('build'),k.pop('shots'),lods=two,**k)
