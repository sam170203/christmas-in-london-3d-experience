"""Christmas decor and painted sheets shared by the market building, stalls and rides."""
import os
from classical import *
from PIL import Image,ImageDraw,ImageFont,ImageFilter
SCRT=SCR+'/work'
mat('emit_fairy',(1,.8,.5),.4,emit=(1,.62,.26),strength=6.); mat('emit_fairy_red',(1,.2,.1),.4,emit=(1,.10,.05),strength=3.); mat('leaf_mistletoe',(.10,.17,.05),.6); mat('leaf_fir',(.025,.07,.032),.75)
mat('paint_bauble_red',(.42,.012,.018),.16,.35); mat('gold_bauble',(.86,.56,.18),.20,.85); mat('metal_bauble_silver',(.74,.76,.80),.17,.85); mat('paint_ribbon',(.36,.008,.014),.45); mat('emit_globe',(1,.9,.7),.3,emit=(1,.74,.42),strength=3.2)
def octa(r,m):
    v=np.array([(0,-r*1.25,0),(r,0,0),(0,0,r),(-r,0,0),(0,0,-r),(0,r*1.25,0)]); return from_tris(v,np.array([(0,1,2),(0,2,3),(0,3,4),(0,4,1),(5,2,1),(5,3,2),(5,4,3),(5,1,4)]),m,v/r)
def bulbs(pts,r=.03,m='emit_fairy'):
    o=octa(r,m); return join([o.at(*p) for p in pts]) if len(pts) else Part()
def swag(a,b,drop,n=9): t=np.linspace(0,1,n)[:,None]; p=np.array(a)+(np.array(b)-np.array(a))*t; p[:,1]-=4*drop*(t*(1-t))[:,0]; return p
def garland(pts,r=.09,m='leaf_fir',per=.16,br=.028,seed=0,twigs=True,bm='emit_fairy'):
    """fir rope: jagged tube + needles + bulbs along the polyline"""
    p=np.asarray(pts,float); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]); n=max(3,int(L[-1]/.30)); s=np.linspace(0,L[-1],n); q=np.column_stack([np.interp(s,L,p[:,i]) for i in range(3)]); rng=np.random.default_rng(seed); o=Bag()
    if lod(): return tube(q[::3] if len(q)>6 else q,r,3,m,caps=False)
    o+=tube(q,r*(.75+.5*rng.random(n)),4,m,caps=False); k=max(2,int(L[-1]/per)); s=(np.arange(k)+.5)/k*L[-1]; c=np.column_stack([np.interp(s,L,p[:,i]) for i in range(3)]); d=rng.normal(size=(k,3)); d/=np.linalg.norm(d,axis=1,keepdims=True); o+=bulbs(c+d*r*1.12,br,bm)
    if twigs:
        k=int(L[-1]/.075); s=rng.random(k)*L[-1]; c=np.column_stack([np.interp(s,L,p[:,i]) for i in range(3)]); d=rng.normal(size=(k,3)); d/=np.linalg.norm(d,axis=1,keepdims=True); e=np.cross(d,rng.normal(size=(k,3))); e/=np.linalg.norm(e,axis=1,keepdims=True); a=c+e*.022; b=c-e*.022; tp=c+d*r*1.9; V=np.stack([a,b,tp],1).reshape(-1,3); T_=np.arange(3*k).reshape(-1,3); N=np.repeat(d,3,0); o+=from_tris(np.vstack([V,V]),np.vstack([T_,T_[:,::-1]+3*k]),m,np.vstack([N,N]))
    return o.part()
def bauble(r,m,n=20,cap_m='gold_bauble'): return sphere(r,n,m)+lathe([(r*.16,r*.96),(r*.16,r*1.12),(r*.05,r*1.13),(r*.04,r*1.25),(0,r*1.26)],8,cap_m)
def bell(h,m,rib=True):
    pr=np.array([(.50,0),(.52,.03),(.47,.09),(.39,.20),(.33,.36),(.30,.56),(.27,.74),(.20,.88),(.09,.96),(.05,1.),(.05,1.06),(0,1.07)])*h; o=lathe(pr,20,m)+lathe((pr[:9]*[.93,1.])[::-1],16,m)+sphere(.09*h,8,m).at(y=-.03*h); return o
def bow(w,m='paint_ribbon'):
    o=Bag()
    for s in (-1,1):
        t=np.linspace(0,2*np.pi,11); P=np.array([[(s*w*.27*(1-np.cos(q)),w*.17*np.sin(q)*(1.0),z) for q in t] for z in (-w*.07,w*.07)]); o+=grid(P,m)+grid(P[::-1],m)
        P=np.array([[(s*(.03+.20*v)*w,-.55*w*v,.03*w*np.sin(5*v)+0) for v in np.linspace(0,1,5)],[(s*(.03+.20*v)*w+s*.12*w,-.52*w*v,.03*w*np.sin(5*v)) for v in np.linspace(0,1,5)]]); o+=grid(P,m)+grid(P[::-1],m)
    o+=sphere(w*.075,7,m); return o.part()
