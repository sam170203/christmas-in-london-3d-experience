import { underMarketRoof } from '@/world/market'
import * as THREE from 'three'
import { G } from '@/render/globals'
import { skyUniforms } from '@/render/sky'
import { useStore, type TimeOfDay } from '@/store'
import type { Engine, System } from './engine'
import { damp } from '@/player/Player'

const C = (r: number, g: number, b: number) => new THREE.Color(r, g, b)
/** What the light does through the evening. */
const LOOK: Record<TimeOfDay, { sky: THREE.Color; glow: THREE.Color; zenith: THREE.Color; horizon: THREE.Color; exposure: number; cloud: number; vol: number }> = {
  dusk: { sky: C(0.060, 0.088, 0.170), glow: C(0.110, 0.080, 0.090), zenith: C(0.050, 0.088, 0.200), horizon: C(0.330, 0.200, 0.190), exposure: 1.45, cloud: 0.85, vol: 0.9 },
  evening: { sky: C(0.013, 0.022, 0.050), glow: C(0.034, 0.025, 0.026), zenith: C(0.009, 0.018, 0.050), horizon: C(0.058, 0.043, 0.050), exposure: 1.72, cloud: 0.7, vol: 1.12 },
  night: { sky: C(0.006, 0.010, 0.022), glow: C(0.022, 0.016, 0.015), zenith: C(0.003, 0.006, 0.018), horizon: C(0.030, 0.022, 0.024), exposure: 1.8, cloud: 0.55, vol: 1.08 },
}
/** Snow, mist, wetness and the hour, eased so nothing ever jumps. */
export class Weather implements System {
  readonly root = new THREE.Group(); private snow: THREE.Points; private mat: THREE.ShaderMaterial; amount = 0; private first = true; boost = 0; wind = new THREE.Vector2(0.7, 0.35)
  constructor(n = 15000) {
    const p = new Float32Array(n * 3), a = new Float32Array(n * 3); for (let i = 0; i < n * 3; i++) { p[i] = Math.random(); a[i] = Math.random() }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('aux', new THREE.BufferAttribute(a, 3))
    // flakes live in a box that travels with the eye; the light volume colours each one, so they glow near lamps and vanish in the dark
    this.mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: { ...G, uEye: { value: new THREE.Vector3() }, uAmt: { value: 0 }, uWind: { value: this.wind } },
      vertexShader: /* glsl */ `attribute vec3 aux; uniform vec3 uEye; uniform float uTime,uAmt,uPx,uVolGain,uLamps; uniform vec2 uWind; uniform highp sampler3D uVolA; uniform vec2 uVolMin,uVolInv; varying vec4 vC;
void main(){ vec3 B=vec3(34.0,15.0,34.0); float fall=0.75+aux.x*0.7; vec3 q=position*B; q.y-=uTime*fall; q.xz+=uWind*uTime*(0.5+0.5*aux.y)+vec2(sin(uTime*(0.6+aux.z)+aux.x*40.0),cos(uTime*(0.5+aux.y*0.7)+aux.z*40.0))*0.35; vec3 o=uEye-B*vec3(0.5,0.38,0.5); vec3 p=o+mod(q-o,B); vec4 v=viewMatrix*vec4(p,1.0); gl_Position=projectionMatrix*v; float d=-v.z;
 float s=(0.017+0.026*aux.z*aux.z)*(1.0+0.45*uAmt)*uPx/max(d,0.3), k=clamp(s/1.6,0.0,1.0); gl_PointSize=clamp(s,1.6,34.0); float on=step(aux.y*0.999,uAmt)*step(0.0,p.y+5.0); vec3 c=texture(uVolA,vec3((p.xz-uVolMin)*uVolInv,(log(max(p.y,0.0)/1.2+1.0)/0.42+0.5)/10.0)).rgb; c=c*c*uVolGain*uLamps*1.9+vec3(0.10,0.12,0.17); float a=on*k*k*smoothstep(17.0,11.0,length(p-uEye))*smoothstep(0.7,2.6,d)*mix(0.85,0.3,smoothstep(5.0,20.0,s)); vC=vec4(c*a,a*0.65); if(on<0.5) gl_Position=vec4(2.0,2.0,2.0,1.0); }`,
      fragmentShader: 'varying vec4 vC; void main(){ vec2 q=gl_PointCoord*2.0-1.0; float d=dot(q,q); if(d>1.0) discard; gl_FragColor=vC*(1.0-d)*(1.0-d); }' })
    this.snow = new THREE.Points(g, this.mat); this.snow.frustumCulled = false; this.snow.renderOrder = 20; this.snow.layers.set(1); this.root.add(this.snow)
  }
  update(dt: number, e: Engine) {
    const st = useStore.getState().settings, L = LOOK[st.time], k = this.first ? 1 : 1 - Math.exp(-dt * 0.9); this.first = false
    G.uSky.value.lerp(L.sky, k); G.uSkyGlow.value.lerp(L.glow, k); skyUniforms.uZenith.value.lerp(L.zenith, k); skyUniforms.uHorizon.value.lerp(L.horizon, k); skyUniforms.uCloud.value += (L.cloud - skyUniforms.uCloud.value) * k
    const gr = e.pipeline.grade, m = e.pipeline.mist; gr.uExposure.value += (L.exposure - gr.uExposure.value) * k; m.uDensity.value += (0.0019 * st.mist - m.uDensity.value) * k; G.uWet.value += (st.wet - G.uWet.value) * k; e.volGain += (L.vol - e.volGain) * k
    this.amount = damp(this.amount, Math.max(st.snow, this.boost), 0.8, dt || 1); const s = this.amount; G.uSnow.value = s; const u = this.mat.uniforms; u.uAmt!.value = s * s * 0.9 + s * 0.1; (u.uEye!.value as THREE.Vector3).copy(e.camera.position);
    this.wind.set(0.55 + 0.5 * Math.sin(e.time * 0.07), 0.3 + 0.3 * Math.sin(e.time * 0.051 + 1)); this.snow.visible = s > 0.015 && !e.indoors && !underMarketRoof(e.camera.position.x, e.camera.position.z)
  }
}
