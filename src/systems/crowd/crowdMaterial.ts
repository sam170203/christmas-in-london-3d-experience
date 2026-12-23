/** Skinning from the bone texture plus the people surface, injected into stock three.js materials so every pass agrees. */
import * as THREE from 'three'
import type { CrowdPack } from './CrowdPack'

const VERT_PARS = /* glsl */ `
attribute vec4 cIndex; attribute vec4 cWeight; attribute vec4 cAux; attribute vec4 cCol;
attribute vec4 cPos;    // xyz, yaw
attribute vec4 cAnim;   // row a, row b, blend, scale
attribute vec4 cTint;   // packed rgb: coat, scarf, trousers, hair
attribute vec4 cMisc;   // packed skin rgb, first bone column, bone shift (props), -
uniform highp sampler2D uCBones; uniform vec2 uCInv;
varying vec2 vCUv; varying vec4 vCTint; flat varying vec4 vCMat;
vec3 cUnpack(float c){ vec3 r=vec3(floor(c/65536.0),mod(floor(c/256.0),256.0),mod(c,256.0))/255.0; return r*r; }
void cRows(float col, float row, float w, inout vec4 a, inout vec4 b, inout vec4 c){ float x=(col+0.5)*uCInv.x, y=(row+0.5)*uCInv.y; a+=w*textureLod(uCBones,vec2(x,y),0.0); b+=w*textureLod(uCBones,vec2(x+uCInv.x,y),0.0); c+=w*textureLod(uCBones,vec2(x+2.0*uCInv.x,y),0.0); }
vec4 cM0, cM1, cM2;
void crowdSkin(){
  cM0=cM1=cM2=vec4(0.0); float k=cAnim.z;
  for(int i=0;i<4;i++){ float w=cWeight[i]; if(w<=0.0) continue; float col=cMisc.y+(cIndex[i]+cMisc.z)*3.0; if(k<0.999) cRows(col,cAnim.x,w*(1.0-k),cM0,cM1,cM2); if(k>0.001) cRows(col,cAnim.y,w*k,cM0,cM1,cM2); }
  float s=sin(cPos.w)*cAnim.w, c=cos(cPos.w)*cAnim.w; vec4 x=cM0*c+cM2*s, z=cM2*c-cM0*s; cM0=x; cM1*=cAnim.w; cM2=z;
}
vec3 crowdPosition(vec3 p){ vec4 q=vec4(p,1.0); return vec3(dot(cM0,q),dot(cM1,q),dot(cM2,q))+cPos.xyz; }
vec3 crowdNormal(vec3 n){ return normalize(vec3(dot(cM0.xyz,n),dot(cM1.xyz,n),dot(cM2.xyz,n))); }
void crowdVaryings(){
  float slot=mod(cAux.y,16.0), flags=floor(cAux.y/16.0); vec3 t=slot<0.5?vec3(1.0):slot<1.5?cUnpack(cTint.x):slot<2.5?cUnpack(cTint.y):slot<3.5?cUnpack(cTint.z):slot<4.5?cUnpack(cTint.w):cUnpack(cMisc.x);
  vCUv=uv; vCTint=vec4(t*cCol.rgb*cCol.rgb,cCol.a); vCMat=vec4(cAux.z,cAux.w,flags,cAux.x/255.0);
}`
const FRAG_PARS = /* glsl */ `
varying vec2 vCUv; varying vec4 vCTint; flat varying vec4 vCMat;
uniform sampler2D uCMain; uniform sampler2D uCColor; uniform highp sampler2DArray uCDetail; uniform vec4 uCSize; uniform vec4 uCLayer[14];
float cBit(float f, float b){ return step(0.5,mod(floor(f/b),2.0)); }
void crowdCut(float a){ if(cBit(vCMat.z,4.0)>0.5){ vec2 p=vCUv*uCSize.xy; float l=0.5*log2(max(max(dot(dFdx(p),dFdx(p)),dot(dFdy(p),dFdy(p))),1.0)); if(a*(1.0+0.22*l)<0.47) discard; } }`
const FRAG_PARS_LIT = /* glsl */ `
mat3 cFrame(vec3 p, vec3 N, vec2 uv){ vec3 q0=dFdx(p), q1=dFdy(p); vec2 a=dFdx(uv), b=dFdy(uv); vec3 q1p=cross(q1,N), q0p=cross(N,q0), T=q1p*a.x+q0p*b.x, B=q1p*a.y+q0p*b.y; float d=max(dot(T,T),dot(B,B)), s=d==0.0?0.0:inversesqrt(d); return mat3(T*s,B*s,N); }
vec4 cTex, cDet; vec4 cLay;`

