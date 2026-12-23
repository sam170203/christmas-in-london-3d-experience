import * as THREE from 'three'
import { G } from './globals'
/** Thousands of tiny lamps as points. Attributes: position, col (linear rgb x intensity), aux = (size m, phase, twinkle 0..1). Never smaller than ~1 px; dimmer instead, so nothing flickers. */
export function makeBulbMaterial(instanced = false): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    uniforms: { ...G, uGain: { value: 1 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: /* glsl */ `attribute vec3 col; attribute vec3 aux; ${instanced ? 'attribute vec4 iA; attribute vec4 iB;' : ''} uniform float uTime,uPx,uGain,uLamps; varying vec3 vC;
void main(){ vec3 p=position; ${instanced ? 'float sw=sin(uTime*0.55+iB.x*6.0)*iB.y; vec3 X=vec3(iA.w,0.0,iB.w), Z=vec3(-iB.w,0.0,iA.w); p*=iB.z; p.z+=sw*p.y*0.03; p=iA.xyz+X*p.x+vec3(0.0,p.y,0.0)+Z*p.z;' : ''} vec4 v=viewMatrix*modelMatrix*vec4(p,1.0); gl_Position=projectionMatrix*v; float s=aux.x*uPx/max(-v.z,0.05), k=clamp(s/1.6,0.0,1.0); gl_PointSize=clamp(s,1.6,64.0);
 float tw=1.0-aux.z*(0.5+0.5*sin(uTime*(1.3+2.2*fract(aux.y*7.7))+aux.y*61.0)); vC=col*tw*k*k*uGain*uLamps; }`,
    fragmentShader: `varying vec3 vC; void main(){ vec2 q=gl_PointCoord*2.0-1.0; float d=dot(q,q); if(d>1.0) discard; float a=exp(-d*3.0)*(1.0-d); gl_FragColor=vec4(vC*a*2.2,1.0); }`,
  })
}
export function bulbGeometry(b: { p: ArrayLike<number>; c: ArrayLike<number>; a: ArrayLike<number> }): THREE.BufferGeometry {
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(b.p), 3)); g.setAttribute('col', new THREE.BufferAttribute(new Float32Array(b.c), 3)); g.setAttribute('aux', new THREE.BufferAttribute(new Float32Array(b.a), 3)); return g
}
