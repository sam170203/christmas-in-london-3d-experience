// node view.mjs out.png '{"glb":"/abs.glb","light":"/abs.webp","k":1.2,"shots":[[[px,py,pz],[tx,ty,tz],fov]],"day":0,"w":960,"h":600}'
// Loads a GLB in three r187 (headless Chromium, SwiftShader), applies the UV1 lightmap, prints a structural report and writes one PNG per shot.
import { createRequire } from 'module'; import http from 'http'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const require = createRequire(process.env.LM_NODE_MODULES ?? '/opt/node22/lib/node_modules/'); const { chromium } = require('playwright');
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..'); const out = process.argv[2]; const cfg = JSON.parse(process.argv[3]);
const srv = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]); if (u === '/') { r.setHeader('content-type', 'text/html'); return r.end(html); }
  const f = u.startsWith('/abs/') ? u.slice(4) : root + u; if (!fs.existsSync(f)) { r.statusCode = 404; return r.end(); }
  r.setHeader('content-type', f.endsWith('.js') ? 'text/javascript' : f.endsWith('.webp') ? 'image/webp' : f.endsWith('.png') ? 'image/png' : 'application/octet-stream'); fs.createReadStream(f).pipe(r);
});
const html = `<body style="margin:0"><script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js","three/addons/":"/node_modules/three/examples/jsm/"}}</script><script type="module">
import * as T from 'three'; import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'; import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
window.go=async(c)=>{ const R=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true}); R.setSize(c.w||960,c.h||600); document.body.appendChild(R.domElement); R.toneMapping=T.AgXToneMapping; R.toneMappingExposure=c.exp||1.1;
 const S=new T.Scene(); const day=c.day??0; S.background=new T.Color(day?0x8fa3bd:0x141c30); if(!day&&c.fog!==0) S.fog=new T.FogExp2(0x1a2238,c.fog||.0015);
 const pm=new T.PMREMGenerator(R); S.environment=pm.fromScene(new RoomEnvironment(),.04).texture; S.environmentIntensity=day?.5:.06;
 const sun=new T.DirectionalLight(day?0xfff0dd:0x8095c0,day?2.6:.25); const D=c.sun||[.6,.9,.8]; S.add(new T.HemisphereLight(day?0xc8d8f0:0x35456a,day?0x605850:0x3a2c20,day?.7:.5)); S.add(sun);
 const L=new GLTFLoader().setMeshoptDecoder(MeshoptDecoder); const rep=[];
 for(const m of (c.models||[c])){ const g=await L.loadAsync('/abs'+m.glb); let lm=null; if(m.light){ lm=await new T.TextureLoader().loadAsync('/abs'+m.light); lm.flipY=false; lm.channel=1; lm.colorSpace=T.SRGBColorSpace; lm.generateMipmaps=false; lm.minFilter=T.LinearFilter; }
  let tris=0,calls=0; const mats=new Set(), names=[]; g.scene.updateMatrixWorld(true); g.scene.traverse(o=>{ if(o.name&&!o.name.endsWith('_mesh')&&!/_mesh_\\d+$/.test(o.name)) names.push(o.name); if(o.isMesh){ calls++; const q=o.geometry; tris+=q.index.count/3; mats.add(o.material.name); o.castShadow=o.receiveShadow=true;
    if(o.geometry.attributes._light&&!o.material.userData.v){ o.material.userData.v=1; o.material.onBeforeCompile=(h)=>{ h.vertexShader=h.vertexShader.replace('#include <common>','#include <common>\\nattribute vec3 _light; varying vec3 vCab;').replace('#include <begin_vertex>','#include <begin_vertex>\\nvCab=_light;'); h.fragmentShader=h.fragmentShader.replace('#include <common>','#include <common>\\nvarying vec3 vCab;').replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\\ntotalEmissiveRadiance+=diffuseColor.rgb*vCab*float('+(c.vk||1.4)+');'); }; }
    if(lm&&!o.material.userData.d){ if(!q.attributes.uv1) rep.push('NO uv1 '+o.name); o.material.userData.d=1; o.material.lightMap=lm; o.material.lightMapIntensity=m.k; o.material.needsUpdate=true; } } });
  if(m.pos) g.scene.position.set(...m.pos); if(m.yaw) g.scene.rotation.y=m.yaw; if(m.spin) for(const [n,a,v] of m.spin) g.scene.getObjectByName(n).rotation[a]=v;
  if(m.only) g.scene.children.forEach(o=>{ if(!m.only.includes(o.name)) o.visible=false; });
  if(m.row){ let x=new T.Box3().setFromObject(g.scene.children[0]).min.x; for(const o of g.scene.children){ const b=new T.Box3().setFromObject(o); o.position.x+=x-b.min.x; o.position.z-= m.rz?0:0; x+=b.max.x-b.min.x+m.row; } }
  S.add(g.scene); const b=new T.Box3().setFromObject(g.scene); rep.push({glb:m.glb.split('/').pop(),tris,calls,mats:[...mats],names:names.slice(0,60),min:b.min.toArray().map(v=>+v.toFixed(2)),max:b.max.toArray().map(v=>+v.toFixed(2)),lm:lm&&lm.channel}); }
 const bb=new T.Box3().setFromObject(S), ctr=bb.getCenter(new T.Vector3()), rad=bb.getSize(new T.Vector3()).length()/2; 
 if(day){ R.shadowMap.enabled=true; sun.castShadow=true; const rr=c.shr||rad; sun.shadow.mapSize.set(2048,2048); Object.assign(sun.shadow.camera,{left:-rr,right:rr,top:rr,bottom:-rr,near:.1,far:rad*6}); sun.shadow.bias=-.0006; sun.shadow.normalBias=.03; }
 sun.position.copy(ctr).add(new T.Vector3(...D).normalize().multiplyScalar(rad*2.5)); sun.target.position.copy(ctr); S.add(sun.target);
 if(c.floor!==0){ const f=new T.Mesh(new T.PlaneGeometry(4000,4000),new T.MeshStandardMaterial({color:day?0x55565a:0x191a1e,roughness:.45})); f.rotation.x=-Math.PI/2; f.position.y=(c.floorY??0)-.01; f.receiveShadow=true; S.add(f); }
 window.shot=(p,t,f)=>{ const C=new T.PerspectiveCamera(f*(c.h||600)/(c.w||960)*.98,(c.w||960)/(c.h||600),.1,6000); C.position.set(...p); C.lookAt(...t); R.render(S,C); return R.domElement.toDataURL('image/png'); };
 return rep; }; window.ready=1;
</script>`;
await new Promise(r => srv.listen(0, r)); const port = srv.address().port;
const b = await chromium.launch({ args: ['--disable-dev-shm-usage','--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: cfg.w || 960, height: cfg.h || 600 } }); const errs = [];
p.on('console', m => { if (['error', 'warning'].includes(m.type()) && !/GPU stall|GL Driver/.test(m.text())) errs.push(m.text().slice(0, 300)); }); p.on('pageerror', e => errs.push(String(e).slice(0, 400)));
await p.goto(`http://localhost:${port}/`); await p.waitForFunction('window.ready', null, { timeout: 60000 });
const rep = await p.evaluate(c => window.go(c), cfg); if (cfg.report !== 0) console.log(JSON.stringify(rep));
let i = 0; for (const s of cfg.shots) { const d = await p.evaluate(a => window.shot(...a), s); fs.writeFileSync(cfg.shots.length > 1 ? out.replace('.png', `_${i}.png`) : out, Buffer.from(d.split(',')[1], 'base64')); i++; }
if (errs.length) console.log('ERRORS', [...new Set(errs)].slice(0, 8)); await b.close(); srv.close();
