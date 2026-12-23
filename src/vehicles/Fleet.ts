import * as THREE from 'three'
import { G } from '@/render/globals'
import { makeBulbMaterial } from '@/render/bulbs'
import { loadModel } from '@/render/models'
import { LAYER } from '@/render/pipeline'
import { dress } from '@/render/tri'
import { hash3 } from '@/world/random'
import { PLACES } from '@/config/places'
import { useStore } from '@/store'
import type { Spot } from '@/systems/interact'
import type { Engine, System } from '@/systems/engine'
import { SPECS, circles, newPose, step, type Pose, type Solid } from './drive'
import { SIZE, Traffic, type Kind, type Vehicle } from './traffic'
type V3 = [number, number, number]
interface Meta { length: number; width: number; height: number; wheelRadius: number; wheels: Record<string, V3>; steeringWheel?: { node: string }; points: Record<string, V3>; paint: string; files: { lod0: string; lod1: string; lod2: string } }
interface Pack { vehicles: Record<string, Meta> }
/** one drawable thing on the road, whoever drives it */
export interface Body { id: number; kind: Kind; x: number; y: number; z: number; h: number; v: number; steer: number; roll: number; brake: number; left: number; right: number; reverse: number; tint: number; pitch: number; bank: number; mine?: boolean; parked?: boolean; pose?: Pose; traffic?: Vehicle }
type Drivable = 'bus' | 'cab' | 'car'
const PAINT: Partial<Record<Kind, string[]>> = { cab: ['#0a0a0c', '#0a0a0c', '#0a0a0c', '#0a0a0c', '#0c1424', '#15191c', '#26080c'], saloon: ['#1a1c20', '#54585e', '#8c9094', '#0b1626', '#c9ccce', '#2a0d10', '#101a16'], hatch: ['#5b0f14', '#dcdcd8', '#22384f', '#14161a', '#6f7478', '#23412f'], suv: ['#0d0e10', '#dcdddc', '#26303a', '#4a4d50', '#1d2a22'], van: ['#dddedb', '#dddedb', '#c8cacc', '#20304a', '#3b3e42'] }
const DRIVE: Drivable[] = ['bus', 'cab', 'car'], M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E3 = new THREE.Euler(0, 0, 0, 'YXZ'), P = new THREE.Vector3(), ONE = new THREE.Vector3(1, 1, 1), COL = new THREE.Color()
interface Flat { meshes: { mesh: THREE.InstancedMesh; local: THREE.Matrix4; paint: boolean }[]; n: number }
interface Hero { kind: Kind; root: THREE.Group; wheels: THREE.Object3D[]; steer: THREE.Object3D | null; rest: THREE.Quaternion; emit: Record<string, THREE.MeshStandardMaterial[]>; paint: THREE.MeshStandardMaterial[]; body: number; seen: number }
/** Traffic, parked vehicles and the one the visitor drives. */
export class Fleet implements System {
  readonly root = new THREE.Group(); traffic: Traffic; parked: Body[] = []; mine: Body | null = null; private flats = new Map<string, Flat>(); private raw = new Map<Kind, THREE.Object3D>(); private busy = new Set<Kind>(); private heroes: Hero[] = []; private frame = 0; private bodies: Body[] = []; private byCar = new Map<number, Body>(); private uid = 1e6; private first = true
  private lamps: THREE.Points; private lp = new Float32Array(900 * 3); private lc = new Float32Array(900 * 3); private la = new Float32Array(900 * 3); private ln = 0; private pools: THREE.Mesh; private pa = new Float32Array(120 * 4); private pb = new Float32Array(120 * 4); private pn = 0; private shared = new Map<THREE.Material, THREE.Material>()
  constructor(private e: Engine, private base: string, private pack: Pack) {
    this.traffic = new Traffic(e.city, Object.keys(pack.vehicles).filter((k) => k !== 'car') as Kind[]); this.root.name = 'fleet'
    const g = new THREE.BufferGeometry(); for (const [n, a] of [['position', this.lp], ['col', this.lc], ['aux', this.la]] as const) g.setAttribute(n, new THREE.BufferAttribute(a, 3).setUsage(THREE.DynamicDrawUsage)); this.lamps = new THREE.Points(g, makeBulbMaterial()); this.lamps.frustumCulled = false; this.lamps.renderOrder = 6; this.pools = this.makePools(); this.root.add(this.lamps, this.pools)
  }
  static async make(e: Engine, base: string) { const pack = (await (await fetch(base + 'models/vehicles/vehicles.json')).json()) as Pack, f = new Fleet(e, base + 'models/vehicles/', pack); await Promise.all(Object.keys(pack.vehicles).map((k) => f.flat(k as Kind))); f.park(); e.scene.add(f.root); e.nudge = f.nudge; return f }
  meta(k: Kind) { return this.pack.vehicles[k]! }
  // ------------------------------------------------------------------ models
  private async flat(k: Kind) {
    const m = this.meta(k); for (const [lod, file] of [['1', m.files.lod1], ['2', m.files.lod2]] as const) { const g = await loadModel(this.base + file); g.scene.updateMatrixWorld(true); for (const layer of lod === '1' ? [LAYER.MAIN, LAYER.MIRROR_ONLY] : [LAYER.MAIN]) { const f: Flat = { meshes: [], n: 0 }; g.scene.traverse((o) => { const s = o as THREE.Mesh; if (!s.isMesh) return; const src = s.material as THREE.MeshStandardMaterial, paint = src.name === 'paint_body', key = src.name + k; let mt = this.named.get(key); if (!mt) { mt = src.clone(); mt.name = src.name; if (paint && PAINT[k]) mt.color.set(0xffffff); if (src.name === 'emit_lights') mt.emissiveIntensity = Math.min(mt.emissiveIntensity, 2.2); dress(mt, {}); this.named.set(key, mt) }
      const im = new THREE.InstancedMesh(s.geometry, mt, 40); im.count = 0; im.frustumCulled = false; im.layers.set(layer); im.instanceMatrix.setUsage(THREE.DynamicDrawUsage); if (paint && PAINT[k]) for (let i = 0; i < 40; i++) im.setColorAt(i, COL.set('#ffffff')); im.name = `${k} lod${lod}`; this.root.add(im); f.meshes.push({ mesh: im, local: s.matrixWorld.clone(), paint: paint && !!PAINT[k] }) }); this.flats.set(k + lod + (layer === LAYER.MIRROR_ONLY ? 'm' : ''), f) } }
  }
  private named = new Map<string, THREE.MeshStandardMaterial>()
  private put(key: string, m: THREE.Matrix4, paint: string | null) { const f = this.flats.get(key); if (!f || f.n >= 40) return; const i = f.n++; for (const q of f.meshes) { q.mesh.setMatrixAt(i, M2.multiplyMatrices(m, q.local)); if (q.paint && paint) q.mesh.setColorAt(i, COL.set(paint)) } }
  /** fetch the detailed model (with its cabin) before anyone gets in */
  private fetch(k: Kind) { if (this.raw.has(k) || this.busy.has(k) || !this.pack.vehicles[k]) return; this.busy.add(k); void loadModel(this.base + this.meta(k).files.lod0).then((g) => this.raw.set(k, g.scene)).catch((err) => { console.warn('vehicle', k, err) }) }
  /** the full model with its own lamps and paint */
  private hero(k: Kind): Hero | null {
    const src = this.raw.get(k); if (!src) { this.fetch(k); return null }
    const o = src.clone(true), root = new THREE.Group(), emit: Hero['emit'] = {}, paint: Hero['paint'] = [], own = new Map<THREE.Material, THREE.Material>(); root.add(o)
    o.traverse((n) => { const m = n as THREE.Mesh; if (!m.isMesh) return; m.layers.set(LAYER.NO_MIRROR); const one = (s: THREE.Material): THREE.Material => { const nm = s.name, solo = nm.startsWith('emit_') || (nm === 'paint_body' && !!PAINT[k]), cache = solo ? own : this.shared; let d = cache.get(s) as THREE.MeshStandardMaterial | undefined; if (!d) { d = (s as THREE.MeshStandardMaterial).clone(); d.name = nm; if (nm.startsWith('glass_')) d.side = THREE.FrontSide; dress(d, m.geometry.attributes._light ? { vertexLight: true } : {}); cache.set(s, d) } if (nm.startsWith('emit_') && !(emit[nm] ??= []).includes(d)) emit[nm]!.push(d); if (solo && nm === 'paint_body' && !paint.includes(d)) paint.push(d); return d }; m.material = Array.isArray(m.material) ? m.material.map(one) : one(m.material as THREE.Material); if ((Array.isArray(m.material) ? m.material[0]! : m.material).name.startsWith('glass_')) m.renderOrder = 4 })
    const wheels = Object.keys(this.meta(k).wheels).map((n) => o.getObjectByName(n)).filter((n): n is THREE.Object3D => !!n); for (const w of wheels) w.rotation.order = 'YXZ'; const steer = this.meta(k).steeringWheel ? o.getObjectByName(this.meta(k).steeringWheel!.node) ?? null : null
    const h: Hero = { kind: k, root, wheels, steer, rest: steer ? steer.quaternion.clone() : new THREE.Quaternion(), emit, paint, body: -1, seen: 0 }; this.root.add(root); this.heroes.push(h); return h
  }
  // ------------------------------------------------------------------ parked vehicles
  private park() {
    const T = this.traffic, have = (k: Drivable) => !!this.pack.vehicles[k]; const at = (k: Drivable, x: number, z: number, wide = 5.2) => { if (!have(k)) return; const q = T.kerbside(x, z, 260, wide); if (!q) return; const s = SPECS[k], lx = -Math.cos(q.h), lz = -Math.sin(q.h); let o = 0; while (o < 6 && this.e.floor(q.x + lx * o, q.z + lz * o) < 0.06) o += 0.15; o = Math.max(0, o - s.wid / 2 - 0.28); const px = q.x + lx * o, pz = q.z + lz * o; if (this.parked.some((b) => Math.hypot(b.x - px, b.z - pz) < (SIZE[b.kind][0] + s.len) / 2 + 1.2)) { if (wide < 90) at2(k, x, z, wide) ; return } this.parked.push(this.body(k, px, pz, q.h)) }
    const at2 = (k: Drivable, x: number, z: number, wide: number) => { for (const [ox, oz] of [[18, 0], [-18, 0], [0, 18], [0, -18], [26, 26], [-26, -26], [26, -26], [-26, 26]]) { const n = this.parked.length, q = T.kerbside(x + ox!, z + oz!, 60, wide); if (!q) continue; const s = SPECS[k], lx = -Math.cos(q.h), lz = -Math.sin(q.h); let o = 0; while (o < 6 && this.e.floor(q.x + lx * o, q.z + lz * o) < 0.06) o += 0.15; o = Math.max(0, o - s.wid / 2 - 0.28); const px = q.x + lx * o, pz = q.z + lz * o; if (this.parked.every((b) => Math.hypot(b.x - px, b.z - pz) >= (SIZE[b.kind][0] + s.len) / 2 + 1.2)) this.parked.push(this.body(k, px, pz, q.h)); if (this.parked.length > n) return } }
    at('car', -318, -176)
    for (const p of PLACES) { if (p.map !== 'major' && p.id !== 'embankment') continue; at('cab', p.arrive[0], p.arrive[1]); at('bus', p.arrive[0], p.arrive[1], 6.4) }
  }
  private body(kind: Kind, x: number, z: number, h: number): Body { return { id: this.uid++, kind, x, y: 0, z, h, v: 0, steer: 0, roll: 0, brake: 0, left: 0, right: 0, reverse: 0, tint: hash3(x | 0, z | 0, 3), pitch: 0, bank: 0, parked: true, pose: newPose(x, z, h) } }
  // ------------------------------------------------------------------ every frame
  /** keeps the walker out of the bodywork */
  private nudge = (x: number, z: number, r: number) => { for (const b of this.bodies) { const d = Math.hypot(b.x - x, b.z - z), S = SIZE[b.kind]; if (d > S[0] / 2 + 2) continue; const { o, r: cr } = circles(S[0], S[1]), fx = Math.sin(b.h), fz = -Math.cos(b.h); for (const k of o) { const ex = x - b.x - fx * k, ez = z - b.z - fz * k, l = Math.hypot(ex, ez), R = cr + r; if (l < R && l > 1e-4) { x += (ex / l) * (R - l); z += (ez / l) * (R - l) } } } const c = this.e.crowd; c?.sim.around(x, z, 0.62, (p, d) => { if (d > 0.01) { x += ((x - p.x) / d) * (0.62 - d) * 0.6; z += ((z - p.z) / d) * (0.62 - d) * 0.6 } }); return { x, z } }
  /** will something drive over this spot in the next moments? */
  danger = (x: number, z: number) => this.bodies.some((b) => { const v = Math.abs(b.v); if (v < 0.8) return false; const dx = x - b.x, dz = z - b.z, f = dx * Math.sin(b.h) - dz * Math.cos(b.h), l = Math.abs(dx * Math.cos(b.h) + dz * Math.sin(b.h)); return f > -3 && f < v * 3.4 + 6 && l < 3.2 })
  private solidsFor(self: Body): Solid[] { const out: Solid[] = []; for (const b of this.bodies) { if (b === self || b.traffic === self.traffic && b.traffic) continue; if (Math.hypot(b.x - self.x, b.z - self.z) > 16) continue; const { o, r } = circles(...SIZE[b.kind]); for (const k of o) out.push({ x: b.x + Math.sin(b.h) * k, z: b.z - Math.cos(b.h) * k, r }) } return out }
  update(dt: number, e: Engine) {
    this.frame++; dt = Math.min(dt, 0.1); const S = useStore.getState(), f = e.focus, T = this.traffic, live = S.phase === 'playing' || S.phase === 'title' || S.phase === 'wish' || this.first; this.root.visible = !e.indoors
    const jump = this.first || Math.hypot(f.x - this.fx, f.z - this.fz) > 90; this.fx = f.x; this.fz = f.z; this.first = false; if (jump) for (let i = T.cars.length - 1; i >= 0; i--) if (!T.cars[i]!.mine) T.cars.splice(i, 1)
    if (live) {
      const ob = T.obstacles; ob.length = 0; const m = this.mine; if (!S.riding && S.phase === 'playing' && e.player.pos.y < 0.07) ob.push({ x: e.player.pos.x, z: e.player.pos.z, r: 0.45 })
      e.crowd?.sim.around(f.x, f.z, 60, (p) => { if (p.y === undefined && !p.fixed && ob.length < 60 && e.floor(p.x, p.z) < 0.06) ob.push({ x: p.x, z: p.z, r: 0.4 }) })
      for (const b of this.parked) if (Math.hypot(b.x - f.x, b.z - f.z) < 190) { const { o, r } = circles(...SIZE[b.kind]); for (const k of o) ob.push({ x: b.x + Math.sin(b.h) * k, z: b.z - Math.cos(b.h) * k, r, parked: true }) }
      if (m && !m.traffic) { const { o, r } = circles(...SIZE[m.kind]); for (const k of o) ob.push({ x: m.x + Math.sin(m.h) * k, z: m.z - Math.cos(m.h) * k, r }) }
      T.update(dt, e.time, f.x, f.z, S.phase === 'wish' ? Math.min(8, e.q.traffic) : e.q.traffic, 150, jump)
    }
    this.bodies.length = 0; for (const b of this.parked) if (Math.hypot(b.x - f.x, b.z - f.z) < 220) { b.v = 0; b.brake = 0; this.bodies.push(b) }
    for (const c of T.cars) { let b = this.byCar.get(c.id); if (!b) { b = { ...this.body(c.kind, c.x, c.z, 0), id: c.id, tint: c.tint, parked: false, traffic: c }; delete b.pose; this.byCar.set(c.id, b) } const h = Math.atan2(c.hx, -c.hz), a = (c.v - b.v) / Math.max(dt, 1e-3), k = 1 - Math.exp(-dt * 4); b.x = c.x; b.z = c.z; b.pitch += (Math.max(-1, Math.min(1, -a * 0.12)) * 0.03 - b.pitch) * k; b.bank += (-c.steer * c.v * 0.006 - b.bank) * k; b.h = h; b.v = c.v; b.steer += (c.steer - b.steer) * k; b.roll = c.roll; b.brake = c.brake; b.left = c.left; b.right = c.right; b.y = 0; b.mine = c.mine; this.bodies.push(b) }
    if (this.byCar.size > T.cars.length + 40) { const s = new Set(T.cars.map((c) => c.id)); for (const k of this.byCar.keys()) if (!s.has(k)) this.byCar.delete(k) }
    if (this.mine && !this.mine.traffic) this.bodies.push(this.mine)
    this.draw(e); this.spots(e); const near = this.bodies.reduce((n, b) => n + (b.v > 1 ? Math.max(0, 1 - Math.hypot(b.x - f.x, b.z - f.z) / 70) : 0), 0); e.sound.ctx.traffic += (Math.min(1, near / 5) - e.sound.ctx.traffic) * Math.min(1, dt)
  }
  private fx = 1e9; private fz = 1e9
  private draw(e: Engine) {
    const cam = e.camera.position, wants = this.bodies.map((b) => ({ b, d: b.mine ? 0 : Math.hypot(b.x - cam.x, b.z - cam.z) })).sort((a, b) => a.d - b.d), most = { low: 1, medium: 2, high: 4, ultra: 6 }[e.qn]; for (const f of this.flats.values()) f.n = 0; this.ln = this.pn = 0; const near = new Set<number>(); let beam: Body | null = null
    for (const { b, d } of wants) { if (near.size < most && (b.mine || d < (this.heroes.some((h) => h.body === b.id) ? 19 : 15)) && this.pack.vehicles[b.kind]) near.add(b.id) }
    for (const h of this.heroes) if (!near.has(h.body)) h.body = -1
    for (const { b, d } of wants) {
      if (!this.pack.vehicles[b.kind]) continue; if (d < 60 && (b.kind === 'bus' || b.kind === 'cab' || b.kind === 'car')) this.fetch(b.kind); const lit = !b.parked, m = this.meta(b.kind); E3.set(b.pitch, Math.PI - b.h, b.bank); M.compose(P.set(b.x, b.y, b.z), Q.setFromEuler(E3), ONE); const paint = PAINT[b.kind]?.[Math.floor(b.tint * PAINT[b.kind]!.length)] ?? null
      let h: Hero | null = null; if (near.has(b.id)) { h = this.heroes.find((q) => q.body === b.id) ?? this.heroes.find((q) => q.body === -1 && q.kind === b.kind) ?? (this.heroes.length < 9 ? this.hero(b.kind) : null); if (h) h.body = b.id }
      if (h) { h.seen = this.frame; h.root.position.copy(P); h.root.quaternion.copy(Q); for (const q of h.paint) if (paint) q.color.set(paint); h.wheels.forEach((w) => { w.rotation.x = (b.roll / m.wheelRadius) % 6.28319; if (w.position.z > 0) w.rotation.y = -b.steer }); if (h.steer) h.steer.quaternion.copy(h.rest).multiply(Q2.setFromAxisAngle(Y, -b.steer * 9)); const on = (n: string, k: number) => h!.emit[n]?.forEach((q) => { q.userData.emit.value = k }); on('emit_brake', b.brake && lit ? 1 : 0); on('emit_reverse', b.reverse); on('emit_head', lit ? 1 : 0.0); on('emit_tail', lit ? 1 : 0.35); on('emit_indicator', (b.left || b.right) && e.time % 0.8 < 0.4 ? 1 : 0); this.put(b.kind + '1m', M, paint) }
      else if (d < 230) this.put(b.kind + (d < (e.qn === 'low' ? 26 : 46) ? '1' : '2'), M, paint)
      if (d < 170) this.lights(b, m, cam, e); if (d < 60) e.shadows.add(b.x, b.y, b.z, b.h, m.width * 0.40, m.length * 0.455, 0.34, 0.86); if (b.mine && lit) beam = b
    }
    for (const h of this.heroes) h.root.visible = h.seen === this.frame
    for (const f of this.flats.values()) for (const q of f.meshes) { q.mesh.count = f.n; if (f.n) { q.mesh.instanceMatrix.needsUpdate = true; if (q.paint && q.mesh.instanceColor) q.mesh.instanceColor.needsUpdate = true } }
    const g = this.lamps.geometry; g.setDrawRange(0, this.ln); for (const n of ['position', 'col', 'aux']) g.attributes[n]!.needsUpdate = true; const pg = this.pools.geometry as THREE.InstancedBufferGeometry; pg.instanceCount = this.pn; this.pools.visible = this.pn > 0; pg.attributes.aPos!.needsUpdate = pg.attributes.aBox!.needsUpdate = true
    if (beam) { const b = beam as Body, m = this.meta(b.kind), q = m.points.light_head_L ?? [0.6, 0.7, m.length / 2]; G.uBeamP.value.set(b.x + Math.sin(b.h) * q[2], q[1], b.z - Math.cos(b.h) * q[2], 5.5); G.uBeamD.value.set(Math.sin(b.h), 0, -Math.cos(b.h), q[0]) } else G.uBeamP.value.w = 0
    this.sit(e)
  }
  private glow(x: number, y: number, z: number, r: number, g: number, b: number, size: number) { if (this.ln >= 900) return; const i = this.ln++ * 3; this.lp[i] = x; this.lp[i + 1] = y; this.lp[i + 2] = z; this.lc[i] = r; this.lc[i + 1] = g; this.lc[i + 2] = b; this.la[i] = size; this.la[i + 1] = 0; this.la[i + 2] = 0 }
  private lights(b: Body, m: Meta, cam: THREE.Vector3, e: Engine) {
    if (b.parked) return; const fx = Math.sin(b.h), fz = -Math.cos(b.h), lx = -Math.cos(b.h), lz = -Math.sin(b.h), dx = cam.x - b.x, dz = cam.z - b.z, l = Math.hypot(dx, dz) || 1, front = (dx * fx + dz * fz) / l, at = (q: V3, k = 1): V3 => [b.x + lx * q[0] * k + fx * q[2], b.y + q[1], b.z + lz * q[0] * k + fz * q[2]]
    const soft = 0.12 + 0.88 * Math.min(1, Math.max(0, (l - 3) / 16)); const inside = b.mine && this.view > 0, hd = m.points.light_head_L ?? [m.width * 0.36, 0.7, m.length / 2], tl = m.points.light_tail_L ?? [m.width * 0.38, 0.8, -m.length / 2]
    for (const s of [1, -1]) {
      if (front > -0.05 && !inside) { const k = Math.min(1, front + 0.05) ** 1.5, p = at([hd[0], hd[1], hd[2] + 0.06], s); this.glow(...p, 1.5 * k * soft, 1.35 * k * soft, 1.1 * k * soft, 0.85); this.glow(...p, 11 * k, 10.2 * k, 8.8 * k, 0.17) }
      if (front < 0.1 && !inside) { const k = Math.min(1, 0.1 - front) * (b.brake ? 2.6 : 0.8), p = at([tl[0], tl[1], tl[2] - 0.05], s); this.glow(...p, 1.5 * k * soft, 0.05 * k * soft, 0.022 * k * soft, b.brake ? 0.62 : 0.42) }
      if ((s > 0 ? b.left : b.right) && e.time % 0.8 < 0.4 && !inside) for (const q of [hd, tl]) this.glow(...at([q[0] + 0.1, q[1] + 0.02, q[2] + Math.sign(q[2]) * 0.05], s), 6, 2.6, 0.2, 0.4)
    }
    if (b.kind === 'cab' && b.tint > 0.35 && !b.mine) this.glow(...at([0, m.height - 0.07, 0.35]), 2.2 * Math.max(0, front), 0.9 * Math.max(0, front), 0.12 * Math.max(0, front), 0.34)
    if (l < 95) { if (!b.mine) this.pool(b.x + fx * (m.length / 2 + 6.4), b.y, b.z + fz * (m.length / 2 + 6.4), b.h, 2.9, 6.6, 0.115, 0); this.pool(b.x - fx * (m.length / 2 + 1.5), b.y, b.z - fz * (m.length / 2 + 1.5), b.h, 1.5, 1.7, b.brake ? 0.10 : 0.028, 1) }
  }
  private pool(x: number, y: number, z: number, h: number, hw: number, hl: number, k: number, red: number) { if (this.pn >= 120) return; const i = this.pn++ * 4; this.pa.set([x, y, z, h], i); this.pb.set([hw, hl, k, red], i) }
  /** the light vehicles throw on the wet road */
  private makePools() {
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, -1, 1, 0, -1, 1, 0, 1, -1, 0, 1], 3)); g.setIndex([0, 2, 1, 0, 3, 2]); g.setAttribute('aPos', new THREE.InstancedBufferAttribute(this.pa, 4).setUsage(THREE.DynamicDrawUsage)); g.setAttribute('aBox', new THREE.InstancedBufferAttribute(this.pb, 4).setUsage(THREE.DynamicDrawUsage))
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -5, uniforms: { uNoise: G.uNoise },
      vertexShader: 'attribute vec4 aPos; attribute vec4 aBox; varying vec2 vQ; varying vec2 vK; varying vec3 vW; void main(){ vQ=position.xz; vK=aBox.zw; vec2 q=position.xz*aBox.xy; float s=sin(aPos.w), c=cos(aPos.w); vW=vec3(aPos.x+q.x*c-q.y*s,aPos.y+0.014,aPos.z+q.x*s+q.y*c); gl_Position=projectionMatrix*viewMatrix*vec4(vW,1.0); }',
      fragmentShader: 'varying vec2 vQ; varying vec2 vK; varying vec3 vW; uniform sampler2D uNoise; void main(){ float n=texture2D(uNoise,vW.xz*0.31).r*0.7+texture2D(uNoise,vW.xz*1.7).g*0.6; vec3 c; float a; if(vK.y<0.5){ float y=(1.0-vQ.y)*0.5, w=0.16+0.52*y; float s=exp(-pow((abs(vQ.x)-0.21)/w,2.0)*2.2); a=s*smoothstep(0.0,0.16,y)*pow(1.0-y,1.6); c=vec3(1.0,0.93,0.78); } else { float d=length(vQ); a=exp(-d*d*2.6)*(1.0-smoothstep(0.75,1.0,d)); c=vec3(1.0,0.05,0.025); } gl_FragColor=vec4(c*a*vK.x*(0.45+n),1.0); }' })
    const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.renderOrder = 2; o.layers.set(LAYER.NO_MIRROR); return o
  }
  /** drivers and passengers of the vehicles close by */
  private sit(e: Engine) {
    e.sitters.length = 0; for (const h of this.heroes) { if (h.seen !== this.frame) continue; const b = this.bodies.find((q) => q.id === h.body); if (!b) continue; const m = this.meta(b.kind); h.root.updateMatrixWorld()
      for (const [n, p] of Object.entries(m.points)) { if (!n.startsWith('seat_')) continue; const drv = n === 'seat_driver', me = !!b.mine && (this.auto ? n === this.mySeat : drv), i = Number(n.replace(/\D/g, '')) || 0; if (!drv && !me && (b.parked || hash3(b.id, i, 5) > (b.kind.startsWith('bus') ? 0.42 : 0.3))) continue; if (drv && !me && b.parked) continue; if (b.mine && !drv && !me && b.kind !== 'bus') continue; if (e.sitters.length > 26) break
        P.set(p[0], p[1], p[2]).applyMatrix4(h.root.matrixWorld); if (P.distanceTo(e.camera.position) > 26 || (me && this.view > 0)) continue; e.sitters.push({ id: b.id * 100 + i + (drv ? 99 : 0), x: P.x, y: P.y - 0.45, z: P.z, h: b.h + (Math.abs(p[0]) > 0.2 && /side/.test(n) ? 1.57 : 0), me, clip: drv ? 'drive' : 'sit' }) } }
  }
  // ------------------------------------------------------------------ getting in, driving, getting out
  private spots(e: Engine) {
    if (useStore.getState().riding) { e.spots.setLive([]); return } const out: Spot[] = [], p = e.player.pos
    for (const b of this.bodies) { const k = b.kind as Drivable; if (!DRIVE.includes(k) || Math.abs(b.v) > 0.6) continue; const S = SIZE[k], d = Math.hypot(b.x - p.x, b.z - p.z); if (d > S[0] / 2 + 3) continue; const f = (p.x - b.x) * Math.sin(b.h) - (p.z - b.z) * Math.cos(b.h), c = Math.max(-S[0] / 2, Math.min(S[0] / 2, f)); out.push({ id: 'ride' + b.id, x: b.x + Math.sin(b.h) * c, z: b.z - Math.cos(b.h) * c, r: S[1] / 2 + 1.7, text: k === 'bus' ? 'Climb aboard the bus' : k === 'cab' ? 'Take the cab' : 'Borrow the little green car', use: () => this.enter(b) }) }
    e.spots.setLive(out)
  }
  view = 0; auto = false; private mySeat = ''; private yaw = 0; private pitch = 0; private idle = 0; private dist = 1; private cams: string[] = []; private camP = new THREE.Vector3(); private started = false
  enter(b: Body) {
    const e = this.e, S = useStore.getState(), k = b.kind as Drivable; const i = this.parked.indexOf(b); if (i >= 0) this.parked.splice(i, 1)
    if (b.traffic) { this.traffic.remove(b.traffic); b.traffic = undefined } b.parked = false; b.mine = true; b.pose = newPose(b.x, b.z, b.h); b.id = this.uid++; this.mine = b; this.auto = false; this.view = 0; this.yaw = 0; this.pitch = -0.08; this.dist = 1; this.started = false
    const rank = (n: string) => (/driver/.test(n) ? 0 : /upper|top/.test(n) ? 1 : /front/.test(n) ? 2 : 3); this.cams = ['chase', ...Object.keys(this.meta(k).points).filter((n) => n.startsWith('cam_')).sort((x, y) => rank(x) - rank(y))]; const seats = Object.keys(this.meta(k).points).filter((n) => n.startsWith('seat_') && n !== 'seat_driver'); this.mySeat = seats[0] ?? 'seat_driver'
    e.glide(1.3); e.sound.play('car_door', b.x, b.z); if (k === 'bus') e.sound.play('bus_bell', b.x, b.z, 0.7); e.ride = { focus: new THREE.Vector3(b.x, 0, b.z), update: (dt) => this.drive(dt), camera: (c, dt) => this.camera(c, dt), leave: () => this.drop() }; S.set({ riding: k, prompt: null, speed: 0, auto: false })
  }
  /** let go of the vehicle where it stands */
  private drop() { const b = this.mine; if (!b) return; if (b.traffic) { const c = b.traffic; this.traffic.remove(c); b.traffic = undefined; this.byCar.delete(c.id) } b.mine = false; b.parked = true; b.v = 0; b.brake = 0; b.left = b.right = b.reverse = 0; if (b.pose) { b.pose.v = 0 } this.parked.push(b); this.mine = null; this.auto = false; this.e.sound.ctx.vehicle = null; useStore.getState().set({ riding: null, speed: 0, auto: false }) }
  private leave() {
    const b = this.mine!, e = this.e, S = useStore.getState(); if (Math.abs(b.v) > 1.2) { S.set({ toast: 'Slow down first, then step out' }); setTimeout(() => useStore.getState().set({ toast: null }), 1800); return }
    const m = this.meta(b.kind), d = m.points.door ?? [m.width / 2 + 0.6, 0, 0], out = (sx: number) => { const lx = -Math.cos(b.h), lz = -Math.sin(b.h); return e.walls.resolve(b.x + lx * d[0] * sx + Math.sin(b.h) * d[2], b.z + lz * d[0] * sx - Math.cos(b.h) * d[2], 0.34) }; let q = out(1); if (Math.hypot(q.x - b.x, q.z - b.z) < m.width / 2 + 0.25) q = out(-1); const h = b.h; this.drop(); e.ride = null; e.player.place(q.x, q.z, h); e.glide(1.1); e.sound.play('car_door', q.x, q.z)
  }
  private setAuto(on: boolean) {
    const b = this.mine!, S = useStore.getState(); if (on === this.auto) return
    if (on) { const c = this.traffic.adopt(b.kind, b.x, b.z, b.h, b.tint); if (!c) { S.set({ toast: 'Point it along the street first' }); setTimeout(() => useStore.getState().set({ toast: null }), 2200); return } c.v = Math.max(0, b.v); b.traffic = c; b.id = c.id; this.byCar.set(c.id, b); this.auto = true; const w = this.cams.findIndex((n) => /upper|top|passenger/.test(n)); if (w > 0) { this.view = w; this.yaw = 0; this.pitch = 0; this.e.glide(1.2) } }
    else { const c = b.traffic; if (c) this.traffic.remove(c); b.traffic = undefined; b.id = this.uid++; b.mine = true; const p = newPose(b.x, b.z, b.h); p.v = b.v; b.pose = p; this.auto = false; if (this.cams[this.view] !== 'chase') { this.view = Math.max(0, this.cams.indexOf('cam_driver')); this.e.glide(0.8) } }
    S.set({ auto: this.auto })
  }
  private drive(dt: number) {
    const e = this.e, b = this.mine!, I = e.input, S = useStore.getState(), st = S.settings, [lx, ly] = I.takeLook(); this.yaw += lx * 0.0022 * st.sensitivity; this.pitch = Math.max(-0.9, Math.min(0.7, this.pitch - ly * 0.002 * st.sensitivity * (st.invertY ? -1 : 1))); this.idle = Math.abs(lx) + Math.abs(ly) > 1 ? 0 : this.idle + dt; if (I.wheel) this.dist = Math.max(0.6, Math.min(1.9, this.dist + I.wheel * 0.1))
    if (I.hit('KeyC')) { this.view = (this.view + 1) % this.cams.length; this.yaw = 0; this.pitch = this.view ? 0 : -0.08; e.glide(0.55) } if (I.hit('KeyE')) { this.leave(); return } if (I.hit('KeyH')) e.sound.play(b.kind === 'bus' ? 'bus_bell' : 'taxi_horn', b.x, b.z); if (I.hit('KeyR')) this.setAuto(!this.auto)
    const go = -I.moveY, steer = I.moveX, hand = I.keys.has('Space'); if (this.auto && (Math.abs(go) > 0.2 || Math.abs(steer) > 0.2 || hand)) this.setAuto(false); if (this.view > 0 && !this.auto) { this.yaw = Math.max(-2.6, Math.min(2.6, this.yaw)); if (this.idle > 2.5 && Math.abs(b.v) > 2) this.yaw *= Math.exp(-dt * 1.5) } else if (this.view === 0 && this.idle > 1.6 && Math.abs(b.v) > 1.5) { this.yaw = Math.atan2(Math.sin(this.yaw), Math.cos(this.yaw)) * Math.exp(-dt * 1.8); this.pitch += (-0.08 - this.pitch) * (1 - Math.exp(-dt)) }
    if (!this.auto) {
      const s = SPECS[b.kind as Drivable], p = b.pose!; let clear = 1e9; const fx = Math.sin(p.h), fz = -Math.cos(p.h), reach = 5 + p.v * 1.6; e.crowd?.sim.around(p.x + fx * (s.len / 2 + reach / 2), p.z + fz * (s.len / 2 + reach / 2), reach / 2 + 2.5, (q) => { const dx = q.x - p.x, dz = q.z - p.z, f = dx * fx + dz * fz - s.len / 2, l = Math.abs(dx * -fz + dz * fx); if (f > -0.3 && l < s.wid / 2 + 0.55) { clear = Math.min(clear, Math.max(0, f - 0.3)); if (!q.fixed && p.v > 0.6) q.startle = 1.3 } })
      step(p, s, { go, steer, hand }, dt, e.walls, this.solidsFor(b), clear, e.floor(p.x + fx * s.len * 0.3, p.z + fz * s.len * 0.3) > 0.06); if (p.bump > 2.5 && !this.hit) { this.hit = true; e.sound.play('car_door', b.x, b.z, 0.8) } if (p.bump < 0.5) this.hit = false
      b.x = p.x; b.z = p.z; b.h = p.h; b.v = p.v; b.steer = p.steer; b.roll += p.v * dt; b.brake = p.braking ? 1 : 0; b.reverse = p.reversing ? 1 : 0; b.pitch += (Math.max(-0.03, Math.min(0.03, -p.along * 0.0045)) - b.pitch) * (1 - Math.exp(-dt * 8)); b.bank += (Math.max(-0.035, Math.min(0.035, -p.across * (b.kind === 'bus' ? 0.006 : 0.004))) - b.bank) * (1 - Math.exp(-dt * 6)); const yf = e.floor(b.x + fx * s.len * 0.32, b.z + fz * s.len * 0.32), yr = e.floor(b.x - fx * s.len * 0.32, b.z - fz * s.len * 0.32); b.y += ((yf + yr) / 2 - b.y) * (1 - Math.exp(-dt * 12)); b.left = steer < -0.5 && p.v > 0.5 && p.v < 7 ? 1 : 0; b.right = steer > 0.5 && p.v > 0.5 && p.v < 7 ? 1 : 0
    }
    e.ride!.focus.set(b.x, 0, b.z); e.player.pos.set(b.x, b.y, b.z); if (Math.abs(S.speed - b.v) > 0.2) S.set({ speed: b.v }); const kind = b.kind as Drivable, n = Math.abs(b.v) / SPECS[kind].top, gear = kind === 'bus' ? 3 : 4, g = Math.min(gear - 1, Math.floor(n * gear)); e.sound.ctx.vehicle = { kind, rpm01: Math.min(1, 0.12 + 0.75 * (n * gear - g) * (0.5 + 0.5 * Math.min(1, g + Math.max(0, go)))), speed: Math.abs(b.v), throttle: this.auto ? (b.brake ? 0 : 0.6) : Math.max(0, go), brake: b.brake, inside: this.view > 0 }
    if (!this.started && Math.abs(b.v) > 3) this.started = true
  }
  private hit = false
  private camera(c: THREE.PerspectiveCamera, dt: number) {
    const b = this.mine; if (!b) return; const m = this.meta(b.kind), cabin = this.heroes.some((h) => h.body === b.id), name = cabin ? this.cams[this.view]! : 'chase'; if (cabin && !this.cabin && this.view) this.e.glide(0.9); this.cabin = cabin; c.rotation.order = 'YXZ'; const fov = useStore.getState().settings.fov
    if (name === 'chase') { const big = b.kind === 'bus', D = (big ? 11.5 : b.kind === 'cab' ? 6.4 : 5) * this.dist, H = big ? 3.6 : 1.75, a = b.h + this.yaw, cp = Math.cos(this.pitch), fx = Math.sin(a) * cp, fz = -Math.cos(a) * cp, px = b.x, pz = b.z, py = H - 0.15 + b.y, free = this.e.walls.ray(px, pz, -Math.sin(a), Math.cos(a), D + 0.6) - 0.5, d = Math.max(big ? 6.2 : 3, Math.min(D, free)); this.camD += (d - this.camD) * (1 - Math.exp(-dt * (d < this.camD ? 14 : 3))); c.position.set(px - fx * this.camD, Math.max(0.4, py - Math.sin(this.pitch) * this.camD), pz - fz * this.camD); c.rotation.set(this.pitch, -a, 0) }
    else { const p = m.points[name]!; E3.set(b.pitch, Math.PI - b.h, b.bank); M.compose(P.set(b.x, b.y, b.z), Q.setFromEuler(E3), ONE); this.camP.set(p[0], p[1], p[2]).applyMatrix4(M); c.position.copy(this.camP); c.rotation.set(this.pitch + b.pitch * -0.5, -(b.h + this.yaw), b.bank * 0.5) }
    const f = fov + (this.view ? 6 : 2) + Math.min(6, Math.abs(b.v) * 0.45); if (Math.abs(c.fov - f) > 0.05) { c.fov += (f - c.fov) * (1 - Math.exp(-dt * 3)); c.updateProjectionMatrix() } c.updateMatrixWorld()
  }
  private camD = 8; /** is the detailed inside on show? */ private cabin = false
}
const M2 = new THREE.Matrix4(), Q2 = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0)
