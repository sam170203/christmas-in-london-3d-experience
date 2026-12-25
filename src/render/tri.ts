import * as THREE from 'three'
import { cityUniforms } from './cityMaterial'
import { patchMaterial } from './globals'
import { groundUniforms } from './groundMaterial'
import { SIGNAL_GLSL } from '@/vehicles/signals'
/** Texture layer and tile size for tri_* materials (see docs/ARCHITECTURE.md 4.1). */
const LAYERS: Record<string, [number, number]> = { portland: [0, 2], brick: [1, 1.35], brickred: [2, 1.35], stucco: [3, 2], granite: [5, 0.6], slate: [6, 2], lead: [7, 2], concrete: [8, 2], cobble: [5, 0.8], wood: [9, 1], fabric: [11, 0.5] }
export interface DressOptions { lightmap?: THREE.Texture; lightScale?: number; /** interior lit per vertex (`_light`) */ vertexLight?: boolean; /** a lamplit room: softer colours, and metal that has something to reflect */ room?: boolean }
/** Give every material of a loaded model the city's light, and tri_* ones their stone, brick or timber. */
export function dressModel(root: THREE.Object3D, o: DressOptions = {}) {
  const done = new Map<THREE.Material, THREE.Material>()
  root.traverse((n) => {
    const m = n as THREE.Mesh; if (!m.isMesh) return
    const lit = !!m.geometry.attributes._light, fix = (mt: THREE.Material) => { let d = done.get(mt); if (!d) done.set(mt, (d = dress(mt as THREE.MeshStandardMaterial, lit ? { ...o, vertexLight: true } : o))); return d }
    m.material = Array.isArray(m.material) ? m.material.map(fix) : fix(m.material)
  })
  return root
}
export function dress(m: THREE.MeshStandardMaterial, o: DressOptions): THREE.Material {
  if (!m.isMeshStandardMaterial || m.userData.london) return m
  m.userData.london = true; const n = m.name
  if (n.startsWith('glass_')) { m.transparent = true; m.depthWrite = false; if ((m as THREE.MeshPhysicalMaterial).transmission) (m as THREE.MeshPhysicalMaterial).transmission = 0; if (m.opacity > 0.9) m.opacity = 0.28; m.roughness = Math.min(m.roughness, 0.08) }
  if (n.startsWith('paint_')) m.roughness = Math.min(m.roughness, 0.3)
  if (n.startsWith('gold')) { m.metalness = 1; m.roughness = Math.max(0.22, Math.min(m.roughness, 0.35)) }
  const uniforms: Record<string, { value: unknown }> = {}, tri = Object.keys(LAYERS).sort((a, b) => b.length - a.length).find((k) => n.startsWith('tri_' + k))
  let pars = '', surface = '', normal = '', rough = '', emissive = '', key = 'model', vp = '', vm = ''
  if (tri) {
    const [layer, size] = LAYERS[tri]!; uniforms.uSurfA = cityUniforms.uSurfA; uniforms.uSurfB = cityUniforms.uSurfB; key += 'tri' + tri
    pars = `uniform highp sampler2DArray uSurfA; uniform highp sampler2DArray uSurfB; vec3 tN; float tR; vec4 t3(highp sampler2DArray s, vec3 p, vec3 w){ return texture(s,vec3(p.zy*vec2(1.0,-1.0),${layer}.0))*w.x+texture(s,vec3(p.xz,${layer}.0))*w.y+texture(s,vec3(p.xy*vec2(1.0,-1.0),${layer}.0))*w.z; }`
    surface = `{ vec3 gn=inverseTransformDirection(normalize(vNormal),viewMatrix); vec3 w=pow(abs(gn),vec3(6.0)); w/=w.x+w.y+w.z; vec3 p=vWP/${size.toFixed(2)}; vec4 a=t3(uSurfA,p,w), b=t3(uSurfB,p,w); vec4 nz=texture(uNoise,vWP.xz*0.03+vWP.y*0.021); diffuseColor.rgb*=a.rgb*${tri === 'portland' || tri === 'stucco' || tri === 'concrete' ? '1.35' : '2.0'}*(0.8+0.4*nz.r)*b.z; tR=a.a; vec3 t=normalize(abs(gn.y)>0.75?vec3(1.0,0.0,0.0):vec3(gn.z,0.0,-gn.x)); vec3 bt=cross(gn,t); vec2 q=(b.xy*2.0-1.0); tN=normalize(gn+(t*q.x+bt*q.y)*0.6); }`
    rough = 'roughnessFactor=clamp(tR,0.1,1.0);'; normal = 'normal=normalize((viewMatrix*vec4(tN,0.0)).xyz);'
  }
  // stone flags, laid along the building they belong to
  if (n.startsWith('tri_paving')) {
    key += 'paving'; uniforms.uSlabA = groundUniforms.uSlabA; uniforms.uSlabB = groundUniforms.uSlabB; pars += 'uniform sampler2D uSlabA; uniform sampler2D uSlabB; varying vec3 vFlag; vec3 tN; float tR;'
    vp += 'varying vec3 vFlag;'; vm += '\n{ vec4 fp=modelMatrix*vec4(transformed,1.0); vec3 fx=normalize(modelMatrix[0].xyz), fz=normalize(modelMatrix[2].xyz), fd=fp.xyz-modelMatrix[3].xyz; vFlag=vec3(dot(fd,fx),fp.y,dot(fd,fz)); }\n'
    surface = '{ vec3 gn=inverseTransformDirection(normalize(vNormal),viewMatrix); bool top=abs(gn.y)>0.6; vec2 q=(top?vFlag.xz:vec2(vFlag.x+vFlag.z,vFlag.y))/3.6; vec4 a=texture(uSlabA,q), b=texture(uSlabB,q); vec4 nz=texture(uNoise,vFlag.xz*0.043); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(0.30),0.5)*a.rgb*2.3*(0.78+0.44*nz.r); tR=0.42+0.4*a.a-0.2*nz.g; vec2 e=b.xy*2.0-1.0; tN=normalize(gn+(top?vec3(e.x,0.0,-e.y):vec3(0.0))*0.55); }'
    rough = 'roughnessFactor=clamp(tR,0.12,1.0);'; normal = 'normal=normalize((viewMatrix*vec4(tN,0.0)).xyz);'
  }
  if (n.startsWith('emit_')) { key += 'emit'; pars += 'uniform float uEmit;'; m.userData.emit = uniforms.uEmit = { value: 1 }; emissive = 'totalEmissiveRadiance*=uEmit*uLamps;' }
  if (n.startsWith('emit_sig_')) { key += n; pars += 'varying vec4 vSig;' + SIGNAL_GLSL; emissive += `{ float s=signalPhase(vSig.xy,vSig.zw,uTime); totalEmissiveRadiance*=${n.endsWith('red') ? 'step(s,0.5)+step(0.5,s)*step(s,0.545)' : n.endsWith('amber') ? 'step(0.5,s)*step(s,0.545)+step(0.955,s)' : 'step(0.545,s)*step(s,0.955)'}; }`; vp = 'varying vec4 vSig;'; vm = '\n#ifdef USE_INSTANCING\n vSig=vec4(instanceMatrix[3].xz,instanceMatrix[2].xz);\n#else\n vSig=vec4(0.0,0.0,0.0,1.0);\n#endif\n' }
  if (o.lightmap) { m.lightMap = null; pars += 'uniform sampler2D uBaked; uniform float uBakedK; varying vec2 vUvB;'; uniforms.uBaked = { value: o.lightmap }; uniforms.uBakedK = { value: o.lightScale ?? 1 }; key += 'baked'; emissive += 'totalEmissiveRadiance+=texture(uBaked,vUvB).rgb*uBakedK*diffuseColor.rgb*uLamps;'
    if (o.room) {
      key += 'room'; emissive = emissive.replace('texture(uBaked,vUvB).rgb*uBakedK*diffuseColor.rgb', 'roomTone(texture(uBaked,vUvB).rgb)*uBakedK*roomTone(diffuseColor.rgb)'); pars += 'vec3 roomTone(vec3 c){ return mix(vec3(dot(c,vec3(0.3,0.59,0.11))),c,0.78); }'
      if (m.metalness > 0.5) { key += 'metal'; emissive += '{ vec3 q=inverseTransformDirection(reflect(-normalize(vViewPosition),normal),viewMatrix); totalEmissiveRadiance+=diffuseColor.rgb*vec3(1.0,0.80,0.56)*(0.07+0.34*smoothstep(0.0,0.95,q.y)+0.12*smoothstep(-0.1,-0.9,q.y)+0.7*pow(max(0.0,sin(q.x*7.0+1.0)*cos(q.z*6.0)),5.0)); }' }
    } }
  if (o.vertexLight) { key += 'vl'; pars += 'varying vec3 vCab;'; vp += 'attribute vec3 _light; varying vec3 vCab;'; vm += 'vCab=_light;'; emissive += 'totalEmissiveRadiance+=diffuseColor.rgb*vCab*0.9;' }
  return patchMaterial(m, { key, fragmentPars: pars, surface, normal, rough, emissive, uniforms, vertexPars: vp + (o.lightmap ? 'attribute vec2 uv1; varying vec2 vUvB;' : ''), vertexMain: vm + (o.lightmap ? 'vUvB=uv1;' : '') })
}
