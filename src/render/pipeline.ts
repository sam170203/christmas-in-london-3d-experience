import * as THREE from 'three'
import { G } from './globals'
import { VOLUME_PARS } from './globals'

/** What the renderer may spend. Presets live in config/quality.ts. */
export interface RenderQuality { samples: number; mirror: number; mist: number; mistSteps: number; bloom: boolean; ao: boolean; grain: number }
/** 0 = everything, 1 = detail hidden from the mirror, 2 = only in the mirror */
export const LAYER = { MAIN: 0, NO_MIRROR: 1, MIRROR_ONLY: 2 } as const

const TRI = new THREE.BufferGeometry(); TRI.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3))
const FS_VERT = 'varying vec2 vUv; void main(){ vUv=position.xy*0.5+0.5; gl_Position=vec4(position.xy,0.0,1.0); }'
const fs = (frag: string, uniforms: Record<string, { value: unknown }>, extra: THREE.ShaderMaterialParameters = {}) => new THREE.ShaderMaterial({ vertexShader: FS_VERT, fragmentShader: frag, uniforms, depthTest: false, depthWrite: false, ...extra })
const rt = (w: number, h: number, o: THREE.RenderTargetOptions = {}) => new THREE.WebGLRenderTarget(Math.max(1, w | 0), Math.max(1, h | 0), { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, ...o })