const vertex = (sh: THREE.WebGLProgramParametersWithUniforms, lit: boolean) => {
  let v = sh.vertexShader.replace('#include <common>', '#include <common>\n' + VERT_PARS)
  if (v.includes('#include <beginnormal_vertex>') && lit) v = v.replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\ncrowdSkin(); crowdVaryings(); objectNormal=crowdNormal(normal.xyz);').replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed=crowdPosition(position);')
  else v = v.replace('#include <begin_vertex>', '#include <begin_vertex>\ncrowdSkin(); crowdVaryings(); transformed=crowdPosition(position);')
  sh.vertexShader = v
}

export interface CrowdMaterials { surface: THREE.MeshStandardMaterial; depth: THREE.MeshDepthMaterial; distance: THREE.MeshDistanceMaterial; dispose(): void }
/** One material for every person and prop. `patch` runs after ours, on top of the standard chunk names. */
export function crowdMaterials(pack: CrowdPack, patch?: (m: THREE.MeshStandardMaterial) => void): CrowdMaterials {
  const t = pack.textures, b = t.bones.image as { width: number; height: number }, m = t.main.image as { width: number; height: number }, c = t.color.image as { width: number; height: number }
  const layer = pack.layers.map((l) => new THREE.Vector4(l.roughness, l.metalness, l.emissive, 0)); while (layer.length < 14) layer.push(new THREE.Vector4(0.8, 0, 0, 0))
  const uniforms = { uCBones: { value: t.bones }, uCInv: { value: new THREE.Vector2(1 / b.width, 1 / b.height) }, uCMain: { value: t.main }, uCColor: { value: t.color }, uCDetail: { value: t.detail }, uCSize: { value: new THREE.Vector4(m.width, m.height, m.height / c.height, m.height / m.width) }, uCLayer: { value: layer } }
  const surface = new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, roughness: 1, metalness: 0 }); surface.name = 'crowd'
  surface.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, uniforms); vertex(sh, true)
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\n' + FRAG_PARS + FRAG_PARS_LIT)
      .replace('#include <map_fragment>', /* glsl */ `#include <map_fragment>
        cTex=texture2D(uCMain,vCUv); crowdCut(cTex.a); int cL=int(vCMat.x+0.5); cLay=uCLayer[cL]; cDet=texture(uCDetail,vec3(vCUv*vec2(1.0,uCSize.w)*vCMat.y,float(cL)));
        { vec3 k=vCTint.rgb*cTex.b*cTex.b*(cDet.b*2.0); if(cBit(vCMat.z,1.0)>0.5) k*=texture2D(uCColor,vec2(vCUv.x,vCUv.y*uCSize.z)).rgb; if(!gl_FrontFacing&&cBit(vCMat.z,2.0)<0.5) k*=0.45; diffuseColor.rgb*=k; }`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=clamp(cLay.x+(cDet.a-0.5)*0.35,0.05,1.0);')
      .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nmetalnessFactor=cLay.y;')
      .replace('#include <normal_fragment_maps>', /* glsl */ `#include <normal_fragment_maps>
        { vec3 N=normalize(vNormal); bool card=cBit(vCMat.z,2.0)>0.5; if(!gl_FrontFacing&&!card) N=-N; vec2 k=(cTex.rg*2.0-1.0)+(cDet.rg*2.0-1.0); vec3 q=vec3(k,sqrt(clamp(1.0-dot(k,k),0.05,1.0))); normal=normalize(cFrame(-vViewPosition,normalize(vNormal),vCUv)*q); if(!gl_FrontFacing&&!card) normal=-normal; if(dot(normal,normal)<0.5) normal=N;
          float e=1.0-abs(dot(N,normalize(vViewPosition))); diffuseColor.rgb*=1.0+vCTint.a*1.1*e*e*e; }`)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance+=diffuseColor.rgb*cLay.z*1.6; diffuseColor.rgb*=1.0-cLay.z*0.9;')
  }
  surface.customProgramCacheKey = () => 'crowd'; patch?.(surface)
  const shade = <M extends THREE.MeshDepthMaterial | THREE.MeshDistanceMaterial>(mat: M) => {
    mat.onBeforeCompile = (sh) => { Object.assign(sh.uniforms, uniforms); vertex(sh, false); sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\n' + FRAG_PARS).replace('#include <map_fragment>', '#include <map_fragment>\ncrowdCut(texture2D(uCMain,vCUv).a);') }
    mat.customProgramCacheKey = () => 'crowd-' + mat.type; return mat
  }
  const depth = shade(new THREE.MeshDepthMaterial({ side: THREE.DoubleSide })), distance = shade(new THREE.MeshDistanceMaterial({ side: THREE.DoubleSide }))
  return { surface, depth, distance, dispose() { surface.dispose(); depth.dispose(); distance.dispose() } }
}
