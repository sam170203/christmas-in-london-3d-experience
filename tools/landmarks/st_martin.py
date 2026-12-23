"""St Martin-in-the-Fields (James Gibbs, 1721-26): hexastyle Corinthian portico, giant pilasters, Gibbs surrounds, 58.5 m steeple."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'lib'))
from pipe import *; from classical import *; from ornament import *
P='tri_portland'; LD='tri_lead'; mat('emit_window_ch',emit=(1,.66,.32),strength=1.5); mat('tri_paving',(.36,.35,.33),.75)
Y0,YC,YE,YB=1.5,11.6,13.95,15.2; W,BW=9.5,12.55; ZF,ZB,ZR=24.7,17.3,-24.6; D=1.03
def sidewall(L,n,o,rng):
    """long elevation of length L along x, facing +Z, n window bays between giant pilasters"""
    s=L/n; cs=[-L/2+s*(i+.5) for i in range(n)]; lo=[arch_pts(1.75,1.75,'seg',6,c,2.45,.28) for c in cs]; up=[arch_pts(1.95,4.9,'round',8,c,5.7) for c in cs]
    o+=wall(-L/2,L/2,Y0,4.75,lo,P,0,.45); o+=wall(-L/2,L/2,4.75,YC,up,P,0,.5)
    for i,c in enumerate(cs):
        o+=gibbs(1.75,1.75,P,'seg',.10,.26,3,c,2.45,0,.28); o+=slab(2.5,.18,.20,P,c,2.27,0); o+=sash(1.75,1.75,'metal_dark','win_dark' if i%2 else 'emit_window_ch',4,3,kind='seg',rise=.28,bar_=.03).at(c,2.45,-.4)
        o+=gibbs(1.95,4.9,P,'round',.12,.32,4,c,5.7,0); o+=slab(2.9,.20,.24,P,c,5.5,0); o+=sash(1.95,4.9,'metal_dark','emit_window_ch',5,8,kind='round',bar_=.03).at(c,5.7,-.45)
    q=pilaster('corinthian',D,YC-Y0,P,.22,q=.7)
    for i in range(n+1): x=-L/2+s*i; o+=q.at(np.clip(x,-L/2+.56,L/2-.56),Y0,0)
def tower(m):
    o=Bag(); f=lambda q:[q.x(R(90*k)) for k in range(4)]
    # stage 1: square base with oculus
    a=3.75; y=YE-.6; 
    F=Bag(); oc=np.column_stack([.95*np.cos(t:=np.linspace(0,2*np.pi,17)[:-1]),19.2-2.0+.95*np.sin(t)]); F+=wall(-a,a,y,20.3,[oc],P,a,.3); F+=flat(oc,(),'win_dark',a-.3); F+=around(oc,archi_prof(.30,.12),P,a,closed=True); 
    for s in (-1,1): F+=quoins(s*a,y+1.6,20.0,P,.55,(.7,1.05),.07,s,a)
    o+=f(F.part()); o+=sweep(cornice_prof(.75,.55)+[0,20.0],plan(rectp(2*a,2*a)),P,closed=True); o+=cap(rectp(2*a,2*a),20.75,LD)
    o+=prism(rectp(7.1,7.1),20.7,21.6,P,.03)
    # stage 2: belfry, paired Ionic pilasters, louvred arches, urns
    a=3.35; F=Bag(); y0,y1=21.6,28.6; ap=arch_pts(1.95,5.2,'round',8,0,y0+.45); F+=wall(-a,a,y0,y1,[ap],P,a,.45); F+=louvres(1.95,5.2,'tri_wood',n=10,z=a-.12).at(0,y0+.45,0); F+=around(list(ap[1:])+[ap[0]],archi_prof(.30,.12),P,a,caps=True); F+=panel([(-.17,y0+5.5),(.17,y0+5.5),(.25,y0+6.2),(-.25,y0+6.2)],.25,P).at(z=a)
    for x in (-2.85,-1.75,1.75,2.85): F+=pilaster('ionic',.72,y1-y0,P,.16).at(x,y0,a)
    o+=f(F.part()); o+=entablature(plan(rectp(2*a+.25,2*a+.25)),y1,1.65,P,closed=True); yb=y1+1.65; o+=cap(rectp(2*a+.3,2*a+.3),yb,LD)
    for sx in (-1,1):
        for sz in (-1,1): o+=prism(rectp(.85,.85,sx*3.0,sz*3.0),yb,yb+.7,P,.03); o+=urn(1.75,P).at(sx*3.0,yb+.7,sz*3.0)
    # stage 3: clock
    a=2.55; F=Bag(); y0,y1=yb,yb+3.25; F+=quad((-a,y0,a),(a,y0,a),(a,y1,a),(-a,y1,a),P); F+=slab(3.3,3.05,.16,P,0,y0+.1,a); F+=dial(1.27,'paint_dial_blue','gold_leaf',5,24).at(0,y0+1.62,a+.17); 
    F+=pediment(3.3,y1-.02,.55,.3,.25,P,a+.12,depth=.12,mod=False)
    o+=f(F.part()); o+=sweep(cornice_prof(.45,.35)+[0,y1-.42],plan(rectp(2*a,2*a)),P,closed=True); o+=cap(rectp(2*a+.3,2*a+.3),y1,LD)
    # stage 4: octagon with engaged Corinthian columns
    y0=y1; o+=prism(ngon(8,2.45),y0,y0+.75,P,.03); y0+=.75; y1=y0+5.6; r=1.95; pl=plan(ngon(8,r))
    for k in range(8):
        F=Bag(); ww=2*r*np.sin(np.pi/8); ap=r*np.cos(np.pi/8); A=arch_pts(.82,3.7,'round',6,0,y0+.55); F+=wall(-ww/2,ww/2,y0,y1,[A],P,ap,.4); F+=flat(A,(),'emit_window_ch' if k%2 else 'win_dark',ap-.4); F+=around(list(A[1:])+[A[0]],archi_prof(.16,.07),P,ap); o+=F.x(R(45*k)); o+=column('corinthian',.40,y1-y0,P,0,capq=.7).at(0,y0,r+.12).x(R(45*k+22.5))
    o+=entablature(plan(ngon(8,r+.16)),y1,1.05,P,closed=True); y2=y1+1.05; o+=cap(ngon(8,r+.2),y2,LD)
    for k in range(8): o+=urn(1.0,P,8).at(0,y2,r-.05).x(R(45*k+22.5))
    # stage 5: concave obelisk spire with ovals
    n=9 if not lod() else 4; H=53.7-y2; t=np.linspace(0,1,n); rr=1.62*(1-t)**1.25+.27; rings=[np.column_stack([q[:,0],np.full(8,y2+H*tt),q[:,1]]) for tt,rv in zip(t,rr) for q in [plan(ngon(8,rv))]]; o+=loft(rings,P)
    if not lod():
        for k in range(8):
            for tt,sz in ((.10,.30),(.30,.22),(.52,.15)): rv=np.interp(tt,t,rr)*np.cos(np.pi/8); sl=(np.interp(tt+.03,t,rr)-np.interp(tt-.03,t,rr))*np.cos(np.pi/8)/(H*.06); th=np.linspace(0,2*np.pi,11)[:-1]; e=np.column_stack([sz*.62*np.cos(th),sz*np.sin(th)]); q=flat(e,(),'win_dark',.03)+around(e,[(0,-.02),(0,.07),(.07,.07),(.07,-.02)],P,0,closed=True); o+=q.x(R(45*k)@T(0,y2+H*tt,rv)@R(np.degrees(np.arctan(sl)),'x'))
        for k in range(8): o+=tube([(0,y2+H*tt,rv*1.0) for tt,rv in zip(t,rr)],.055,4,P,caps=False).x(R(45*k+22.5))
    o+=lathe(np.array([(.30,-.1),(.42,.05),(.30,.2),(.20,.45),(.30,.6),(.12,.75)])+[0,53.7],12,P); o+=sphere(.36,12,'gold_leaf').at(0,54.8); o+=lathe([(.05,55.1),(.04,57.6),(0,57.7)],6,'gold_leaf'); o+=crown(.7,'gold_leaf',.06).at(0,55.6,-.03); o+=panel([(-.75,56.75),(.25,56.85),(.55,57.0),(.25,57.15),(-.75,57.25),(-.5,57.0)],.05,'gold_leaf',back=True).at(z=-.025); o+=sphere(.10,8,'gold_leaf').at(0,57.75); o+=lathe([(.03,57.8),(0,58.5)],5,'gold_leaf')
    return o.part()
def build(m):
    set_det(2); rng=np.random.default_rng(2); o=Bag()
    # steps on three sides, podium
    n=9; pth=[(-W-.25,ZB),(-W-.25,ZF+.25),(W+.25,ZF+.25),(W+.25,ZB)]; tr=.34; pr=[]
    for i in range(n): e=(n-1-i)*tr; pr+=[(e+tr,i*Y0/n)] if i==0 else []; pr+=[(e+tr,(i+1)*Y0/n-.012),(e+tr-.012,(i+1)*Y0/n),(e,(i+1)*Y0/n)]
    o+=sweep(np.array(pr)-[tr,0],pth,P); o+=cap([(-W-.25,ZF+.25),(W+.25,ZF+.25),(W+.25,ZB),(-W-.25,ZB)],Y0,'tri_paving')
    # columns: six in front, one behind on each side, pilasters on the wall
    xs=[1.82,5.12,8.42]; col=column('corinthian',D,YC-Y0,P,24,3,rows=2,capq=.5); zf=ZF-.62
    for s in (-1,1):
        for x in xs: o+=col.at(s*x,Y0,zf)
        o+=col.at(s*xs[2],Y0,zf-3.35)
        for x in xs: o+=pilaster('corinthian',D,YC-Y0,P,.22).at(s*x,Y0,ZB)
    hw=xs[2]+D*.43; o+=entablature([(-hw,ZB),(-hw,zf+D*.43),(hw,zf+D*.43),(hw,ZB)],YC,YE-YC,P,mod=True,mx=6); i_=hw-.9; zi=zf-.45; o+=sweep([(0,YC),(0,YE-.7)],[(-i_,ZB),(-i_,zi),(i_,zi),(i_,ZB)][::-1],P)
    o+=cap(rectp(2*hw,.9,0,zf),YC,P,down=True); [o.append(cap(rectp(.9,zi-ZB,s*(hw-.45),(zi+ZB)/2),YC,P,down=True)) for s in (-1,1)]
    # coffered ceiling
    o+=cap(rectp(2*i_,zi-ZB,0,(zi+ZB)/2),YE-.7,P,down=True)
    for x in (-5.12,-1.82,1.82,5.12): o+=box(.5,.45,zi-ZB,P,x,YE-1.15,(zi+ZB)/2,bottom=True)
    for z in (zf-3.35,): o+=box(2*i_,.45,.5,P,0,YE-1.15,z,bottom=True)
    ch=.42*(YE-YC); o+=pediment(2*hw,YE,2.95,ch,.92*ch,P,zf+D*.43,depth=.6); o+=gable_roof(2*hw+.9,YE,3.55,ZB-6,zf+D*.43,LD); o+=royal_arms(7.0,P).at(0,YE+.12,zf-.25)
    # west wall behind the portico with three doors
    dr=[(0,1.9,4.2),(-5.2,1.6,3.6),(5.2,1.6,3.6)]; ops=[arch_pts(w,h,'rect',x=x,y=Y0) for x,w,h in dr]+[arch_pts(1.7,3.2,'round',7,x,7.2) for x,_,_ in dr]; o+=wall(-BW,BW,Y0,YC,ops,P,ZB,.45); o+=quad((-BW,YC,ZB),(BW,YC,ZB),(BW,YE-.6,ZB),(-BW,YE-.6,ZB),P)
    for x,w,h in dr:
        o+=sash(w,h,'tri_wood','emit_window_ch',2,4,fr=.14,bar_=.09).at(x,Y0,ZB-.4); o+=around([(x+w/2,Y0),(x+w/2,Y0+h),(x-w/2,Y0+h),(x-w/2,Y0)],archi_prof(.34,.14),P,ZB,caps=True); o+=hood(w+1.0,P,.6,.45,'tri' if x==0 else 'flat',Y0+h+.5).at(x,0,ZB); o+=sash(1.7,3.2,'metal_dark','emit_window_ch',4,5,kind='round').at(x,7.2,ZB-.4); o+=gibbs(1.7,3.2,P,'round',.1,.28,3,x,7.2,ZB)
    for s in (-1,1): o+=pilaster('corinthian',D,YC-Y0,P,.22).at(s*(BW-.56),Y0,ZB)
    # side elevations + east end
    L=ZB-ZR; S=Bag(); sidewall(L,7,S,rng); S=S.part(); zc=(ZB+ZR)/2; o+=S.x(T(BW,0,zc)@R(90)); o+=S.x(T(-BW,0,zc)@R(-90))
    E=Bag(); v=[arch_pts(3.1,6.2,'round',9,0,4.9),arch_pts(1.2,4.3,'rect',x=-2.75,y=4.9),arch_pts(1.2,4.3,'rect',x=2.75,y=4.9)]+[arch_pts(1.75,4.4,'round',7,x,5.7) for x in (-8,8)]; E+=wall(-BW,BW,Y0,YC,v,P,0,.5); E+=sash(3.1,6.2,'metal_dark','emit_window_ch',6,8,kind='round').at(0,4.9,-.42)
    for x in (-2.75,2.75): E+=sash(1.2,4.3,'metal_dark','emit_window_ch',3,6).at(x,4.9,-.42)
    for x in (-8,8): E+=sash(1.75,4.4,'metal_dark','emit_window_ch',4,7,kind='round').at(x,5.7,-.42); E+=gibbs(1.75,4.4,P,'round',.12,.32,4,x,5.7)
    for x in (-3.6,-1.85,1.85,3.6): E+=pilaster('ionic',.48,4.3,P,.14).at(x,4.9,0)
    E+=slab(8.2,.25,.3,P,0,4.65,0); E+=around(list(v[0][1:])+[v[0][0]],archi_prof(.4,.16),P,0,caps=True)
    for x in (-BW+.56,-5.2,5.2,BW-.56): E+=pilaster('corinthian',D,YC-Y0,P,.22).at(x,Y0,0)
    o+=E.x(T(0,0,ZR)@R(180))
    base=plan([(-BW,ZB),(BW,ZB),(BW,ZR),(-BW,ZR)]); o+=sweep([(.22,0),(.22,Y0-.18),(.12,Y0-.1),(.12,Y0),(0,Y0+.05)],base,P,closed=True,mx=8)
    # body entablature stops against the portico; balustrade; roof
    pb=[(W-.4,ZB),(BW,ZB),(BW,ZR),(-BW,ZR),(-BW,ZB),(-W+.4,ZB)]; o+=entablature([(p[0]+.12*np.sign(p[0]),p[1]+(.12 if p[1]>0 else -.12)) for p in pb],YC,YE-YC,P,mod=True,mx=10)
    for A,B_,k in (((BW-.35,ZB-.4),(BW-.35,ZR+.4),7),((-BW+.35,ZR+.4),(-BW+.35,ZB-.4),7),((BW-.4,ZR+.35),(-BW+.4,ZR+.35),4)): Lh=np.hypot(B_[0]-A[0],B_[1]-A[1]); o+=balustrade(A,B_,YB-YE,P,YE,space=.40,every=Lh/k)
    for s in (-1,1): o+=balustrade((s*9.5 if s>0 else -BW+.4,ZB-.35),(BW-.4 if s>0 else -9.5,ZB-.35),YB-YE,P,YE,space=.38)
    o+=cap(base,YE+.01,LD,wt=.4); o+=gable_roof(2*BW-3.4,YE+.3,4.1,ZR+1.6,ZB-1,'tri_slate').dens(.5); o+=flat([(-BW+1.7,YE+.0),(BW-1.7,YE+.0),(BW-1.7,YE+.3),(0,YE+4.4),(-BW+1.7,YE+.3)],(),P,ZR+1.6).flip(); o+=flat([(-BW+1.7,YE+.0),(BW-1.7,YE+.0),(BW-1.7,YE+.3),(0,YE+4.4),(-BW+1.7,YE+.3)],(),P,ZB-1)
    m.add(o.part()); m.add(tower(m).at(0,0,ZB-4.1))
    # light: warm portico, cooler steeple
    for x in (-6.8,-3.5,0,3.5,6.8): m.point((x,Y0+.35,zf-3.3),200,K[2700],.2); m.point((x,YC-.2,zf-3.2),110,K[2700],.25)
    for x in (-11,-4,4,11): m.flood((x,.3,ZF+10.5),(x*.8,9.5,zf),.46,2700,72,1.)
    for z in np.linspace(ZR+3,ZB-3,7):
        for s in (-1,1): m.flood((s*(BW+4.2),.3,z),(s*BW,8.5,z),.50,2700,105,1.)
    for x in (-8,0,8): m.flood((x,.3,ZR-4.5),(x,8,ZR),.45,2700,105,1.)
    zt=ZB-4.1
    for k in range(4):
        t=lambda x,y,z:tuple(R(90*k)[:3,:3]@np.array([x,y,z])+[0,0,zt])
        for s in (-1,1): m.flood(t(s*7.5,YE+2.2 if k else YE+4.2,9.0),t(s*.8,25.5,3.3),.55,3500,60,1.); m.flood(t(s*2.6,20.95,3.52),t(s*1.2,27.5,3.3),.35,3000,95,1.,.1)
        m.flood(t(2.2,yb_:=30.4,3.2),t(.6,32,2.6),.35,3500,110,1.,.1); m.flood(t(0,33.7,2.9),t(0,38,1.9),.7,3500,80,1.,.1); m.flood(t(16,18,24),t(0,45,1),.62,4000,30,1.); 
if __name__=='__main__':
    c=[[-9.8,17.3],[-13.0,17.3],[-13.0,-25.0],[13.0,-25.0],[13.0,17.3],[9.8,17.3],[12.7,17.3],[12.7,27.9],[-12.7,27.9],[-12.7,17.3]]
    run('st_martin',build,[((-13,1.7,58),(0,25,14),80),((-9,1.7,40),(0,9,22),72),((30,1.7,34),(10,9,10),75),((-16,30,45),(0,40,13),52)],world=(556.7,0,136.5),yaw=-90,light=(2048,1024),
      meta=dict(title='St Martin-in-the-Fields',collision=[dict(poly=[[-12.7,17.3],[-12.7,27.9],[12.7,27.9],[12.7,17.3],[12.8,17.2],[12.8,-24.9],[-12.8,-24.9],[-12.8,17.2]],height=14)],viewpoints=[dict(pos=[-13,1.7,58],look=[0,25,14]),dict(pos=[-9,1.7,40],look=[0,9,22])]))