def mistletoe(r,seed=0,k=150):
    """ball of leaf pairs, white berries as lights"""
    rng=np.random.default_rng(seed)
    if lod(): return sphere(r*.9,8,'leaf_mistletoe')
    o=Bag([sphere(r*.72,10,'leaf_mistletoe')]); i=np.arange(k)+.5; ph=np.arccos(1-2*i/k); th=np.pi*(1+5**.5)*i; D=np.column_stack([np.sin(ph)*np.cos(th),np.cos(ph),np.sin(ph)*np.sin(th)]); V=[];T_=[];N=[]
    for d in D:
        a=np.cross(d,rng.normal(size=3)); a/=np.linalg.norm(a)
        for s in (-1,1):
            tip=d*r*1.02+a*s*r*.27; b=d*r*.62; m_=(tip+b)/2+np.cross(a,d)*r*.075; m2=(tip+b)/2-np.cross(a,d)*r*.075; j=len(V); V+=[b,m_,tip,m2]; N+=[d]*4; T_+=[(j,j+1,j+2),(j,j+2,j+3),(j,j+2,j+1),(j,j+3,j+2)]
    o+=from_tris(np.array(V),np.array(T_),'leaf_mistletoe',np.array(N)); o+=bulbs(D[::2]*r*1.0,r*.045); return o.part()
FONTS=['/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf','/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf','/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf']
def signs(names,fn,w=1024,row=64,bg=None,cols=2):
    """atlas of fascia boards; returns path and list of (u0,v0,u1,v1)"""
    n=len(names); rows=(n+cols-1)//cols; W=w; H=rows*row; im=Image.new('RGB',(W,H)); d=ImageDraw.Draw(im); C=bg or [(18,46,36),(20,28,56),(66,14,20),(24,24,26),(236,228,208),(40,60,70),(70,48,24),(30,30,30)]; uv=[]
    for i,s in enumerate(names):
        x,y=(i%cols)*W//cols,(i//cols)*row; c=C[i%len(C)]; d.rectangle((x,y,x+W//cols,y+row),fill=c); f=ImageFont.truetype(FONTS[i%3 if FONTS[i%3] and os.path.exists(FONTS[i%3]) else 0],int(row*.56)); g=(232,196,120) if sum(c)<400 else (30,44,38); tw=d.textlength(s,font=f)
        while tw>W//cols-30: f=ImageFont.truetype(f.path,f.size-2); tw=d.textlength(s,font=f)
        d.text((x+(W//cols)/2,y+row/2),s,font=f,fill=g,anchor='mm'); d.rectangle((x+5,y+5,x+W//cols-6,y+row-6),outline=g); uv.append((x/W,1-(y+row)/H,(x+W/cols)/W,1-y/H))
    p=f'{SCRT}/{fn}.png'; im.save(p); return p,uv
def tq(w,h,m,uv,x=0,y=0,z=0.):
    """textured upright quad facing +Z, lower edge y"""
    u0,v0,u1,v1=uv; return quad((x-w/2,y,z),(x+w/2,y,z),(x+w/2,y+h,z),(x-w/2,y+h,z),m,t0=[(u0,v0),(u1,v0),(u1,v1),(u0,v1)])
def shelves(fn,n=4,W=320,H=256,seed=3):
    """warm shop interiors seen through glass (painted), n variants side by side"""
    rng=np.random.default_rng(seed); im=Image.new('RGB',(W*n,H)); uv=[]
    for k in range(n):
        a=Image.new('RGB',(W,H),(150,104,58)); d=ImageDraw.Draw(a); 
        for y in range(H): t=1-abs(y/H-.35)*1.1; d.line((0,y,W,y),fill=(int(205*t),int(142*t),int(78*t)))
        for r in range(5):
            y=34+r*44; x=6
            while x<W-10:
                w=int(rng.integers(7,22)); h=int(rng.integers(12,34)); c=[(176,40,34),(214,180,96),(60,92,60),(232,220,196),(120,70,36),(70,84,110),(196,120,60)][rng.integers(7)]; j=rng.random()*.5+.6
                if rng.random()<.86: d.rounded_rectangle((x,y-h,x+w,y),2,fill=tuple(int(v*j) for v in c)); d.line((x+1,y-h+2,x+1,y-2),fill=tuple(min(255,int(v*j*1.5)) for v in c))
                x+=w+int(rng.integers(1,6))
            d.rectangle((0,y,W,y+4),fill=(92,56,28)); d.line((0,y+5,W,y+5),fill=(250,206,140))
        for x in range(0,W+1,W//3): d.rectangle((x-3,0,x+3,H),fill=(74,44,24))
        for x in (W//6,W//2,5*W//6): g=Image.new('L',(W,H),0); ImageDraw.Draw(g).ellipse((x-34,-22,x+34,44),fill=210); a=Image.composite(Image.new('RGB',(W,H),(255,226,170)),a,g.filter(ImageFilter.GaussianBlur(15))); d=ImageDraw.Draw(a)
        im.paste(a.filter(ImageFilter.GaussianBlur(.8)),(W*k,0)); uv.append((k/n,0,(k+1)/n,1))
    p=f'{SCRT}/{fn}.png'; im.save(p); return p,uv
