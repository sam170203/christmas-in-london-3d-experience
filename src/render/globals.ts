import * as THREE from 'three'
/** Uniform objects shared (by reference) by every material in the scene. */
const black3D = () => { const t = new THREE.Data3DTexture(new Uint8Array([90, 80, 66, 255]), 1, 1, 1); t.format = THREE.RGBAFormat; t.needsUpdate = true; return t }
export const G = {
  uTime: { value: 0 },
  uVolA: { value: black3D() as THREE.Data3DTexture },
  uVolB: { value: (() => { const t = new THREE.Data3DTexture(new Uint8Array([128, 200, 128, 255]), 1, 1, 1); t.format = THREE.RGBAFormat; t.needsUpdate = true; return t })() as THREE.Data3DTexture },
  uVolMin: { value: new THREE.Vector2(-700, -780) },
  uVolInv: { value: new THREE.Vector2(1 / 3260, 1 / 1840) },
  uVolGain: { value: 1 },
  uSky: { value: new THREE.Color(0.010, 0.018, 0.042) },      // light from the night sky
  uSkyGlow: { value: new THREE.Color(0.030, 0.022, 0.022) },    // city glow low on the horizon
  uMirror: { value: null as THREE.Texture | null },
  uMirrorMat: { value: new THREE.Matrix4() },
  uMirrorOn: { value: 0 },
  uMirrorY: { value: 0 },          // height of the reflecting plane
  uWet: { value: 0.85 },
  uSnow: { value: 0 },
  uNoise: { value: null as THREE.Texture | null },
  uLamps: { value: 1 },          // master level of the artificial light
  uPx: { value: 900 },             // pixels per metre at one metre, for point sprites
  uResolution: { value: new THREE.Vector2(1, 1) },
  uBeamP: { value: new THREE.Vector4(0, 0, 0, 0) },   // headlights: position, strength
  uBeamD: { value: new THREE.Vector4(0, 0, 1, 0.7) },  // direction (flat), half the distance between the lamps
}
export type Globals = typeof G

/** World position + shaped light volume. Needs varying vec3 vWP. */
export const VOLUME_PARS = /* glsl */ `
uniform highp sampler3D uVolA; uniform highp sampler3D uVolB; uniform vec2 uVolMin; uniform vec2 uVolInv; uniform float uVolGain; uniform vec3 uSky; uniform vec3 uSkyGlow; uniform float uLamps; uniform vec4 uBeamP; uniform vec4 uBeamD;
/** two dipped headlamps */
vec3 beamLight(vec3 p, vec3 n){ if(uBeamP.w<=0.0) return vec3(0.0); vec3 s=vec3(-uBeamD.z,0.0,uBeamD.x)*uBeamD.w, o=vec3(0.0); for(int i=0;i<2;i++){ vec3 d=p-(uBeamP.xyz+s*(i==0?1.0:-1.0)); float r=length(d)+0.05; vec3 l=d/r; float f=l.x*uBeamD.x+l.z*uBeamD.z, a=l.x*-uBeamD.z+l.z*uBeamD.x; if(f<=0.0) continue; float k=exp(-a*a*7.0)*smoothstep(0.075,-0.02,l.y)*smoothstep(-0.62,-0.12,l.y); o+=vec3(1.0,0.93,0.80)*uBeamP.w*k*max(dot(n,-l)+0.06,0.0)/(1.0+r*r*0.055); } return o; }
vec3 volUV(vec3 p){ return vec3((p.xz-uVolMin)*uVolInv, (log(max(p.y,0.0)/1.2+1.0)/0.42+0.5)/10.0); }
vec3 volFluence(vec3 p){ vec3 c=texture(uVolA,volUV(p)).rgb; return c*c*(c*0.3+0.7)*uVolGain*uLamps; }
vec4 volDir(vec3 p){ return texture(uVolB,volUV(p))*2.0-1.0; }
/** irradiance / PI for a surface with normal n */
vec3 londonLight(vec3 p, vec3 n, out vec3 phi, out vec3 dir){
  vec3 q=p+n*0.9; phi=volFluence(q); dir=volDir(q).xyz;
  float d=dot(dir,n), k=0.27+0.62*d; k=max(k,0.06+0.05*n.y);
  vec3 sky=mix(uSkyGlow,uSky,smoothstep(-0.35,0.7,n.y));
  return phi*k+sky+beamLight(p,n);
}
vec3 londonSpec(vec3 phi, vec3 dir, vec3 n, vec3 v, float rough, vec3 f0){
  float l=length(dir); if(l<0.05) return vec3(0.0);
  vec3 L=dir/l, h=normalize(L+v); float a=max(rough*rough,0.02)+(1.0-l)*0.35, nh=max(dot(n,h),0.0), nl=max(dot(n,L),0.0), a2=a*a, d=nh*nh*(a2-1.0)+1.0;
  float D=a2/(3.14159*d*d); return phi*l*nl*min(D,18.0)*0.25*(f0+(1.0-f0)*pow(1.0-max(dot(h,v),0.0),5.0));
}`

