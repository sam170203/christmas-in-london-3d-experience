import * as THREE from 'three'
import { patchMaterial } from '@/render/globals'
import { LAYER } from '@/render/pipeline'
import { hash3 } from '@/world/random'
import { useStore } from '@/store'
import { CrowdPack, CrowdRenderer, type PersonState } from './crowd'
import { CrowdSim, type Act, type Person, type Scene } from './crowdSim'
import { portraitLight, ROOM_LIGHT_GLSL, roomLight } from '@/render/room'
import type { Engine, System } from './engine'
/** Winter wool, waxed cotton and denim: linear rgb */
const hex = (h: string) => { const c = new THREE.Color(h); return [c.r, c.g, c.b] as [number, number, number] }
const COATS = ['#22262e', '#2d3340', '#6d5a45', '#8a6f50', '#3a2a26', '#5b2430', '#25352d', '#4b4f55', '#15161a', '#7c7468', '#31415c', '#9a8f80', '#5a3a28'].map(hex)
const SCARVES = ['#7d2027', '#c9bda6', '#3c4f3f', '#8d8f93', '#b27a2e', '#28344d', '#5d2f45', '#d8d2c6'].map(hex), LEGS = ['#1d2431', '#16171a', '#2f2d2c', '#3a4252', '#4a4136'].map(hex), HAIR = ['#1a1310', '#2b1d15', '#4a3222', '#0f0d0d', '#7a5a38', '#8b8178', '#5a2e1a'].map(hex), SKIN = ['#e3b79a', '#d9a583', '#c48a64', '#9b6643', '#6f4630', '#4a2e20', '#efcbb2'].map(hex)
const CLIP: Record<Act, string[]> = { walk: ['walk_f'], run: ['run'], idle: ['idle_a', 'idle_b'], talk: ['talk_a', 'talk_b'], phone: ['photo', 'idle_b'], photo: ['photo'], pose: ['pose', 'wave'], look: ['look_up'], sing: ['sing'], play: ['violin'], sit: ['sit'], sell: ['talk_b', 'idle_a'], clap: ['drink', 'idle_b'], sax: ['sax'], wave: ['wave'] }
interface View { slot: number; clip: number; from: number; t: number; tFrom: number; mix: number; scale: number; seen: number; body: number }
/** Everyone on the pavement, the performers, and the visitor's own coat and hat. */
export class Crowd implements System {
  sim: CrowdSim; private view = new Map<number, View>(); private st: PersonState = {}; private frame = 0; private me = -1; private meV: View | null = null; private walkers: number[]; private first = true; private fr = new THREE.Frustum(); private pm = new THREE.Matrix4(); private pt = new THREE.Vector3(); private back = 0
  /** busier near the famous places */
  constructor(private pack: CrowdPack, readonly draw: CrowdRenderer, e: Engine, busy: (x: number, z: number) => number) {
    this.walkers = pack.characters.map((c, i) => (/^(player|choir|busker)/.test(c.id) ? -1 : i)).filter((i) => i >= 0)
    this.sim = new CrowdSim(e.graph, e.walls, busy, this.walkers.length, 85); this.me = draw.allocate('player')
  }
  static async make(e: Engine, base: string, busy: (x: number, z: number) => number, progress?: (f: number) => void) {
    const pack = await CrowdPack.load(base + 'models/people/', progress)
    const draw = new CrowdRenderer(pack, { max: 640, castShadow: false, receiveShadow: false, patch: (m) => patchMaterial(m, { key: 'crowd', fragmentPars: 'uniform vec3 uRoom; uniform float uFill;', uniforms: { uRoom: roomLight, uFill: portraitLight }, final: 'outgoingLight*=1.35;' + ROOM_LIGHT_GLSL }), layers: { main: LAYER.NO_MIRROR, mirror: LAYER.MIRROR_ONLY }, lodDistances: [e.qn === 'low' ? 3.2 : 8, e.qn === 'low' ? 16 : 28], far: 105, mirrorFar: 34 })
    e.scene.add(draw.group); return new Crowd(pack, draw, e, busy)
  }
  scenes(l: Scene[]) { this.sim.scenes.push(...l) }
  /** a character by name, for a scene's `who` (kept apart from the passers-by) */
  who(id: string) { return 1000 + this.pack.character(id) }
  private dress(p: Person): View | null {
    const c = p.who >= 1000 ? p.who - 1000 : this.walkers[p.who % this.walkers.length]!, slot = this.draw.allocate(c); if (slot < 0) return null
    const ch = this.pack.characters[c]!, h = (k: number) => hash3(p.id, k, 7), pick = <T,>(l: T[], k: number) => l[Math.floor(h(k) * l.length) % l.length]!, tints: PersonState['tints'] = {}
    if (p.who < 1000 || ch.id !== 'choir') { if (ch.recolour.includes('coat') && h(1) < 0.72) tints.coat = pick(COATS, 2); if (ch.recolour.includes('scarf') && h(3) < 0.8) tints.scarf = pick(SCARVES, 4); if (ch.recolour.includes('trousers')) tints.trousers = pick(LEGS, 5); if (ch.recolour.includes('hair') && h(6) < 0.6) tints.hair = pick(HAIR, 7); if (h(8) < 0.65) tints.skin = pick(SKIN, 9) }
    const bag = p.act === 'photo' || p.fixed ? null : p.bag < 0.16 ? 'bag_red' : p.bag < 0.36 ? 'bag_kraft' : p.bag < 0.41 ? 'present' : null
    this.draw.set(slot, { tints, propL: bag, propR: bag && p.bag > 0.3 && p.bag < 0.36 ? 'bag_kraft' : null }); const clip = this.clipFor(p, c); return { slot, clip, from: clip, t: h(10) * 6, tFrom: 0, mix: 1, scale: ch.archetype === 'child' ? 0.92 + h(11) * 0.14 : 0.95 + h(11) * 0.085, seen: 0, body: c }
  }
  private clipFor(p: { act: Act; id: number; lead?: number; bag?: number; who?: number }, body: number) {
    let l = CLIP[p.act]; const ch = this.pack.characters[body]!; if (p.act === 'walk') { if (p.lead !== undefined && p.lead >= 0) l = [ch.archetype === 'man' ? 'walk_couple' : 'walk_couple_b']; else l = [ch.archetype === 'man' ? 'walk_m' : (p.bag ?? 1) < 0.36 && ch.archetype === 'woman' ? 'walk_bags' : 'walk_f'] }
    return this.pack.clip(l[Math.floor(hash3(p.id, 21, 3) * l.length) % l.length]!)
  }
  private play(v: View, clip: number, dt: number, metres: number) { if (clip !== v.clip) { v.from = v.clip; v.tFrom = v.t; v.clip = clip; v.mix = 0 } const a = this.pack.clipInfo(v.body, v.clip), b = this.pack.clipInfo(v.body, v.from), run = (i: typeof a) => (i.speed ? metres / (i.speed * v.scale) : dt); v.t += run(a); v.tFrom += run(b); v.mix = Math.min(1, v.mix + dt * 3.6) }
  private put(v: View, x: number, y: number, z: number, h: number, visible = true) { const s = this.st, u = v.mix * v.mix * (3 - 2 * v.mix); s.x = x; s.y = y; s.z = z; s.yaw = Math.PI - h; s.scale = v.scale; s.clip = v.clip; s.time = v.t; s.clipB = v.from; s.timeB = v.tFrom; s.blend = 1 - u; s.visible = visible; this.draw.set(v.slot, s) }
  update(dt: number, e: Engine) {
    this.frame++; const S = useStore.getState(), f = e.focus, cam = e.camera, sim = this.sim, live = S.phase === 'playing' || S.phase === 'title' || S.phase === 'wish' || this.first, step = live ? Math.min(dt, 0.1) : 0; 
    cam.updateMatrixWorld(); this.fr.setFromProjectionMatrix(this.pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); const cx = cam.position.x, cz = cam.position.z, hidden = (x: number, z: number) => !this.fr.containsPoint(this.pt.set(x, 1, z)) || Math.hypot(x - cx, z - cz) > 70
    const jump = this.first || Math.hypot(f.x - this.lx, f.z - this.lz) > 60; if (jump) { for (const v of this.view.values()) this.draw.release(v.slot); this.view.clear(); sim.clear() } this.lx = f.x; this.lz = f.z
    if (step > 0 || jump) { const onFoot = !S.riding, want = Math.round(e.q.crowd * Math.min(1, 0.55 + 0.45 * this.density(f.x, f.z))); sim.update(step || 0.016, onFoot ? f.x : 1e6, onFoot ? f.z : 1e6, want, hidden, jump, f.x, f.z) } this.first = false
    const keep = S.riding || (S.view === 'third' && !e.player.seat) ? 2.1 : 0.2
    for (const p of sim.people) { let v = this.view.get(p.id); if (!v) { const n = this.dress(p); if (!n) continue; this.view.set(p.id, (v = n)) } const metres = p.act === 'walk' ? p.v * step : 0; this.play(v, this.clipFor(p.act === 'walk' && p.v > 2.4 ? { ...p, act: 'run' } : p.act === 'walk' && p.v < 0.12 ? { ...p, act: 'idle' } : p, v.body), step, metres); v.seen = this.frame
      if (p.act === 'photo') this.draw.set(v.slot, { propR: 'phone' }); else if (p.act === 'sing') this.draw.set(v.slot, { propL: 'songbook' }); else if (p.act === 'clap') this.draw.set(v.slot, { propR: 'cup' }); else if (p.act === 'sax') this.draw.set(v.slot, { propR: 'sax' }); else if (p.act === 'play') this.draw.set(v.slot, { propL: 'violin', propR: 'bow' })
      const y = p.y ?? e.floor(p.x, p.z); const near = (p.x - cx) ** 2 + (p.z - cz) ** 2; this.put(v, p.x, y, p.z, p.h, near > keep); if ((p.x - cx) ** 2 + (p.z - cz) ** 2 < 6000) e.shadows.add(p.x, y, p.z, p.h, 0.1, 0.08, 0.3, 0.72) }
    for (const [id, v] of this.view) if (id >= 0 && v.seen !== this.frame) { this.draw.release(v.slot); this.view.delete(id) }
    for (const q of e.sitters) { if (q.me) continue; const id = -1 - q.id; let v = this.view.get(id); if (!v) { const n = this.dress({ id, who: Math.floor(hash3(q.id, 3, 9) * this.walkers.length), act: 'sit', bag: 1, fixed: true } as Person); if (!n) continue; this.view.set(id, (v = n)) } v.seen = this.frame; this.play(v, this.pack.clip(q.clip), step, 0); this.put(v, q.x, q.y, q.z, q.h) }
    for (const [id, v] of this.view) if (id < 0 && v.seen !== this.frame) { this.draw.release(v.slot); this.view.delete(id) }
    this.visitor(dt, e); this.draw.commit(cam, 0.6)
  }
  private lx = 1e9; private lz = 1e9; density: (x: number, z: number) => number = () => 1
  private visitor(dt: number, e: Engine) {
    const p = e.player, S = useStore.getState(), body = this.pack.character('player'); if (!this.meV) this.meV = { slot: this.me, clip: this.pack.clip('idle_a'), from: this.pack.clip('idle_a'), t: 0, tFrom: 0, mix: 1, scale: 0.94, seen: 0, body }
    const mine = e.sitters.find((q) => q.me); if (mine) { this.play(this.meV, this.pack.clip(mine.clip), Math.min(dt, 0.1), 0); this.put(this.meV, mine.x, mine.y, mine.z, mine.h, !e.director); return }
    this.back = p.gait === 'idle' ? this.back + dt : 0; this.draw.set(this.me, { propR: this.holding }); const act = p.act ?? (p.seat ? 'sit' : p.gait === 'run' ? 'run' : p.gait === 'walk' ? 'walk_f' : this.back > 14 && Math.floor(this.back / 9) % 2 ? (this.holding === 'cup' ? 'drink' : 'look_up') : 'idle_a')
    this.play(this.meV, this.pack.clip(act), Math.min(dt, 0.1), p.speed * Math.min(dt, 0.1)); const show = S.phase === 'wish' || (!e.director && !S.riding && !e.indoors && p.bodyVisible); this.put(this.meV, p.pos.x, p.pos.y, p.pos.z, p.heading, show); if (show) e.shadows.add(p.pos.x, p.pos.y, p.pos.z, p.heading, 0.1, 0.08, 0.3, 0.75)
  }
  /** what the visitor has in their hand */
  holding: 'cup' | 'bag_red' | 'bag_kraft' | 'present' | null = null
  dispose() { this.draw.dispose() }
}
