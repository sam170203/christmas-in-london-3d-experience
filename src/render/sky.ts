import * as THREE from 'three'
import { G } from './globals'
export const skyUniforms = { uZenith: { value: new THREE.Color(0.008, 0.016, 0.044) }, uHorizon: { value: new THREE.Color(0.052, 0.040, 0.046) }, uCloud: { value: 0.7 } }
export function makeSky(): THREE.Mesh {
  const m = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: { ...G, ...skyUniforms },
    vertexShader: 'varying vec3 vD; void main(){ vD=position; vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.0); gl_Position=p.xyww; }',
    fragmentShader: /* glsl */ `varying vec3 vD; uniform vec3 uZenith,uHorizon; uniform float uCloud,uTime; uniform sampler2D uNoise;
void main(){ vec3 d=normalize(vD); float y=max(d.y,0.0); vec2 q=d.xz/(y+0.16)*0.055+vec2(uTime*0.00035,0.0002*uTime); float n=texture(uNoise,q).r*0.55+texture(uNoise,q*2.3+0.4).r*0.28+texture(uNoise,q*5.1).g*0.17; float cl=smoothstep(0.34,0.72,n);
 vec3 c=mix(uHorizon,uZenith,1.0-pow(1.0-y,3.2)); vec3 lit=mix(uHorizon*0.85,uZenith*1.7+uHorizon*0.22,smoothstep(0.0,0.75,y)); c=mix(c,lit*(0.65+0.7*n),cl*uCloud); gl_FragColor=vec4(c,1.0); }`,
  }))
  m.frustumCulled = false; m.renderOrder = 1000; m.name = 'sky'
  return m
}
