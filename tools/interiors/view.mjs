// See the packed strips through relief.glsl at 0, 30 and 60 degrees.
// node view.mjs MODULES_DIR windows|rooms 0,3,7 out.png [simple]      MODULES_DIR has playwright. `simple` = red channel only.
import { createRequire } from 'node:module'
import { readFileSync } from 'node:fs'
const [, , mods, kind, list, out, simple] = process.argv, here = new URL('.', import.meta.url), pw = createRequire(mods + '/x.js')('playwright')
const dir = new URL(`../../public/textures/windows/`, here), J = JSON.parse(readFileSync(new URL(kind + '.json', dir)))
const rows = list.split(',').map(Number), CW = 520, CH = kind === 'rooms' ? 640 : 470
const uri = f => 'data:image/webp;base64,' + readFileSync(new URL(f, dir)).toString('base64')
const v = (a) => a.map(x => x.toFixed(4)).join(',')
const page = `<body style="margin:0"><canvas id=c width=${CW * 3} height=${CH * rows.length}></canvas><script>
const F=${JSON.stringify(readFileSync(new URL('relief.glsl', here), 'utf8'))},J=${JSON.stringify(J)},U=${JSON.stringify(J.files.map(f => ({ ...f, colour: uri(f.colour), depth: uri(f.depth), backdrop: uri(f.backdrop) })))};
(async()=>{const gl=c.getContext('webgl2',{preserveDrawingBuffer:true,antialias:false});
const arr=async(k,[w,h],srgb,unit)=>{const t=gl.createTexture();gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D_ARRAY,t);
 const lv=srgb?Math.floor(Math.log2(Math.max(w,h)))+1:1;gl.texStorage3D(gl.TEXTURE_2D_ARRAY,lv,srgb?gl.SRGB8_ALPHA8:gl.RGBA8,w,h,J.layers);
 for(const f of U){const b=await createImageBitmap(await(await fetch(f[k])).blob(),{colorSpaceConversion:'none',premultiplyAlpha:'none'});
  for(let i=0;i<f.count;i++){const m=await createImageBitmap(b,0,i*h,w,h,{colorSpaceConversion:'none',premultiplyAlpha:'none'});gl.texSubImage3D(gl.TEXTURE_2D_ARRAY,0,0,0,f.first+i,w,h,1,gl.RGBA,gl.UNSIGNED_BYTE,m)}}
 const P=(a,b)=>gl.texParameteri(gl.TEXTURE_2D_ARRAY,a,b);P(gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);P(gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
 if(srgb){gl.generateMipmap(gl.TEXTURE_2D_ARRAY);P(gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR)}else{P(gl.TEXTURE_MIN_FILTER,gl.NEAREST);P(gl.TEXTURE_MAG_FILTER,gl.NEAREST)}};
await arr('colour',J.layer,1,0);await arr('depth',J.layer,0,1);await arr('backdrop',J.backdropLayer,1,2);
const vs='#version 300 es\\nvoid main(){vec2 p=vec2(gl_VertexID&1,gl_VertexID>>1)*4.-1.;gl_Position=vec4(p,0,1);}';
const fs='#version 300 es\\nprecision highp float;precision highp sampler2DArray;\\n#define RELIEF_ARRAY\\n'+F+\`
uniform sampler2DArray cm,dm,bm;uniform vec4 vp;uniform vec3 ro;uniform float yaw,layer,gain;out vec4 o;
void main(){vec2 q=(gl_FragCoord.xy-vp.xy-.5*vp.zw)/vp.w;vec3 rd=normalize(vec3(q,-1.15));float cy=cos(yaw),sy=sin(yaw);rd=vec3(cy*rd.x+sy*rd.z,rd.y,-sy*rd.x+cy*rd.z);
vec2 sz=vec2(${v(J.size)});vec3 p=ro+rd*(-ro.z/rd.z);vec2 uv=vec2(p.x/sz.x+.5,(p.y-.35)/sz.y),g=clamp(uv,0.,1.);reliefLayer=layer;float h;
float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));vec3 w;
${simple ? `{vec2 s=rd.xy/max(-rd.z,.17)/sz*${J.depth.toFixed(2)};float a=0.,b=1.;for(int i=1;i<=24;i++){b=float(i)/24.;vec2 r=clamp(g+s*b,0.,1.);if(b>=textureLod(dm,vec3(r.x,1.-r.y,layer),0.).r)break;a=b;}for(int i=0;i<5;i++){float m=.5*(a+b);vec2 r=clamp(g+s*m,0.,1.);if(m>=textureLod(dm,vec3(r.x,1.-r.y,layer),0.).r)b=m;else a=m;}vec2 r=clamp(g+s*b,0.,1.);w=textureLod(cm,vec3(r.x,1.-r.y,layer),0.).rgb;}`
    : `w=reliefWindow(cm,bm,dm,g,rd,sz,vec4(${v(J.box)}),${J.drop.toFixed(3)},j,h);`}
if(uv!=g)w=vec3(.012);w*=gain;w=w*(2.51*w+.03)/(w*(2.43*w+.59)+.14);o=vec4(pow(clamp(w,0.,1.),vec3(1./2.2)),1);}\`;
const sh=(t,s)=>{const x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))console.log(gl.getShaderInfoLog(x));return x};
const P=gl.createProgram();gl.attachShader(P,sh(gl.VERTEX_SHADER,vs));gl.attachShader(P,sh(gl.FRAGMENT_SHADER,fs));gl.linkProgram(P);gl.useProgram(P);const L=n=>gl.getUniformLocation(P,n);
gl.uniform1i(L('cm'),0);gl.uniform1i(L('dm'),1);gl.uniform1i(L('bm'),2);const R=J.size[1]*1.38,my=.35+J.size[1]/2;
${JSON.stringify(rows)}.forEach((l,r)=>[0,30,60].forEach((a,i)=>{const t=a*Math.PI/180,vp=[i*${CW},(${rows.length - 1}-r)*${CH},${CW},${CH}];gl.viewport(...vp);gl.uniform4f(L('vp'),...vp);
gl.uniform1f(L('layer'),l);gl.uniform1f(L('gain'),J.items[l].gain);gl.uniform1f(L('yaw'),t);gl.uniform3f(L('ro'),Math.sin(t)*R,my,Math.cos(t)*R);gl.drawArrays(gl.TRIANGLES,0,3)}));
document.title='ok'})()</script>`
const b = await pw.chromium.launch({ executablePath: process.env.CHROMIUM || undefined, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] })
const pg = await b.newPage({ viewport: { width: CW * 3, height: CH * rows.length } })
pg.on('console', m => m.text().includes('GPU stall') || console.log(m.text())); pg.on('pageerror', e => console.log('ERR', e.message))
await pg.setContent(page); await pg.waitForFunction(() => document.title === 'ok', null, { timeout: 100000 }); await pg.screenshot({ path: out }); await b.close()
