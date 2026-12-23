import * as THREE from 'three'
import { G } from '@/render/globals'
import { LAYER } from '@/render/pipeline'
const N = 8, W = 1024, H = 428
/** The lights of Piccadilly Circus: one curved wall of LEDs that is sometimes six advertisements and sometimes one. */
export class Screens {
  readonly root = new THREE.Group(); private mat: THREE.ShaderMaterial
  constructor(path: number[], y0 = 6.4, y1 = 21.6, private out = 0.55) {
    this.root.name = 'screens'; const pts: [number, number, number, number, number][] = []; let L = 0
    // walk the wall, rounding the corners into short chords
    const P: [number, number][] = []; for (let i = 0; i < path.length; i += 2) P.push([path[i]!, path[i + 1]!]); const round: [number, number][] = []; P.forEach((q, i) => { const a = P[i - 1], b = P[i + 1]; if (!a || !b) { round.push(q); return } const la = Math.min(2.2, Math.hypot(q[0] - a[0], q[1] - a[1]) / 2), lb = Math.min(2.2, Math.hypot(b[0] - q[0], b[1] - q[1]) / 2), da = Math.hypot(q[0] - a[0], q[1] - a[1]), db = Math.hypot(b[0] - q[0], b[1] - q[1]), s: [number, number] = [q[0] - ((q[0] - a[0]) / da) * la, q[1] - ((q[1] - a[1]) / da) * la], e: [number, number] = [q[0] + ((b[0] - q[0]) / db) * lb, q[1] + ((b[1] - q[1]) / db) * lb]; for (let k = 0; k <= 5; k++) { const t = k / 5, u = 1 - t; round.push([u * u * s[0] + 2 * u * t * q[0] + t * t * e[0], u * u * s[1] + 2 * u * t * q[1] + t * t * e[1]]) } })
    round.forEach((q, i) => { const a = round[Math.max(0, i - 1)]!, b = round[Math.min(round.length - 1, i + 1)]!, ex = b[0] - a[0], ez = b[1] - a[1], l = Math.hypot(ex, ez) || 1; if (i) L += Math.hypot(q[0] - round[i - 1]![0], q[1] - round[i - 1]![1]); pts.push([q[0] - (ez / l) * out, q[1] + (ex / l) * out, L, -ez / l, ex / l]) })
    const strip = (o: number, a: number, b: number) => { const p: number[] = [], uv: number[] = [], n: number[] = [], ix: number[] = []; pts.forEach(([x, z, s, nx, nz], i) => { p.push(x + nx * o, a, z + nz * o, x + nx * o, b, z + nz * o); uv.push(s / L, 0, s / L, 1); n.push(nx, 0, nz, nx, 0, nz); if (i) { const k = i * 2; ix.push(k - 2, k, k - 1, k - 1, k, k + 1) } }); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(ix); return g }
    const blank = new THREE.DataArrayTexture(new Uint8Array(4 * N), 1, 1, N); blank.needsUpdate = true
    this.mat = new THREE.ShaderMaterial({
      uniforms: { ...G, uAds: { value: blank }, uSize: { value: new THREE.Vector2(L, y1 - y0) }, uOn: { value: 0 } }, side: THREE.DoubleSide,
      vertexShader: 'varying vec2 vU; varying vec3 vW; void main(){ vU=uv; vW=position; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.0); }',
      fragmentShader: /* glsl */ `precision highp sampler2DArray; varying vec2 vU; varying vec3 vW; uniform sampler2DArray uAds; uniform vec2 uSize; uniform float uTime,uLamps,uOn;
vec3 ad(float k, vec2 q, float asp, float t){ k=mod(k,8.0); float A=2.4; vec2 z=vec2(min(1.0,asp/A),min(1.0,A/asp)); float g=0.94-0.05*sin(t*0.35+k); vec2 u=(q-0.5)*z*g+0.5; u.x+=(1.0-z.x)*0.18*sin(t*0.16+k*2.0); vec3 c=texture(uAds,vec3(u.x,1.0-u.y,k)).rgb; float sh=smoothstep(0.10,0.0,abs(q.x+q.y*0.3-mod(t*0.5+k,5.0)+0.5)); return c*(1.0+0.35*sh); }
vec3 panel(vec2 u, vec4 r, float id, float every){ vec2 q=(u-r.xy)/r.zw; vec2 m=r.zw*uSize; float t=uTime+id*3.1, s=floor(t/every), f=t-s*every, asp=m.x/m.y; vec3 a=ad(id+s,q,asp,uTime); if(f<0.9){ vec3 b=ad(id+s-1.0,q,asp,uTime); float w=smoothstep(0.0,1.0,(f/0.9)*1.3-q.x*0.3); a=mix(b,a,w); } vec2 e=min(q,1.0-q)*m; return a*smoothstep(0.03,0.07,min(e.x,e.y)); }
void main(){ vec2 u=vU; vec3 c; float cyc=mod(uTime,64.0), one=smoothstep(40.0,41.2,cyc)*(1.0-smoothstep(62.0,63.2,cyc)); float wipe=step(abs(u.x-0.5)*2.0,one*1.02);
 if(wipe>0.5) c=ad(mod(floor(uTime/64.0)*3.0+7.0,8.0),u,uSize.x/uSize.y,uTime);
 else if(u.x<0.36) c=u.y<0.42?panel(u,vec4(0.0,0.0,0.36,0.42),0.0,11.0):panel(u,vec4(0.0,0.42,0.36,0.58),3.0,14.0);
 else if(u.x<0.73) c=u.y<0.30?panel(u,vec4(0.36,0.0,0.37,0.30),5.0,9.0):panel(u,vec4(0.36,0.30,0.37,0.70),1.0,17.0);
 else c=u.y<0.5?panel(u,vec4(0.73,0.0,0.27,0.5),6.0,12.0):panel(u,vec4(0.73,0.5,0.27,0.5),2.0,13.0);
 // close to, the picture falls apart into diodes
 vec2 d=u*uSize/0.045, a=fwidth(d); float near=clamp(1.2-max(a.x,a.y)*1.6,0.0,1.0); vec2 h=fract(d)-0.5; c*=mix(1.0,1.75*smoothstep(0.42,0.18,length(h)),near);
 float seam=max(step(fract(u.x*uSize.x/1.92),0.006),step(fract(u.y*uSize.y/1.92),0.006)); c*=1.0-0.25*seam; gl_FragColor=vec4((c*2.9+vec3(0.006,0.007,0.010))*uOn*uLamps,1.0); }`,
    })
    const box = new THREE.MeshBasicMaterial({ color: 0x050607 }), led = new THREE.Mesh(strip(0, y0, y1), this.mat), rim = [strip(-0.06, y0 - 0.35, y0), strip(-0.06, y1, y1 + 0.35)].map((g) => new THREE.Mesh(g, box)); this.root.add(led, ...rim)
    const cap = (y: number) => { const p: number[] = [], ix: number[] = []; pts.forEach(([x, z, , nx, nz], i) => { p.push(x - nx * out, y, z - nz * out, x, y, z); if (i) { const k = i * 2; ix.push(k - 2, k - 1, k, k, k - 1, k + 1) } }); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: 0x030303, side: THREE.DoubleSide })); m.layers.set(LAYER.NO_MIRROR); return m }; this.root.add(cap(y0 - 0.35), cap(y1 + 0.35))
  }
  async load(base: string) {
    const list = ((await (await fetch(base + 'textures/screens/screens.json')).json()) as { screens: { file: string }[] }).screens.slice(0, N), data = new Uint8Array(W * H * 4 * N), c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d', { willReadFrequently: true })!
    await Promise.all(list.map(async (s, i) => { const b = await createImageBitmap(await (await fetch(base + 'textures/screens/' + s.file)).blob()); g.drawImage(b, 0, 0, W, H); data.set(g.getImageData(0, 0, W, H).data, W * H * 4 * i); b.close() }))
    const t = new THREE.DataArrayTexture(data, W, H, N); t.colorSpace = THREE.SRGBColorSpace; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; this.mat.uniforms.uAds!.value = t; this.mat.uniforms.uOn!.value = 1
  }
}