const VERT_PARS = 'varying vec3 vWP;\n'
const VERT_WP = /* glsl */ `
{ vec4 lwp=vec4(transformed,1.0);
#ifdef USE_BATCHING
 lwp=batchingMatrix*lwp;
#endif
#ifdef USE_INSTANCING
 lwp=instanceMatrix*lwp;
#endif
 vWP=(modelMatrix*lwp).xyz; }`

export interface PatchOptions {
  vertexPars?: string; vertexMain?: string; fragmentPars?: string
  /** overrides `transformed` / `objectNormal` (custom instancing) */
  begin?: string; beginNormal?: string
  /** replaces <map_fragment>; may set diffuseColor, and the ints/floats declared in fragmentPars */
  surface?: string
  /** after <normal_fragment_maps>: may change `normal` (view space) */
  normal?: string
  /** after <roughnessmap_fragment>/<metalnessmap_fragment> */
  rough?: string
  /** after <emissivemap_fragment> */
  emissive?: string
  /** right before the final colour is written; `outgoingLight` can be changed */
  final?: string
  uniforms?: Record<string, { value: unknown }>
  key: string
}
/** Adds the light volume (and optional surface code) to a MeshStandardMaterial. */
export function patchMaterial<T extends THREE.Material>(mat: T, o: PatchOptions): T {
  const prev = mat.onBeforeCompile
  mat.onBeforeCompile = (sh, r) => {
    prev?.call(mat, sh, r)
    Object.assign(sh.uniforms, G, o.uniforms ?? {})
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\n' + VERT_PARS + (o.vertexPars ?? ''))
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n' + (o.begin ?? ''))
      .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n' + (o.beginNormal ?? ''))
      .replace('#include <project_vertex>', '#include <project_vertex>\n' + VERT_WP + (o.vertexMain ?? ''))
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vWP; uniform float uTime; uniform float uWet; uniform float uSnow; uniform sampler2D uNoise;\n' + VOLUME_PARS + (o.fragmentPars ?? ''))
      .replace('#include <map_fragment>', '#include <map_fragment>\n' + (o.surface ?? ''))
      .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\n' + (o.rough ?? ''))
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + (o.normal ?? ''))
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + (o.emissive ?? ''))
      .replace('#include <lights_fragment_maps>', /* glsl */ `#include <lights_fragment_maps>
        vec3 lPhi, lDir; vec3 lN=inverseTransformDirection(normal,viewMatrix);
        irradiance+=PI*londonLight(vWP,lN,lPhi,lDir);`)
      .replace('#include <lights_fragment_end>', /* glsl */ `#include <lights_fragment_end>
        reflectedLight.directSpecular+=londonSpec(lPhi,lDir,lN,normalize(cameraPosition-vWP),roughnessFactor,mix(vec3(0.04),diffuseColor.rgb,metalnessFactor));`)
      .replace('#include <opaque_fragment>', (o.final ?? '') + '\n#include <opaque_fragment>')
  }
  const pk = mat.customProgramCacheKey.bind(mat)
  mat.customProgramCacheKey = () => pk() + '|london|' + o.key
  return mat
}
/** Patch everything in a loaded model that is lit. */
export function patchModel(root: THREE.Object3D) {
  root.traverse((m) => {
    const mesh = m as THREE.Mesh
    if (!mesh.isMesh) return
    for (const mt of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) if ((mt as THREE.MeshStandardMaterial).isMeshStandardMaterial && !mt.userData.london) { mt.userData.london = true; patchMaterial(mt, { key: 'model' }) }
  })
}