export class Pipeline {
  readonly grade = {
    uExposure: { value: 1.7 }, uBloomK: { value: 0.085 }, uFade: { value: 0 }, uVignette: { value: 0.32 }, uGrain: { value: 0.022 }, uWarm: { value: -0.75 }, uDesat: { value: 0 },
  }
  readonly mist = { uDensity: { value: 0.0019 }, uMistGain: { value: 1 } }
  q: RenderQuality
  private main!: THREE.WebGLRenderTarget; private mirror!: THREE.WebGLRenderTarget; private mistRT!: THREE.WebGLRenderTarget; private down: THREE.WebGLRenderTarget[] = []; private up: THREE.WebGLRenderTarget[] = []
  private quad = new THREE.Mesh(TRI); private qs = new THREE.Scene(); private qc = new THREE.Camera()
  private vcam = new THREE.PerspectiveCamera(); private w = 0; private h = 0; private frame = 0
  private mMist: THREE.ShaderMaterial; private mDown: THREE.ShaderMaterial; private mUp: THREE.ShaderMaterial; private mOut: THREE.ShaderMaterial
  /** called around the mirror pass so systems can swap cheap stand-ins in */
  onMirror: ((on: boolean) => void) | null = null
  constructor(private r: THREE.WebGLRenderer, q: RenderQuality) {
    this.q = q; this.quad.frustumCulled = false; this.qs.add(this.quad); r.autoClear = false; r.info.autoReset = false
    this.mMist = fs(/* glsl */ `varying vec2 vUv; uniform sampler2D tDepth,uNoise; uniform mat4 uInvPV; uniform vec3 uCam; uniform float uTime,uDensity,uMistGain,uFrame; uniform vec2 uRes; ${VOLUME_PARS}
void main(){ float z=textureLod(tDepth,vUv,0.0).r; vec4 q=uInvPV*vec4(vUv*2.0-1.0,z*2.0-1.0,1.0); vec3 P=q.xyz/q.w, d=P-uCam; float L=length(d); d/=L; L=min(L,z>0.99999?260.0:900.0); float M=min(L,130.0);
 float j=fract(52.9829189*fract(dot(gl_FragCoord.xy+5.588238*mod(uFrame,64.0),vec2(0.06711056,0.00583715)))); float T=1.0; vec3 S=vec3(0.0); float t0=0.0;
 for(int i=0;i<STEPS;i++){ float a=(float(i)+1.0)/float(STEPS); float t1=M*a*a; float dt=t1-t0; vec3 p=uCam+d*(t0+dt*j); float n=texture(uNoise,p.xz*0.012+vec2(uTime*0.004,p.y*0.02)).r*0.8+texture(uNoise,p.xy*0.02-uTime*0.003).g*0.5; float dn=uDensity*(0.35+n*1.25)*exp(-max(p.y,0.0)*0.028); float e=exp(-dn*dt);
  vec3 l=volFluence(p); vec4 D=volDir(p); float ph=0.55+0.75*pow(max(0.0,0.5+0.5*dot(D.xyz,d)),3.0); S+=T*(1.0-e)*(l*ph*0.9+uSkyGlow*0.9+uSky*0.6); T*=e; t0=t1; }
 float rest=max(L-M,0.0); float e=exp(-uDensity*0.7*rest*exp(-max(P.y,0.0)*0.012)); S+=T*(1.0-e)*(uSkyGlow*1.5+uSky*0.7); T*=e; gl_FragColor=vec4(S*uMistGain,T); }`,
      { ...G, tDepth: { value: null }, uInvPV: { value: new THREE.Matrix4() }, uCam: { value: new THREE.Vector3() }, uFrame: { value: 0 }, uRes: { value: new THREE.Vector2() }, ...this.mist }, { defines: { STEPS: q.mistSteps } })
    this.mDown = fs(/* glsl */ `varying vec2 vUv; uniform sampler2D t; uniform vec2 px; uniform float first; vec3 S(vec2 o){ vec3 c=min(textureLod(t,vUv+o*px,0.0).rgb,vec3(60.0)); return c; } float k(vec3 c){ return 1.0/(1.0+max(c.r,max(c.g,c.b))*0.35*first); }
void main(){ vec3 a=S(vec2(0.0)),b=S(vec2(-1.0,-1.0)),c=S(vec2(1.0,-1.0)),d=S(vec2(-1.0,1.0)),e=S(vec2(1.0,1.0)),f=S(vec2(-2.0,0.0)),g=S(vec2(2.0,0.0)),h=S(vec2(0.0,-2.0)),i=S(vec2(0.0,2.0)); vec4 s=vec4(0.0);
#define A(c,w) { float q=k(c)*w; s+=vec4(c*q,q); }
A(a,0.25) A(b,0.125) A(c,0.125) A(d,0.125) A(e,0.125) A(f,0.0625) A(g,0.0625) A(h,0.0625) A(i,0.0625) gl_FragColor=vec4(max(s.rgb/s.w,vec3(0.0)),1.0); }`, { t: { value: null }, px: { value: new THREE.Vector2() }, first: { value: 0 } })
    this.mUp = fs(/* glsl */ `varying vec2 vUv; uniform sampler2D t,b; uniform vec2 px; uniform float k; vec3 S(float x,float y){ return textureLod(t,vUv+vec2(x,y)*px,0.0).rgb; }
void main(){ vec3 c=S(0.0,0.0)*4.0+(S(-1.0,0.0)+S(1.0,0.0)+S(0.0,-1.0)+S(0.0,1.0))*2.0+S(-1.0,-1.0)+S(1.0,-1.0)+S(-1.0,1.0)+S(1.0,1.0); gl_FragColor=vec4(textureLod(b,vUv,0.0).rgb+c/16.0*k,1.0); }`, { t: { value: null }, b: { value: null }, px: { value: new THREE.Vector2() }, k: { value: 0.85 } })
    this.mOut = fs(/* glsl */ `varying vec2 vUv; uniform sampler2D tC,tM,tB,tDepth; uniform vec2 uPx,uMPx; uniform float uNear,uFar,uExposure,uBloomK,uFade,uVignette,uGrain,uTime,uWarm,uDesat,uBloomOn;
float lin(float z){ return uNear*uFar/(uFar-z*(uFar-uNear)); }
vec4 mist(vec2 uv){ float z=lin(textureLod(tDepth,uv,0.0).r); vec4 s=vec4(0.0); float w=0.0; for(int i=0;i<4;i++){ vec2 o=(vec2(float(i&1),float(i>>1))-0.5)*uMPx*1.4; float q=lin(textureLod(tDepth,uv+o,0.0).r); float g=1.0/(0.02+abs(q-z)/z); s+=textureLod(tM,uv+o,0.0)*g; w+=g; } return s/w; }
vec3 agx(vec3 c){ const mat3 I=mat3(0.842479062253094,0.0423282422610123,0.0423756549057051,0.0784335999999992,0.878468636469772,0.0784336,0.0792237451477643,0.0791661274605434,0.879142973793104); c=I*c; c=clamp((log2(max(c,1e-10))+12.47393)/(4.026069+12.47393),0.0,1.0); vec3 x2=c*c,x4=x2*x2; c=15.5*x4*x2-40.14*x4*c+31.96*x4-6.868*x2*c+0.4298*x2+0.1191*c-0.00232;
 float l=dot(c,vec3(0.2126,0.7152,0.0722)); c=pow(max(c,0.0),vec3(1.26)); l=dot(c,vec3(0.2126,0.7152,0.0722)); c=l+(c-l)*1.5; const mat3 O=mat3(1.19687900512017,-0.0528968517574562,-0.0529716355144438,-0.0980208811401368,1.15190312990417,-0.0980434501171241,-0.0990297440797205,-0.0989611768448433,1.15107367264116); return clamp(O*c,0.0,1.0); }
float h(vec2 p){ vec3 q=fract(vec3(p.xyx)*0.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
void main(){ vec3 c=textureLod(tC,vUv,0.0).rgb; vec4 m=mist(vUv); c=c*m.a+m.rgb; if(uBloomOn>0.5){ vec3 b=textureLod(tB,vUv,0.0).rgb; c=mix(c,b*0.24,uBloomK); } c*=uExposure; vec2 q=vUv-0.5; c*=1.0-uVignette*smoothstep(0.12,0.72,dot(q,q)*1.7); c*=vec3(1.0+0.06*uWarm,1.0,1.0-0.09*uWarm); c=agx(c);
 float l=dot(c,vec3(0.2126,0.7152,0.0722)); c=mix(c,mix(vec3(0.92,0.97,1.10),vec3(1.075,1.0,0.90),smoothstep(0.04,0.5,l))*c,0.85); c=mix(c,vec3(l),uDesat); c+=(h(gl_FragCoord.xy+fract(uTime)*311.0)-0.5)*uGrain*(1.0-l*0.6); c*=1.0-uFade; gl_FragColor=vec4(c,1.0); }`,
      { tC: { value: null }, tM: { value: null }, tB: { value: null }, tDepth: { value: null }, uPx: { value: new THREE.Vector2() }, uMPx: { value: new THREE.Vector2() }, uNear: { value: 0.1 }, uFar: { value: 1000 }, uTime: G.uTime, uBloomOn: { value: 1 }, ...this.grade })
  }
  setQuality(q: RenderQuality) { this.q = q; this.mMist.defines.STEPS = q.mistSteps; this.mMist.needsUpdate = true; this.w = 0 }
  resize(w: number, h: number) {
    if (w === this.w && h === this.h) return
    this.w = w; this.h = h; const q = this.q
    for (const t of [this.main, this.mirror, this.mistRT, ...this.down, ...this.up]) { t?.depthTexture?.dispose(); t?.dispose() }
    const d = new THREE.DepthTexture(w, h, THREE.UnsignedIntType); this.main = rt(w, h, { samples: q.samples, depthBuffer: true, depthTexture: d })
    this.mirror = rt(w * q.mirror, h * q.mirror, { depthBuffer: true, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter })
    this.mistRT = rt(w * q.mist, h * q.mist); this.down = []; this.up = []
    for (let i = 0, a = w, b = h; i < 7 && Math.min(a, b) > 8; i++) { a = Math.ceil(a / 2); b = Math.ceil(b / 2); this.down.push(rt(a, b)); this.up.push(rt(a, b)) }
    G.uResolution.value.set(w, h)
  }
  private pass(m: THREE.ShaderMaterial, t: THREE.WebGLRenderTarget | null) { this.quad.material = m; this.r.setRenderTarget(t); this.r.render(this.qs, this.qc) }
  private renderMirror(scene: THREE.Scene, cam: THREE.PerspectiveCamera) {
    const v = this.vcam, y = G.uMirrorY.value, p = new THREE.Vector3().setFromMatrixPosition(cam.matrixWorld)
    if (p.y < y + 0.02) return
    const f = new THREE.Vector3(0, 0, -1).applyMatrix4(new THREE.Matrix4().extractRotation(cam.matrixWorld)), up = new THREE.Vector3(0, 1, 0).applyMatrix4(new THREE.Matrix4().extractRotation(cam.matrixWorld))
    v.position.set(p.x, 2 * y - p.y, p.z); v.up.set(-up.x, up.y, -up.z)
    v.lookAt(p.x + f.x, 2 * y - p.y - f.y, p.z + f.z)
    v.near = cam.near; v.far = cam.far; v.updateMatrixWorld(); v.projectionMatrix.copy(cam.projectionMatrix)
    G.uMirrorMat.value.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(v.projectionMatrix).multiply(v.matrixWorldInverse)
    // oblique near plane at the water surface
    const pl = new THREE.Plane(new THREE.Vector3(0, 1, 0), -y + 0.0).applyMatrix4(v.matrixWorldInverse), c = new THREE.Vector4(pl.normal.x, pl.normal.y, pl.normal.z, pl.constant), P = v.projectionMatrix.elements, Q = new THREE.Vector4()
    Q.x = (Math.sign(c.x) + P[8]!) / P[0]!; Q.y = (Math.sign(c.y) + P[9]!) / P[5]!; Q.z = -1; Q.w = (1 + P[10]!) / P[14]!
    c.multiplyScalar(2 / c.dot(Q)); P[2] = c.x; P[6] = c.y; P[10] = c.z + 1 - 0.002; P[14] = c.w; v.projectionMatrixInverse.copy(v.projectionMatrix).invert()
    v.layers.mask = (1 << LAYER.MAIN) | (1 << LAYER.MIRROR_ONLY)
    const on = G.uMirrorOn.value; G.uMirror.value = null; G.uMirrorOn.value = 0; this.onMirror?.(true)
    this.r.setRenderTarget(this.mirror); this.r.clear(); this.r.render(scene, v); this.onMirror?.(false); G.uMirror.value = this.mirror.texture; G.uMirrorOn.value = on
  }
  render(scene: THREE.Scene, cam: THREE.PerspectiveCamera) {
    const r = this.r, s = r.getDrawingBufferSize(new THREE.Vector2()); this.resize(s.x, s.y); r.info.reset(); this.frame++
    cam.layers.mask = (1 << LAYER.MAIN) | (1 << LAYER.NO_MIRROR)
    cam.updateMatrixWorld()
    G.uMirrorOn.value = this.q.mirror > 0 ? 1 : 0
    if (this.q.mirror > 0) this.renderMirror(scene, cam)
    r.setRenderTarget(this.main); r.clear(); r.render(scene, cam)
    const u = this.mMist.uniforms; u.tDepth!.value = this.main.depthTexture; (u.uInvPV!.value as THREE.Matrix4).copy(cam.projectionMatrix).multiply(cam.matrixWorldInverse).invert(); (u.uCam!.value as THREE.Vector3).setFromMatrixPosition(cam.matrixWorld); u.uFrame!.value = 0
    this.pass(this.mMist, this.mistRT)
    if (this.q.bloom) {
      let src: THREE.Texture = this.main.texture, sw = this.w, sh = this.h
      this.down.forEach((t, i) => { this.mDown.uniforms.t!.value = src; (this.mDown.uniforms.px!.value as THREE.Vector2).set(1 / sw, 1 / sh); this.mDown.uniforms.first!.value = i ? 0 : 1; this.pass(this.mDown, t); src = t.texture; sw = t.width; sh = t.height })
      for (let i = this.down.length - 2; i >= 0; i--) { const hi = i === this.down.length - 2 ? this.down[i + 1]! : this.up[i + 1]!; this.mUp.uniforms.t!.value = hi.texture; this.mUp.uniforms.b!.value = this.down[i]!.texture; (this.mUp.uniforms.px!.value as THREE.Vector2).set(1 / hi.width, 1 / hi.height); this.pass(this.mUp, this.up[i]!) }
    }
    const o = this.mOut.uniforms; o.tC!.value = this.main.texture; o.tM!.value = this.mistRT.texture; o.tB!.value = this.up[0]!.texture; o.tDepth!.value = this.main.depthTexture; o.uBloomOn!.value = this.q.bloom ? 1 : 0; o.uNear!.value = cam.near; o.uFar!.value = cam.far; (o.uMPx!.value as THREE.Vector2).set(1 / this.mistRT.width, 1 / this.mistRT.height)
    this.pass(this.mOut, null)
  }
}
