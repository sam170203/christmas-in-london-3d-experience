import * as THREE from 'three'
import { G } from '@/render/globals'
import { LAYER } from '@/render/pipeline'
/** Steam curling off kettles, pans and chestnuts. x,y,z = where it leaves, s = how much. */
export function makeSteam(src: { x: number; y: number; z: number; s: number }[], per = 9): THREE.Mesh {
  const n = src.length * per, a = new Float32Array(n * 4), b = new Float32Array(n * 2); src.forEach((q, i) => { for (let k = 0; k < per; k++) { a.set([q.x, q.y, q.z, q.s], (i * per + k) * 4); b.set([k / per, (i * 0.618 + k * 0.37) % 1], (i * per + k) * 2) } })
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('iS', new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute('iP', new THREE.InstancedBufferAttribute(b, 2)); g.instanceCount = n
  const m = new THREE.ShaderMaterial({ uniforms: G as never, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    vertexShader: /* glsl */ `attribute vec4 iS; attribute vec2 iP; uniform float uTime,uVolGain,uLamps; uniform highp sampler3D uVolA; uniform vec2 uVolMin,uVolInv; varying vec2 vQ; varying vec4 vC; varying float vS;
void main(){ float D=distance(iS.xyz,cameraPosition); if(D>48.0||D<0.4){ gl_Position=vec4(2.0,2.0,2.0,1.0); return; }
 float life=fract(uTime*0.17*(0.85+0.3*iP.y)+iP.x+iP.y), r=(0.05+0.34*pow(life,0.8))*iS.w; vec3 p=iS.xyz+vec3(sin(uTime*0.7+iP.y*40.0+life*3.0)*0.10*life+0.38*life*life,life*1.5*iS.w,cos(uTime*0.6+iP.y*23.0+life*2.6)*0.10*life+0.16*life*life);
 float an=iP.y*6.28+life*1.4, s=sin(an), c=cos(an); vec2 q=mat2(c,s,-s,c)*position.xy*r; vec4 v=viewMatrix*vec4(p,1.0); v.xy+=q; gl_Position=projectionMatrix*v; vQ=position.xy; vS=iP.y*7.0+life*0.6;
 vec3 l=texture(uVolA,vec3((p.xz-uVolMin)*uVolInv,(log(max(p.y,0.0)/1.2+1.0)/0.42+0.5)/10.0)).rgb; l=l*l*uVolGain*uLamps*0.9+vec3(0.03); float al=smoothstep(0.0,0.12,life)*pow(1.0-life,1.5)*0.30*smoothstep(48.0,34.0,D)*smoothstep(0.4,1.4,D); vC=vec4(l,al); }`,
    fragmentShader: 'varying vec2 vQ; varying vec4 vC; varying float vS; uniform sampler2D uNoise; uniform float uTime; void main(){ float d=dot(vQ,vQ); if(d>1.0) discard; float n=texture2D(uNoise,vQ*0.11+vec2(vS,-uTime*0.02)).r; float a=vC.a*(1.0-d)*smoothstep(0.25,0.75,n+0.25*(1.0-d)); gl_FragColor=vec4(vC.rgb*a,a*0.7); }' })
  const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.renderOrder = 7; o.layers.set(LAYER.NO_MIRROR); return o
}
