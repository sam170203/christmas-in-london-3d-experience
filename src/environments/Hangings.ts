import * as THREE from 'three'
import type { DecorPlan, Hanging } from '@/world/decor'
import { hash3, mulberry } from '@/world/random'
import { bulbGeometry, makeBulbMaterial } from '@/render/bulbs'
import { G } from '@/render/globals'
import { LAYER } from '@/render/pipeline'
import { buildAngel } from './angel'

type C3 = [number, number, number]
/** Everything strung across the streets: angels, stars, lanterns, festoons, curtains of light. */
export class Hangings {
  readonly root = new THREE.Group(); readonly mat = makeBulbMaterial(); readonly angelMat = makeBulbMaterial(true)
  private angels: Hanging[]; private near!: THREE.InstancedBufferGeometry; private far!: THREE.InstancedBufferGeometry; private last = new THREE.Vector3(1e9, 0, 0); private lanterns: THREE.InstancedMesh[] = []
  constructor(plan: DecorPlan) {
    this.root.name = 'hangings'
    const cells = new Map<string, { p: number[]; c: number[]; a: number[] }>(), cable: number[] = [], lanterns: { p: C3; c: C3; s: number }[] = []
    const cell = (h: Hanging) => { const k = `${Math.floor(h.x / 110)}_${Math.floor(h.z / 110)}`; let e = cells.get(k); if (!e) cells.set(k, (e = { p: [], c: [], a: [] })); return e }
    const wire = (pts: C3[]) => { for (let i = 0; i < pts.length - 1; i++) cable.push(...pts[i]!, ...pts[i + 1]!) }
    this.angels = plan.hangings.filter((h) => h.style === 'angel')
    for (const h of plan.hangings) {
      const e = cell(h), r = mulberry(h.seed), sag = h.w * 0.045, X = (t: number) => h.ax + (h.bx - h.ax) * t, Z = (t: number) => h.az + (h.bz - h.az) * t, Yc = (t: number, k = 1) => h.y - sag * k * 4 * t * (1 - t)
      const nx = -h.tz, nz = h.tx, dot = (x: number, y: number, z: number, c: C3, k: number, s: number, tw = 0.3) => { e.p.push(x, y, z); e.c.push(c[0] * k, c[1] * k, c[2] * k); e.a.push(s, r(), tw) }
      const W: C3 = [1, 0.78, 0.48], N: C3 = [1, 0.9, 0.76], I: C3 = [0.75, 0.87, 1.1]
      wire(Array.from({ length: 13 }, (_, i) => [X(i / 12), Yc(i / 12), Z(i / 12)] as C3))
      const drop = (t: number, len: number, gap: number, c: C3, k = 6, oy = 0) => { const n = Math.round(len / gap); for (let j = 0; j <= n; j++) dot(X(t), Yc(t) - oy - j * gap, Z(t), c, k * (0.7 + 0.6 * r()), 0.022, j === n ? 0.9 : 0.35) }
      if (h.style === 'angel') {
        const half = 9.6 * angelScale(h) / h.w; wire([[X(0), h.y + 1.6, Z(0)], [X(0.5 - half * 0.42), h.y + 3.0, Z(0.5 - half * 0.42)], [X(0.5 + half * 0.42), h.y + 3.0, Z(0.5 + half * 0.42)], [X(1), h.y + 1.6, Z(1)]])
        for (let t = 0.02; t < 0.99; t += 0.42 / h.w) if (Math.abs(t - 0.5) > half * 0.86) drop(t, 0.5 + 1.9 * Math.pow(hash3(h.seed, Math.round(t * 400), 1), 2), 0.13, r() < 0.2 ? I : N, 6)
      } else if (h.style === 'stars') {
        for (let i = 0; i < 9; i++) { const t = (i + 0.5) / 9, L = 0.5 + 2.4 * hash3(h.seed, i, 2), y = Yc(t) - L, big = 0.42 + 0.34 * hash3(h.seed, i, 3); wire([[X(t), Yc(t), Z(t)], [X(t), y, Z(t)]]); const c = i % 3 ? N : I; for (let k = 0; k < 22; k++) { const yy = 1 - (2 * (k + 0.5)) / 22, a = k * 2.4, q = Math.sqrt(1 - yy * yy), len = big * (k % 2 ? 1 : 0.6); for (let j = 1; j <= 7; j++) { const u = (j / 7) * len, lx = Math.cos(a) * q * u; dot(X(t) + lx * h.tx + Math.sin(a) * q * u * nx, y + yy * u, Z(t) + lx * h.tz + Math.sin(a) * q * u * nz, c, j === 7 ? 11 : 6.5 - j * 0.3, 0.024, j === 7 ? 0.9 : 0.25) } } dot(X(t), y, Z(t), N, 26, 0.09, 0.1) }
        for (let t = 0.015; t < 0.99; t += 0.62 / h.w) drop(t, 0.4 + 2.6 * hash3(h.seed, Math.round(t * 300), 7), 0.17, hash3(h.seed, Math.round(t * 300), 8) < 0.3 ? I : N, 5)
      } else if (h.style === 'curtain') { for (let t = 0.01; t < 0.995; t += 0.3 / h.w) drop(t, 0.35 + 1.25 * (0.5 + 0.5 * Math.sin(t * h.w * 0.9)) + 0.5 * r(), 0.12, r() < 0.15 ? I : N, 5.5) }
      else if (h.style === 'lantern') {
        const red = h.street === 'Gerrard Street' || h.street === 'Lisle Street', n = Math.max(3, Math.round(h.w / (red ? 1.5 : 2.3))), P: C3[] = [[1, 0.36, 0.12], [1, 0.62, 0.2], [0.95, 0.2, 0.3], [0.35, 0.75, 0.75], [1, 0.82, 0.5]]
        for (let i = 0; i < n; i++) { const t = (i + 0.5) / n, s = red ? 0.26 : 0.3 + 0.24 * hash3(h.seed, i, 4), L = red ? 0.35 : 0.3 + 1.0 * hash3(h.seed, i, 5); wire([[X(t), Yc(t), Z(t)], [X(t), Yc(t) - L, Z(t)]]); lanterns.push({ p: [X(t), Yc(t) - L - s, Z(t)], c: red ? [1, 0.12, 0.05] : P[Math.floor(hash3(h.seed, i, 6) * P.length)]!, s }) }
        for (let t = 0.02; t < 0.99; t += 0.55 / h.w) dot(X(t), Yc(t) - 0.03, Z(t), W, 6, 0.03)
      } else {
        // festoon of round lamps, sometimes with a second swag; mistletoe gets a ball of berries
        for (let t = 0.02; t < 0.99; t += 0.62 / h.w) { dot(X(t), Yc(t) - 0.12, Z(t), W, 11, 0.055, 0.08) }
        if (h.style === 'mistletoe') for (const t of [0.27, 0.5, 0.73]) { const y = Yc(t) - 1.0; wire([[X(t), Yc(t), Z(t)], [X(t), y + 0.5, Z(t)]]); for (let k = 0; k < 170; k++) { const yy = 1 - (2 * (k + 0.5)) / 170, a = k * 2.4, q = Math.sqrt(1 - yy * yy), R = 0.42 + 0.28 * r(); dot(X(t) + Math.cos(a) * q * R, y + yy * R, Z(t) + Math.sin(a) * q * R, k % 3 ? [0.45, 0.95, 0.4] : N, k % 3 ? 1.6 : 8, 0.024, 0.4) } }
      }
    }
    for (const e of cells.values()) { const m = new THREE.Points(bulbGeometry(e), this.mat); m.matrixAutoUpdate = false; this.root.add(m) }
    const cg = new THREE.BufferGeometry(); cg.setAttribute('position', new THREE.Float32BufferAttribute(cable, 3)); const cm = new THREE.LineSegments(cg, new THREE.LineBasicMaterial({ color: 0x050506, transparent: true, opacity: 0.7 })); cm.layers.set(LAYER.NO_MIRROR); this.root.add(cm)
    if (lanterns.length) {
      const base = new THREE.SphereGeometry(1, 14, 10), pos = base.attributes.position!; for (let i = 0; i < pos.count; i++) { const y = pos.getY(i), k = 1 - 0.05 * Math.abs(Math.sin(y * 14)); pos.setXYZ(i, pos.getX(i) * k * 1.12, y * 0.86, pos.getZ(i) * k * 1.12) }
      const mt = new THREE.ShaderMaterial({ uniforms: G as never, vertexShader: 'attribute vec3 tone; varying vec3 vN,vP,vC; varying float vY; void main(){ vC=tone; vY=position.y; vN=normalize(mat3(instanceMatrix)*normal); vec4 w=instanceMatrix*vec4(position,1.0); vP=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }', fragmentShader: 'varying vec3 vN,vP,vC; varying float vY; uniform float uLamps; void main(){ float f=max(dot(normalize(vN),normalize(cameraPosition-vP)),0.0); float rib=0.82+0.18*smoothstep(0.0,0.35,abs(sin(vY*14.0))); float cap=smoothstep(0.8,0.76,abs(vY)); gl_FragColor=vec4(mix(vec3(0.02,0.015,0.01),vC*(0.35+1.5*pow(f,1.6))*rib,cap)*uLamps*1.25,1.0); }' })
      // one batch per block of streets, so that lanterns on the other side of town cost nothing
      const M = new THREE.Matrix4(), blocks = new Map<string, typeof lanterns>(); for (const l of lanterns) { const k = `${Math.floor(l.p[0] / 90)}_${Math.floor(l.p[2] / 90)}`; blocks.set(k, [...(blocks.get(k) ?? []), l]) }
      for (const ls of blocks.values()) {
        const g = base.clone(), im = new THREE.InstancedMesh(g, mt, ls.length), tone = new Float32Array(ls.length * 3)
        ls.forEach((l, i) => { M.makeScale(l.s, l.s, l.s).setPosition(...l.p); im.setMatrixAt(i, M); tone.set(l.c, i * 3) }); g.setAttribute('tone', new THREE.InstancedBufferAttribute(tone, 3)); im.computeBoundingSphere(); this.lanterns.push(im); this.root.add(im)
      }
    }
    this.buildAngels()
  }
  private buildAngels() {
    const a = buildAngel(), base = bulbGeometry(a.points), n = this.angels.length, mk = (count: number) => { const g = new THREE.InstancedBufferGeometry(); for (const k of ['position', 'col', 'aux']) g.setAttribute(k, base.attributes[k]!); g.setDrawRange(0, count); g.setAttribute('iA', new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4)); g.setAttribute('iB', new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4)); g.instanceCount = 0; const p = new THREE.Points(g, this.angelMat); p.frustumCulled = false; this.root.add(p); return g }
    const total = base.attributes.position!.count; this.near = mk(total); this.far = mk(Math.round(total * 0.3)); this.angelMat.uniforms.uGain!.value = 7
    const gg = new THREE.InstancedBufferGeometry(); gg.setAttribute('position', new THREE.BufferAttribute(a.gauze.position, 3)); gg.setAttribute('color', new THREE.BufferAttribute(a.gauze.color, 3)); gg.setIndex(new THREE.BufferAttribute(a.gauze.index, 1)); const A = new Float32Array(n * 4), B = new Float32Array(n * 4); this.angels.forEach((h, i) => { A.set([h.x, h.y, h.z, h.tx], i * 4); B.set([hash3(h.seed, 1, 1), 1, angelScale(h), h.tz], i * 4) }); gg.setAttribute('iA', new THREE.InstancedBufferAttribute(A, 4)); gg.setAttribute('iB', new THREE.InstancedBufferAttribute(B, 4)); gg.instanceCount = n
    const gm = new THREE.Mesh(gg, new THREE.ShaderMaterial({ uniforms: G as never, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, vertexShader: 'attribute vec4 iA,iB; attribute vec3 color; varying vec3 vC; uniform float uTime; void main(){ vec3 p=position; float sw=sin(uTime*0.55+iB.x*6.0)*iB.y; vec3 X=vec3(iA.w,0.0,iB.w), Z=vec3(-iB.w,0.0,iA.w); p*=iB.z; p.z+=sw*p.y*0.03; p=iA.xyz+X*p.x+vec3(0.0,p.y,0.0)+Z*p.z; vC=color; gl_Position=projectionMatrix*viewMatrix*vec4(p,1.0); }', fragmentShader: 'varying vec3 vC; uniform float uLamps; void main(){ gl_FragColor=vec4(vC*uLamps*0.85,1.0); }' })); gm.frustumCulled = false; this.root.add(gm)
  }
  update(cam: THREE.Camera) {
    if (cam.position.distanceToSquared(this.last) < 16) return
    this.last.copy(cam.position); let a = 0, b = 0; for (const m of this.lanterns) { const s = m.boundingSphere!; m.visible = Math.hypot(s.center.x - cam.position.x, s.center.z - cam.position.z) < s.radius + 420 }
    for (const h of this.angels) { const near = Math.hypot(h.x - cam.position.x, h.z - cam.position.z) < 75, g = near ? this.near : this.far, i = near ? a++ : b++; (g.attributes.iA as THREE.BufferAttribute).setXYZW(i, h.x, h.y, h.z, h.tx); (g.attributes.iB as THREE.BufferAttribute).setXYZW(i, hash3(h.seed, 1, 1), 1, angelScale(h), h.tz) }
    this.near.instanceCount = a; this.far.instanceCount = b; for (const g of [this.near, this.far]) { g.attributes.iA!.needsUpdate = true; g.attributes.iB!.needsUpdate = true }
  }
}
const angelScale = (h: Hanging) => Math.min(1.05, (h.w - 4) / 22)
