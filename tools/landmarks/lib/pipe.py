"""Model -> Blender (bake, preview) -> GLB (own writer) -> gltf-transform/meshopt."""
import numpy as np, sys, os, json, struct, subprocess, time, math
from core import *
import core
import bpy
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..')); OUT=ROOT+'/public/models/landmarks'
TMP=SCR+'/work'; os.makedirs(TMP,exist_ok=True); os.makedirs(OUT,exist_ok=True)
THREADS=int(os.environ.get('LM_THREADS','2'))
t0=time.time()
def log(*a): print(f'[{time.time()-t0:6.1f}s]',*a,flush=True)

def pack(CH_wh,N,pad=2):
    """shelf packing with rotation. returns pos(px), rot, scale"""
    wh=np.array(CH_wh,float); rot=wh[:,1]>wh[:,0]; W=np.where(rot,wh[:,1],wh[:,0]); H=np.where(rot,wh[:,0],wh[:,1])
    def attempt(s):
        pw=np.maximum(np.ceil(W*s),1).astype(int)+1+2*pad; ph=np.maximum(np.ceil(H*s),1).astype(int)+1+2*pad
        if pw.max()>N or ph.max()>N or (pw*ph).sum()>N*N: return None
        o=np.lexsort((-pw,-ph)); pos=np.zeros((len(W),2),int); shelves=[]; ytop=0; from bisect import bisect
        # best-fit shelves: list of [remaining, y, h]
        rem=np.zeros(0); 
        ys=[];hs=[];xs=[]
        open_from=0
        for i in o:
            placed=False
            for k in range(max(0,len(ys)-60),len(ys)):
                if N-xs[k]>=pw[i] and hs[k]>=ph[i]:
                    pos[i]=(xs[k],ys[k]); xs[k]+=pw[i]; placed=True; break
            if not placed:
                if ytop+ph[i]>N: return None
                ys.append(ytop);hs.append(ph[i]);xs.append(pw[i]); pos[i]=(0,ytop); ytop+=ph[i]
        return pos
    lo,hi=.05,400.; best=None
    for _ in range(18):
        s=math.sqrt(lo*hi); p=attempt(s)
        if p is None: hi=s
        else: lo=s; best=(p,s)
        if hi/lo<1.01: break
    return best[0],rot,best[1]

class Model:
    def __init__(s,name,lod=0,light=1024,ground=True):
        s.name=name; s.lod=lod; s.light=light; s.nodes={}; s.lights=[]; s.ground=ground; s.extra={}; s.nobake=[]; s.gcol=(.07,.07,.075); s.occl=None; s.VL=None
        core.set_lod(lod)
    def add(s,p,node='body',pivot=(0,0,0),parent=None,rot=0.):
        n=s.nodes.setdefault(node,dict(parts=[],pivot=np.array(pivot,float),parent=parent,rot=rot)); n['parts']+= [p] if isinstance(p,Part) else list(p); return s
    def kit(s,items,gap=6.):
        x=0
        for k,p in items.items():
            p=p if isinstance(p,Part) else join(p); s.add(p.at(x=x),k,pivot=(x,0,0)); s.nodes[k]['kit']=True; x+=gap+np.ptp(p.V[:,0])
        return s
    # ---- lights
    def spot(s,pos,target,power,color=(1,.72,.45),angle=70,blend=.6,size=.15): s.lights.append(('SPOT',pos,target,power,color,angle,blend,size))
    def point(s,pos,power,color=(1,.72,.45),size=.1): s.lights.append(('POINT',pos,None,power,color,0,0,size))
    def area(s,pos,target,power,sx,sy,color=(1,.72,.45)): s.lights.append(('AREA',pos,target,power,color,sx,sy,0))
    def finalize(s):
        ps=[];s.nr=[];nf=0
        for k,n in s.nodes.items():
            p=join(n['parts']); n['parts']=None; ps.append(p); s.nr.append((k,nf,nf+len(p.F))); nf+=len(p.F)
        P=s.P=join(ps); s.nodeF=np.zeros(len(P.F),int)
        for i,(k,a,b) in enumerate(s.nr): s.nodeF[a:b]=i
        log(s.name,'lod',s.lod,'tris',P.tris,'verts',len(P.V),'charts',len(P.CW))
        # packing
        nc=len(P.CW); mx=np.zeros((nc,2)); np.maximum.at(mx,P.C,P.UV); wh=mx*P.CW[:,None]
        if s.light:
            N=s.light; pos,rot,sc=pack(np.maximum(wh,1e-4),N); s.texel=sc; log('packed',N,'texels/m',round(sc,2))
            uv=P.UV*P.CW[P.C][:,None]*sc; r=rot[P.C]; uv=np.where(r[:,None],uv[:,::-1],uv)
            pw=np.maximum(np.ceil(np.where(rot[:,None],wh[:,::-1],wh)*sc),1); own=np.where(rot[:,None],wh[:,::-1],wh)*sc
            f=uv/np.maximum(own[P.C],1e-9)     # 0..1 in chart
            base=pos[P.C]+2.
            s.UV1=(base+.5+f*pw[P.C])/N; s.UVb=(base+f*(pw[P.C]+1))/N
            s.rect=np.column_stack([pos+2,np.where(True,pw,pw)+1]).astype(int)
        else: s.UV1=s.UVb=None
        s._mesh()
    def _mesh(s):
        P=s.P; X=P.V; V=np.column_stack([X[:,0],-X[:,2],X[:,1]])
        n=(P.F>=0).sum(1); ls=np.concatenate([[0],np.cumsum(n)[:-1]]); lv=P.F[P.F>=0]
        # weld seams by position so smoothing crosses chart borders; leave coincident/degenerate faces alone
        _,wid=np.unique(np.round(X*2000).astype(np.int64),axis=0,return_inverse=True); wid=wid.ravel(); W=np.where(P.F>=0,wid[P.F],-1); sW=np.sort(W,1); dup=(np.diff(sW,axis=1)==0).any(1)&True
        _,iv,ct=np.unique(sW,axis=0,return_inverse=True,return_counts=True); dup|=ct[iv.ravel()]>1
        nw=wid.max()+1; first=np.zeros(nw,int); first[wid[::-1]]=np.arange(len(X))[::-1]; GF=np.where(dup[:,None],P.F+nw,W); GF=np.where(P.F>=0,GF,-1); V=np.concatenate([V[first],V]); glv=GF[P.F>=0]
        uu,inv=np.unique(glv,return_inverse=True); V=V[uu]; glv=inv.ravel()
        me=bpy.data.meshes.new(s.name); me.vertices.add(len(V)); me.vertices.foreach_set('co',V.astype(np.float32).ravel())
        me.loops.add(len(lv)); me.loops.foreach_set('vertex_index',glv.astype(np.int32)); me.polygons.add(len(P.F)); me.polygons.foreach_set('loop_start',ls.astype(np.int32)); 
        me.polygons.foreach_set('loop_total',n.astype(np.int32))
        used=np.unique(P.M); mp=np.zeros(used.max()+1,int); mp[used]=np.arange(len(used)); s.used=used
        for u in used: me.materials.append(s._bmat(mname(u)))
        me.polygons.foreach_set('material_index',mp[P.M].astype(np.int32)); me.polygons.foreach_set('use_smooth',np.ones(len(P.F),bool)); me.update(calc_edges=True)
        me.validate(clean_customdata=False)
        if len(me.polygons)!=len(P.F): log('WARN validate dropped',len(P.F)-len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(33))
        if s.light:
            l=me.uv_layers.new(name='LM'); l.data.foreach_set('uv',s.UVb[lv].astype(np.float32).ravel())
            i=me.uv_layers.new(name='T0'); i.data.foreach_set('uv',P.T0[lv].astype(np.float32).ravel()); me.uv_layers.active=l
        else: i=me.uv_layers.new(name='T0'); i.data.foreach_set('uv',P.T0[lv].astype(np.float32).ravel())
        s.lv=lv; s.me=me; s.ob=bpy.data.objects.new(s.name,me); bpy.context.scene.collection.objects.link(s.ob)
        cn=np.zeros(len(lv)*3,np.float32); me.corner_normals.foreach_get('vector',cn); cn=cn.reshape(-1,3); s.cn=np.column_stack([cn[:,0],cn[:,2],-cn[:,1]])
        cu=P.N[lv]; k=~np.isnan(cu[:,0])
        if k.any(): s.cn[k]=cu[k]; me.normals_split_custom_set(np.column_stack([s.cn[:,0],-s.cn[:,2],s.cn[:,1]]))
        me.calc_loop_triangles(); t=np.zeros(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('loops',t); s.lt=t.reshape(-1,3)
        tp=np.zeros(len(me.loop_triangles),np.int32); me.loop_triangles.foreach_get('polygon_index',tp); s.tp=tp
    def _bmat(s,name,bump=True):
        d=MATS[name]; m=bpy.data.materials.get(name)
        if m: return m
        m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; c=(*d['color'],1)
        b.inputs['Base Color'].default_value=c; b.inputs['Roughness'].default_value=d['rough']; b.inputs['Metallic'].default_value=d['metal']; b.inputs['Alpha'].default_value=d['alpha']
        if d['emit']: b.inputs['Emission Color'].default_value=(*d['emit'],1); b.inputs['Emission Strength'].default_value=d['strength']
        if d['tex']:
            t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(d['tex'],check_existing=True); u=nt.nodes.new('ShaderNodeUVMap'); u.uv_map='T0'; nt.links.new(u.outputs[0],t.inputs[0])
            nt.links.new(t.outputs[0],b.inputs['Emission Color' if d['emit'] else 'Base Color'])
        elif name.startswith('tri_') and bump:
            tc=nt.nodes.new('ShaderNodeNewGeometry'); n1=nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=1.3; n1.inputs['Detail'].default_value=8; nt.links.new(tc.outputs['Position'],n1.inputs['Vector'])
            mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; mx.inputs[6].default_value=c
            cr=nt.nodes.new('ShaderNodeMapRange'); cr.inputs[1].default_value=.3; cr.inputs[2].default_value=.7; cr.inputs[3].default_value=.72; cr.inputs[4].default_value=1.12; nt.links.new(n1.outputs[0],cr.inputs[0]); nt.links.new(cr.outputs[0],mx.inputs[7]); nt.links.new(mx.outputs[2],b.inputs['Base Color'])
        return m
    # ---- AO per corner
    def ao(s,rays=64,dist=7.,lo=.38,gamma=.8):
        P=s.P; F=np.where(P.F[:,3]>=0,P.F[:,3],P.F[:,2]); q=P.F[:,3]>=0
        alpha=np.array([MATS[mname(m)]['alpha']<1 for m in P.M])
        T_=np.concatenate([P.F[~alpha][:,:3],P.F[~alpha&q][:,[0,2,3]]]); V=P.V.astype(np.float32); X=[V[T_]]
        if s.ground: 
            g=600.; y=s.ground if not isinstance(s.ground,bool) else -.001
            X.append(np.array([[[-g,y,-g],[-g,y,g],[g,y,g]],[[-g,y,-g],[g,y,g],[g,y,-g]]],np.float32))
        if s.occl is not None: o=s.occl; X.append(o.V.astype(np.float32)[o.F[:,:3]]); X.append(o.V.astype(np.float32)[o.F[o.F[:,3]>=0][:,[0,2,3]]])
        sc=rtcs.EmbreeScene(); TriangleMesh(sc,np.concatenate(X).astype(np.float32))
        lv=s.lv; n=(P.F>=0).sum(1); cen=np.add.reduceat(V[lv],np.concatenate([[0],np.cumsum(n)[:-1]]))/n[:,None]; fc=np.repeat(cen,n,0)
        d=fc-V[lv]; L=np.linalg.norm(d,axis=1,keepdims=True); pt=V[lv]+d/np.maximum(L,1e-9)*np.minimum(.12,L*.25)+s.cn*.006
        rng=np.random.default_rng(1); acc=np.zeros(len(lv)); nn=s.cn/np.maximum(np.linalg.norm(s.cn,axis=1,keepdims=True),1e-9)
        for k in range(rays):
            u1=(k+rng.random(len(lv)))/rays; u2=rng.random(len(lv)); r=np.sqrt(u1); ph=2*np.pi*u2
            h=np.where(abs(nn[:,1:2])<.9,np.array([[0,1.,0]]),np.array([[1.,0,0]])); a=np.cross(h,nn); a/=np.linalg.norm(a,axis=1,keepdims=True); b=np.cross(nn,a)
            dr=a*(r*np.cos(ph))[:,None]+b*(r*np.sin(ph))[:,None]+nn*np.sqrt(np.maximum(1-u1,0))[:,None]
            D=sc.run(pt.astype(np.float32),dr.astype(np.float32),query='DISTANCE',dists=np.full(len(lv),dist,np.float32))
            D=np.where((D<0)|(D>dist),dist,D); acc+=np.clip(D/dist,0,1)**.6
        ao=acc/rays
        # average over corners sharing vertex+normal
        key=np.column_stack([lv,np.round(s.cn*20)]).astype(int); u,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel(); ao=(np.bincount(inv,ao)/np.bincount(inv))[inv]
        s.AO=np.clip(lo+(1-lo)*np.clip(ao*1.08,0,1)**gamma,0,1); s._sc=sc; log('ao mean',s.AO.mean().round(3))
    def vlight(s,lamps,ns=8,amb=.10,gain=1.,rng_=6.):
        """light of a stall's own lamps per vertex -> _LIGHT (linear, 0..1). lamps = [(node or None, pos, power, colour, radius)]"""
        P=s.P; V=P.V.astype(np.float32); lt=s.lt; al=np.array([MATS[mname(m)]['alpha']>=1 and MATS[mname(m)]['emit'] is None for m in P.M[s.tp]]); X=np.concatenate([V[s.lv[lt[al]]],np.array([[[-600,-.002,-600],[-600,-.002,600],[600,-.002,600]],[[-600,-.002,-600],[600,-.002,600],[600,-.002,-600]]],np.float32)]); sc=rtcs.EmbreeScene(); TriangleMesh(sc,X)
        n=(P.F>=0).sum(1); cen=np.add.reduceat(V[s.lv],np.concatenate([[0],np.cumsum(n)[:-1]]))/n[:,None]; fc=np.repeat(cen,n,0); d=fc-V[s.lv]; L=np.linalg.norm(d,axis=1,keepdims=True); nn=s.cn/np.maximum(np.linalg.norm(s.cn,axis=1,keepdims=True),1e-9); pt=V[s.lv]+d/np.maximum(L,1e-9)*np.minimum(.05,L*.25)+nn*.008
        out=np.zeros((len(pt),3)); rng=np.random.default_rng(5)
        for pos,pw,col,rad in lamps:
            l=np.array(pos)-pt; d2=(l*l).sum(1); q=np.where(d2<rng_**2)[0]
            if not len(q): continue
            v=np.zeros(len(q))
            for _ in range(ns):
                j=rng.normal(size=(len(q),3)); j=np.array(pos)+j/np.linalg.norm(j,axis=1,keepdims=True)*rad; dr=j-pt[q]; dl=np.linalg.norm(dr,axis=1); u=dr/dl[:,None]; c=np.clip((nn[q]*u).sum(1)*.85+.15,0,1); h=sc.run(pt[q].astype(np.float32),u.astype(np.float32),query='OCCLUDED',dists=(dl*.96).astype(np.float32)); v+=c*~h.astype(bool)
            f=pw*np.clip(1-d2[q]/rng_**2,0,1)**2/np.maximum(d2[q],.05); out[q]+=(f*(v/ns+amb*s.AO[q]))[:,None]*np.array(col)
        key=np.column_stack([s.lv,np.round(s.cn*20)]).astype(int); u,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel(); k=np.bincount(inv); out=np.stack([(np.bincount(inv,out[:,i])/k)[inv] for i in range(3)],1)*gain; s.VL=out/(1+np.maximum(out.max(1,keepdims=True)-.7,0)); s.VL=np.clip(s.VL,0,1); log('vertex light mean',s.VL.mean().round(3),'p99',np.percentile(s.VL,99).round(3))
    def check(s,n=600000):
        """shoot rays from outside at the model; faces first seen from behind are inside-out"""
        P=s.P; X=P.V[s.lv][s.lt]; f=np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]); A=np.linalg.norm(f,axis=1)/2; f/=np.maximum(2*A,1e-12)[:,None]; pm=P.M[s.tp]; al=np.array([MATS[mname(m)]['alpha']>=1 for m in range(pm.max()+1)])[pm]; ids=np.where(al)[0]; sc=rtcs.EmbreeScene(); TriangleMesh(sc,X[al].astype(np.float32)); rng=np.random.default_rng(0)
        pr=np.minimum(A[ids],np.percentile(A[ids],90)); i=rng.choice(ids,n,p=pr/pr.sum()); w=rng.dirichlet([1,1,1],n); t=(X[i]*w[:,:,None]).sum(1); lo,hi=P.bounds(); D=np.linalg.norm(hi-lo); th=rng.random(n)*2*np.pi; e=np.where(rng.random(n)<.6,np.radians(3),np.radians(5+60*rng.random(n))); d=np.column_stack([np.cos(e)*np.cos(th),np.sin(e),np.cos(e)*np.sin(th)])
        L=D*1.2; o=t+d*L; o[:,1]=np.maximum(o[:,1],.3); d=t-o; d/=np.linalg.norm(d,axis=1,keepdims=True); h=sc.run(o.astype(np.float32),d.astype(np.float32),query='INTERSECT'); k=h>=0; j=ids[h[k]]; bk=(f[j]*d[k]).sum(1)>1e-3; bc=np.bincount(j[bk],minlength=len(X)); fc=np.bincount(j[~bk],minlength=len(X)); bad=(bc>2*fc)&(bc>0); dbl=np.array([MATS[mname(m)]['double'] for m in range(pm.max()+1)])[pm]; bad&=~dbl
        log('back-face hits %.2f%%'%(100*bk.mean()))
        for m in np.unique(pm[bad]):
            q=np.where(bad&(pm==m))[0]; q=q[np.argsort(-A[q])]; log('  inside-out?',mname(m),len(q),'tris',round(A[q].sum(),2),'m2; e.g.',[X[z].mean(0).round(2).tolist() for z in q[:4]])
    # ---- scene
    def _scene(s,ground_col=None):
        sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.render.threads_mode='FIXED'; sc.render.threads=THREADS
        for o in list(sc.collection.objects):
            if o.type=='LIGHT' or o.name.startswith('_g'): bpy.data.objects.remove(o)
        from mathutils import Vector
        for k,pos,tg,pw,col,a,b,size in s.lights:
            l=bpy.data.lights.new('L',k); l.energy=pw; l.color=col
            if k!='AREA': l.shadow_soft_size=size
            if k=='SPOT': l.spot_size=math.radians(a); l.spot_blend=b
            if k=='AREA': l.shape='RECTANGLE'; l.size=a; l.size_y=b
            o=bpy.data.objects.new('L',l); o.location=(pos[0],-pos[2],pos[1]); sc.collection.objects.link(o)
            if tg is not None:
                d=Vector((tg[0],-tg[2],tg[1]))-o.location; o.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
        if s.ground:
            y=0 if isinstance(s.ground,bool) else s.ground
            me=bpy.data.meshes.new('_g'); g=600; me.from_pydata([(-g,-g,y-.002),(g,-g,y-.002),(g,g,y-.002),(-g,g,y-.002)],[],[(0,1,2,3)]); o=bpy.data.objects.new('_g',me); sc.collection.objects.link(o)
            m=bpy.data.materials.get('_g') or bpy.data.materials.new('_g'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*s.gcol,1); b.inputs['Roughness'].default_value=.35; me.materials.append(m)
        w=bpy.data.worlds.get('W') or bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; return sc,w
    def bake(s,scale=None,rays=(10,18),shadow=5):
        import bakelm; A=bakelm.bake(s,log,rays,shadow,s.gcol); lum=A.max(-1); q=np.where(lum>.8,.8+.8*(1-np.exp(-(lum-.8)/.8)),lum); A=A*(q/np.maximum(lum,1e-6))[...,None]; lum=q; sc_=scale or max(float(np.percentile(lum[lum>1e-4],99.3))*1.05,.05); s.lightScale=round(sc_,4)
        e=np.clip(A/sc_,0,1); e=np.where(e<=.0031308,12.92*e,1.055*e**(1/2.4)-.055)
        from PIL import Image
        Image.fromarray((e[::-1]*255+.5).astype(np.uint8)).save(f'{OUT}/{s.fn}.light.webp',quality=86,method=6)
        log('lightScale',s.lightScale,'mean',A.mean(),'webp KB',os.path.getsize(f'{OUT}/{s.fn}.light.webp')//1024)
    @property
    def fn(s): return s.name+('.lod1' if s.lod else '')
    # ---- preview
    def preview(s,shots,res=(960,600),samples=40,sky=.05,exposure=0.,fill=None,tag=''):
        sc,w=s._scene(); nt=w.node_tree; bg=nt.nodes['Background']; bg.inputs[0].default_value=(.10,.14,.26,1); bg.inputs[1].default_value=sky*10
        c=sc.cycles; c.samples=samples; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=4; c.use_adaptive_sampling=True; c.adaptive_threshold=.03; c.sample_clamp_indirect=3
        sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=exposure; sc.render.resolution_x,sc.render.resolution_y=res; sc.render.image_settings.file_format='PNG'
        cam=bpy.data.objects.get('_gcam') or bpy.data.objects.new('_gcam',bpy.data.cameras.new('_gcam')); 
        if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
        sc.camera=cam; cam.data.clip_end=3000; from mathutils import Vector; out=[]
        for i,(p,t,fov) in enumerate(shots):
            cam.location=(p[0],-p[2],p[1]); cam.rotation_euler=(Vector((t[0],-t[2],t[1]))-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.angle=math.radians(fov)
            f=f'{TMP}/{s.fn}{tag}_{i}.png'; sc.render.filepath=f; bpy.ops.render.render(write_still=True); out.append(f)
        log('preview',out); return out
    # ---- write
    def write(s,dest=None,budget=None):
        P=s.P; lt=s.lt; pm=P.M[s.tp]; pn=s.nodeF[s.tp]; J=dict(asset=dict(version='2.0',generator='christmas-in-london landmarks'),scene=0,scenes=[dict(nodes=[])],nodes=[],meshes=[],materials=[],accessors=[],bufferViews=[],buffers=[]); B=bytearray(); ext=set()
        texs={}; names=[mname(i) for i in range(len(MATS))]; base=np.array([names.index(MATS[n]['vc']) if MATS[n]['vc'] else i for i,n in enumerate(names)]); tint=np.array([MATS[n]['color'] if MATS[n]['vc'] else (1,1,1) for n in names],float); pb=base[pm]
        def bv(b,tg=None):
            while len(B)%4: B.append(0)
            o=len(B); B.extend(b); d=dict(buffer=0,byteOffset=o,byteLength=len(b)); 
            if tg: d['target']=tg
            J['bufferViews'].append(d); return len(J['bufferViews'])-1
        def acc(a,typ,ct,norm=False,mm=False,tg=34962):
            d=dict(bufferView=bv(a.tobytes(),tg),componentType=ct,count=len(a),type=typ)
            if norm: d['normalized']=True
            if mm: d['min']=a.min(0).tolist() if a.ndim>1 else [int(a.min())]; d['max']=a.max(0).tolist() if a.ndim>1 else [int(a.max())]
            J['accessors'].append(d); return len(J['accessors'])-1
        mi={}
        def gm(i):
            if i in mi: return mi[i]
            n=mname(i); d=MATS[n]; m=dict(name=n,pbrMetallicRoughness=dict(baseColorFactor=[*map(float,d['color']),float(d['alpha'])],metallicFactor=float(d['metal']),roughnessFactor=float(d['rough'])))
            if d['emit']:
                m['emissiveFactor']=[float(min(1,x)) for x in d['emit']]
                if d['strength']!=1: m['extensions']=dict(KHR_materials_emissive_strength=dict(emissiveStrength=float(d['strength']))); ext.add('KHR_materials_emissive_strength')
            if d['alpha']<1: m['alphaMode']='BLEND'
            if d['double']: m['doubleSided']=True
            if d['tex']:
                if d['tex'] not in texs:
                    b=open(d['tex'],'rb').read(); J.setdefault('images',[]).append(dict(bufferView=bv(b),mimeType='image/png')); J.setdefault('samplers',[dict(magFilter=9729,minFilter=9987)]); J.setdefault('textures',[]).append(dict(source=len(J['images'])-1,sampler=0)); texs[d['tex']]=len(J['textures'])-1
                t=dict(index=texs[d['tex']])
                if d['emit']: m['emissiveTexture']=t; m['pbrMetallicRoughness']['baseColorFactor']=[.02,.02,.02,1.]
                else: m['pbrMetallicRoughness']['baseColorTexture']=t
            J['materials'].append(m); mi[i]=len(J['materials'])-1; return mi[i]
        T0=P.T0[s.lv]; ids={}
        for ni,(k,_,_) in enumerate(s.nr):
            n=s.nodes[k]; prims=[]
            Rm=R(-n['rot'])[:3,:3]
            for m in np.unique(pb[pn==ni]):
                sel=(pn==ni)&(pb==m); t=lt[sel].ravel(); v=(P.V[s.lv[t]]-n['pivot'])@Rm.T; nn=s.cn[t]@Rm.T; cols=[v.astype(np.float32),nn.astype(np.float32),(s.AO[t][:,None]*np.repeat(tint[pm[sel]],3,axis=0)).astype(np.float32)]
                if s.light: cols.append(s.UV1[s.lv[t]].astype(np.float32))
                if s.VL is not None: cols.append(s.VL[t].astype(np.float32))
                hasT=MATS[mname(m)]['tex'] is not None
                if hasT: cols.append(T0[t].astype(np.float32))
                A=np.column_stack(cols); key=np.round(A*np.array([2e4]*3+[200]*3+[255]*3+[1e5]*(2 if s.light else 0)+[200]*(3 if s.VL is not None else 0)+[1e5]*(2 if hasT else 0))).astype(np.int64); _,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); U=A[ix]
                at=dict(POSITION=acc(U[:,:3].astype(np.float32),'VEC3',5126,mm=True),NORMAL=acc((U[:,3:6]/np.maximum(np.linalg.norm(U[:,3:6],axis=1,keepdims=True),1e-9)).astype(np.float32),'VEC3',5126))
                c=np.clip(U[:,6:9]*255+.5,0,255).astype(np.uint8); at['COLOR_0']=acc(np.column_stack([c,np.full(len(c),255,np.uint8)]),'VEC4',5121,norm=True)
                j=9
                if s.light: uv=U[:,j:j+2].copy(); uv[:,1]=1-uv[:,1]; at['TEXCOORD_1']=acc(uv.astype(np.float32),'VEC2',5126); j+=2
                if s.VL is not None: at['_LIGHT']=acc(U[:,j:j+3].astype(np.float32),'VEC3',5126); j+=3
                if hasT: uv=U[:,j:j+2].copy(); uv[:,1]=1-uv[:,1]; at['TEXCOORD_0']=acc(uv.astype(np.float32),'VEC2',5126)
                prims.append(dict(attributes=at,indices=acc(inv.astype(np.uint32),'SCALAR',5125,tg=34963),material=gm(int(m))))
            node=dict(name=k); par=n['parent']; pp=n['pivot']-(s.nodes[par]['pivot'] if par else 0)
            if np.abs(pp).max()>1e-9 and not n.get('kit'): node['translation']=[float(x) for x in pp]
            if n['rot']: a=math.radians(n['rot'])/2; node['rotation']=[0,math.sin(a),0,math.cos(a)]
            J['nodes'].append(node); me_=len(J['nodes'])-1; ids[k]=me_
            if prims:
                J['meshes'].append(dict(name=k,primitives=prims)); J['nodes'].append(dict(name=k+'_mesh',mesh=len(J['meshes'])-1)); node['children']=[len(J['nodes'])-1]
            if par: J['nodes'][ids[par]].setdefault('children',[]).append(me_)
            else: J['scenes'][0]['nodes'].append(me_)
        while len(B)%4: B.append(0)
        J['buffers']=[dict(byteLength=len(B))]
        if ext: J['extensionsUsed']=sorted(ext)
        j=json.dumps(J,separators=(',',':')).encode(); j+=b' '*((4-len(j)%4)%4)
        raw=f'{TMP}/{s.fn}.raw.glb'
        with open(raw,'wb') as f: f.write(struct.pack('<III',0x46546C67,2,28+len(j)+len(B))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(B),0x004E4942)+bytes(B))
        out=dest or f'{OUT}/{s.fn}.glb'; r=subprocess.run(['node',os.path.join(os.path.dirname(__file__),'pack.mjs'),raw,out],capture_output=True,text=True,env={**os.environ,'LM_SCRATCH':SCR,**(dict(LM_BUDGET=json.dumps(budget)) if budget else {})})
        if r.returncode: print(r.stdout,r.stderr); raise SystemExit('pack failed')
        cut=json.loads(r.stdout.split('simplified ',1)[1].splitlines()[0]) if 'simplified ' in r.stdout else {}      # {mesh: [before, after]}
        s.info=dict(tris=int(len(lt)-sum(x-y for x,y in cut.values())),kb=os.path.getsize(out)//1024); log('wrote',out,s.info,r.stdout.strip())
    def meta(s,**kw):
        """merge into landmarks.json"""
        import fcntl
        f=OUT+'/landmarks.json'; 
        with open(TMP+'/lock','w') as lk:
            fcntl.flock(lk,fcntl.LOCK_EX); J=json.load(open(f)) if os.path.exists(f) else {}
            e=J.setdefault(s.name,{}); 
            if s.lod==0:
                e.update(file=s.name+'.glb',tris=s.info['tris'],kb=s.info['kb']); b=s.P.bounds(); e['bounds']=dict(min=b[0].round(2).tolist(),max=b[1].round(2).tolist())
                if s.light: e.update(lightMap=s.name+'.light.webp',lightScale=s.lightScale,lightMapIntensity=round(s.lightScale*math.pi,4))
            else:
                e.update(lod1=s.fn+'.glb',lod1Tris=s.info['tris'],lod1Kb=s.info['kb'])
                if s.light: e.update(lod1LightMap=s.fn+'.light.webp',lod1LightScale=s.lightScale,lod1LightMapIntensity=round(s.lightScale*math.pi,4))
            e.update(kw); json.dump(J,open(f,'w'),indent=1)
            if s.light: json.dump(dict(lightScale=s.lightScale,lightMapIntensity=round(s.lightScale*math.pi,4)),open(f'{OUT}/{s.fn}.json','w'))
def reset():
    import text; text.reset_fonts()
    bpy.ops.wm.read_factory_settings(use_empty=True)
class _K(dict):
    """colour temperature -> linear RGB, interpolated between the listed values"""
    def __missing__(s,k):
        q=sorted(x for x in s if isinstance(x,(int,float))); return tuple(float(np.interp(k,q,[s[x][i] for x in q])) for i in range(3))
    def get(s,k,d=None): return s[k] if isinstance(k,(int,float,str)) else d
K=_K({2200:(1,.50,.18),2700:(1,.62,.32),3000:(1,.69,.42),3500:(1,.77,.55),4000:(1,.84,.68),5500:(1,.95,.90),7000:(.82,.90,1),8500:(.68,.82,1),10000:(.58,.76,1),'blue':(.25,.45,1)})
def _flood(s,pos,target,level,k=3000,angle=60,blend=.8,size=.25):
    """spot whose radiance/albedo at the target (normal incidence) equals level"""
    level*=.8; d2=sum((a-b)**2 for a,b in zip(pos,target)); s.spot(pos,target,level*4*math.pi**2*d2,K.get(k,k),angle,blend,size)
Model.flood=_flood
def view(glbs,shots,out,**kw):
    c=dict(models=glbs,shots=shots,**kw); 
    for _ in range(3):
        r=subprocess.run(['node',os.path.join(ROOT,'tools/landmarks/test/view.mjs'),out,json.dumps(c)],capture_output=True,text=True,timeout=400)
        if r.returncode==0: break
    print(r.stdout[-3000:],r.stderr[-1500:],flush=True)
def run(name,build,shots,world=None,yaw=0.,meta=None,light=(1024,512),rays=(10,18),ground=True,occl=None,scale=None,vk=None,lods=True,far=None,near=None):
    """python3 x.py [fast|fast1|all|0|1|cyc] ; build(model) fills it"""
    mode=os.environ.get('LM_MODE') or (sys.argv[1] if len(sys.argv)>1 else 'fast'); vk=dict(vk or {}); mk={k:vk.pop(k) for k in ('row','only','spin') if k in vk}; res=[]
    if mode in('fast','fast1','cyc'):
        reset(); m=Model(name,int(mode=='fast1'),0,ground); m.occl=occl; build(m); m.finalize()
        if mode=='cyc': m.preview(shots); return [m]
        m.check(); m.ao(rays=20); m.write(dest=f'{TMP}/{m.fn}.fast.glb'); view([dict(glb=f'{TMP}/{m.fn}.fast.glb',**mk)],shots,f'{TMP}/{name}_f.png',day=1,floorY=ground if not isinstance(ground,bool) else 0,**vk); return [m]
    for L in ((0,1) if mode=='all' and lods else (1,) if mode=='1' else (0,)):
        reset(); m=Model(name,L,light[L],ground); m.occl=occl; build(m); m.finalize(); m.ao()
        if m.light: m.bake(scale=scale,rays=rays)
        m.write(budget=far if L else near); m.meta(**({**(dict(position=[round(float(x),3) for x in world],yaw=round(math.radians(yaw),5)) if world else {}),**(meta or {})})); res.append(m)
        view([dict(glb=f'{OUT}/{m.fn}.glb',**mk,**(dict(light=f'{OUT}/{m.fn}.light.webp',k=m.lightScale*math.pi) if m.light else {}))],shots if L==0 else shots[:1],f'{TMP}/{m.fn}_v.png',floorY=ground if not isinstance(ground,bool) else 0,**vk)
    return res
