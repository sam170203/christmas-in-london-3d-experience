import * as THREE from 'three'
import { useStore } from '@/store'
import type { Engine, Sitter, System } from '@/systems/engine'
import type { Spot } from '@/systems/interact'
import { LAYER } from '@/render/pipeline'
import { loadModel } from '@/render/models'
import { cityUniforms } from '@/render/cityMaterial'
import { roomLight } from '@/render/room'
import { dressModel } from '@/render/tri'
import { SHOPS } from '@/config/shops'
import { CollisionWorld, pointInRing } from '@/world/collide'
import { planBuilding, runPoint } from '@/world/layout'

/** a café on the map: its threshold, the way out (unit vector to the street) and its name */
export interface CafeDoor { x: number; z: number; nx: number; nz: number; name: string }
/** Every café in town has a door that opens. The room is one model, set down behind whichever door you walk through; the street outside its window is the real one. */
export function cafeDoors(e: Pick<Engine, 'city' | 'walls'>): CafeDoor[] {
  const out: CafeDoor[] = [], built = (x: number, z: number) => e.city.buildings.some((b) => Math.hypot(b.cx - x, b.cz - z) < b.radius + 1 && pointInRing(b.p, x, z))
  for (const b of e.city.buildings) {
    if (!b.chains.length) continue
    const p = planBuilding(b, e.city.streets)
    for (const s of p.shops) if (s.tag === 'cafe') {
      const r = p.runs[s.run]!, q = runPoint(r, (s.bay + s.door + 0.5) * r.bw), nx = -q.tz, nz = q.tx
      if ([0.5, 0.9, 1.3, 1.7].every((d) => !e.walls.resolve(q.x + nx * d, q.z + nz * d, 0.3).hit) && !built(q.x + nx * 1.3, q.z + nz * 1.3)) out.push({ x: q.x, z: q.z, nx, nz, name: SHOPS[s.sign]!.name })
    }
  }
  return out
}
const FLOOR = 0.13, W = 3.98, D = 10.95
/** furniture to walk round, in the room's own metres: x to the right as seen from the street door looking in is -x; z runs back from the street (0 to -11) */
const BLOCKS: [number, number, number, number][] = [[-4, -7.7, -3.42, -1.5], [1.7, -8.2, 4, -3.0], [0.85, -0.6, 3.9, -0.1], [-3.8, -0.75, -1.0, 0], [-1.0, -11, 1.0, -10.3], [-3.0, -11, -1.3, -10.6], [1.3, -11, 3.0, -10.6]]
const ROUND: [number, number, number][] = [[-0.55, -3.25, 0.4], [-0.35, -5.35, 0.4], [-0.6, -7.25, 0.4], [-3.1, -2.15, 0.36], [-3.1, -3.65, 0.36], [-3.1, -5.15, 0.36], [-3.1, -6.75, 0.36], [-3.0, -9.35, 0.95], [-1.05, -9.35, 0.42], [1.1, -9.3, 0.42], [0, -9.05, 0.3]]
interface Seat { id: string; x: number; z: number; y: number; /** direction faced, in the room: 0 = into the room, PI = the street */ h: number; text: string; at: [number, number]; look?: number }
const SEATS: Seat[] = [
  { id: 'window', x: 2.36, z: -0.86, y: 0.04, h: Math.PI, text: 'Sit in the window', at: [2.36, -1.25] },
  { id: 'fire', x: 0.92, z: -9.58, y: -0.24, h: -0.62, text: 'Sit by the fire', at: [0.85, -8.55] },
  { id: 'table', x: -3.6, z: -3.65, y: -0.2, h: 1.35, text: 'Take the corner table', at: [-2.0, -4.3] },
]
/** people already there: x, z, seat height, facing, who */
const GUESTS: [number, number, number, number][] = [[-3.66, -2.15, 0.0, 1.57], [-2.46, -2.17, 0.0, -1.57], [-3.66, -6.75, 0.0, 1.57], [0.05, -3.09, 0.0, -1.75], [-1.15, -3.41, 0.0, 1.4], [-1.02, -9.4, -0.02, -0.6]]
const LINES = ['Hot chocolate, with far too much cream. It is on the house tonight.', 'A mince pie, still warm. They will not let you pay for it.', 'A pot of tea for two. The second cup is in case someone joins you.', 'Gingerbread, shaped like a double-decker. It seems a shame to eat it. You eat it.']
export class Cafe implements System {
  readonly root = new THREE.Group(); private busy: Promise<void> | null = null; private ready = false; private here: CafeDoor | null = null; private room = new CollisionWorld(4); private sipped = 0; private tick = 0; private clink = 6; private flames: { value: number }[] = []
  private constructor(private base: string, readonly doors: CafeDoor[]) { this.root.name = 'cafe'; this.root.visible = false }
  static make(e: Engine, base: string) {
    const c = new Cafe(base, cafeDoors(e)); e.scene.add(c.root)
    for (const [i, d] of c.doors.entries()) e.spots.add({ id: 'cafe' + i, x: d.x + d.nx * 0.9, z: d.z + d.nz * 0.9, r: 1.7, text: `Step inside ${d.name}`, use: () => void c.enter(e, d) })
    return c
  }
  private load() {
    return (this.busy ??= (async () => {
      const dir = this.base + 'models/interiors/', meta = (await (await fetch(dir + 'cafe.json')).json()) as { model: string; lightmap: string; lightScale: number }
      const [g, t] = await Promise.all([loadModel(dir + meta.model), new THREE.TextureLoader().loadAsync(dir + meta.lightmap)]); t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4
      const o = dressModel(g.scene, { lightmap: t, lightScale: meta.lightScale * 0.5, room: true }); o.traverse((n) => { n.layers.set(LAYER.NO_MIRROR); n.renderOrder = 12; const f = ((n as THREE.Mesh).material as THREE.Material | undefined)?.userData.emit as { value: number } | undefined; if (f && /flame|fire|ember/.test(((n as THREE.Mesh).material as THREE.Material).name)) this.flames.push(f) }); this.root.add(o)
      // Behind these walls stand the plain insides of the real building. Wipe them from the depth buffer first, everywhere but through the windows.
      const s = new THREE.BufferGeometry(), v = [-W, W].flatMap((x) => [0, 3.42].flatMap((y) => [0, -D].flatMap((z) => [x, y, z]))); s.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); s.setIndex([0, 1, 3, 0, 3, 2, 4, 5, 7, 4, 7, 6, 0, 1, 5, 0, 5, 4, 2, 3, 7, 2, 7, 6, 1, 3, 7, 1, 7, 5])
      const m = new THREE.Mesh(s, new THREE.ShaderMaterial({ side: THREE.DoubleSide, colorWrite: false, depthFunc: THREE.AlwaysDepth, vertexShader: 'void main(){ gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }', fragmentShader: 'void main(){ gl_FragColor=vec4(0.0); gl_FragDepth=1.0; }' })); m.renderOrder = 11; m.frustumCulled = false; m.layers.set(LAYER.NO_MIRROR); this.root.add(m); this.ready = true
    })())
  }
  /** room metres to the map */
  private at(x: number, z: number): [number, number] { const d = this.here!; return [d.x + d.nz * x + d.nx * z, d.z - d.nx * x + d.nz * z] }
  /** compass heading of someone facing `h` in the room (0 = away from the street) */
  private face(h: number) { const d = this.here!; return Math.atan2(-d.nx, d.nz) + h }
  async enter(e: Engine, d: CafeDoor) {
    if (this.here) return; const S = useStore.getState; e.sound.play('shop_bell', d.x, d.z, 0.8); await e.curtain(true, 0.45)
    try { await this.load() } catch (err) { this.busy = null; console.warn('café', err); S().set({ toast: 'They are just closing. Try another door.' }); setTimeout(() => S().set({ toast: null }), 2600); await e.curtain(false, 0.5); return }
    this.here = d; this.root.position.set(d.x, FLOOR, d.z); this.root.rotation.y = Math.atan2(d.nx, d.nz); this.root.updateMatrixWorld(true); this.root.visible = true
    const w = (this.room = new CollisionWorld(4)), ring = (p: [number, number][]) => { for (let i = 0; i < p.length; i++) { const a = this.at(...p[i]!), b = this.at(...p[(i + 1) % p.length]!); w.addSegment(a[0], a[1], b[0], b[1]) } }
    ring([[-W, -0.12], [W, -0.12], [W, -D], [-W, -D]]); for (const [x0, z0, x1, z1] of BLOCKS) ring([[x0, z0], [x1, z0], [x1, z1], [x0, z1]]); for (const [x, z, r] of ROUND) w.addCircle(...this.at(x, z), r)
    const spot = (id: string, x: number, z: number, r: number, text: string, use: () => void): Spot => { const [px, pz] = this.at(x, z); return { id: 'cafe_' + id, x: px, z: pz, r, text, use } }
    e.spots.room = [
      spot('out', 0, -0.35, 1.0, 'Back out into the evening', () => void this.leave(e)),
      spot('counter', 1.3, -5.2, 1.3, 'Order something warm', () => { e.sound.play('cup_clink', ...this.at(2, -5.2)); S().set({ card: { id: 'cafe_order' + this.sipped, title: d.name, body: LINES[this.sipped++ % LINES.length]! } }) }),
      ...SEATS.map((s) => spot(s.id, s.at[0], s.at[1], 1.15, s.text, () => { const [x, z] = this.at(s.x, s.z), h = this.face(s.h); e.glide(1.2); e.player.seat = { x, y: FLOOR + s.y, z, heading: h }; e.player.yaw = h; e.player.pitch = s.id === 'window' ? 0.02 : -0.02; S().set({ seated: true }) })),
    ]
    e.indoors = d.name; e.player.walls = w; e.player.place(...this.at(0, -1.75), this.face(0)); cityUniforms.uHole.value.set(d.x, d.z, 5.2); if (e.crowd) e.crowd.draw.group.renderOrder = 13; roomLight.value.set(...this.at(0, -5.5), 1); e.sound.emitter('cafe', 'amb_cafe', ...this.point(0, 1.5, -6), 26, 0.9); e.sound.emitter('cafe_fire', 'chestnuts', ...this.point(0, 0.5, -10.6), 7, 0.7); e.guide.clear()
    await e.curtain(false, 0.9); if (S().discover('cafe')) S().set({ card: { id: 'cafe', title: d.name, body: 'Come in, come in. Shut the door behind you, you are letting the warm out.' } })
  }
  private point(x: number, y: number, z: number): [number, number, number] { const [a, b] = this.at(x, z); return [a, y, b] }
  /** put everything back as it was */
  close(e: Engine) { if (!this.here) return; e.spots.room = null; e.indoors = null; cityUniforms.uHole.value.z = 0; if (e.crowd) e.crowd.draw.group.renderOrder = 0; e.player.walls = e.walls; e.player.seat = null; this.root.visible = false; roomLight.value.z = 0; e.sound.silence('cafe'); e.sound.silence('cafe_fire'); this.here = null; useStore.getState().set({ seated: false }) }
  private async leave(e: Engine) { const d = this.here; if (!d) return; e.sound.play('shop_bell', d.x, d.z, 0.8); await e.curtain(true, 0.45); this.close(e); e.player.place(d.x + d.nx * 1.3, d.z + d.nz * 1.3, Math.atan2(d.nx, -d.nz)); await e.curtain(false, 0.8) }
  update(dt: number, e: Engine) {
    const p = e.focus
    if (!this.here) { if (!this.ready && !this.busy && (this.tick -= dt) < 0) { this.tick = 1; if (this.doors.some((d) => Math.hypot(d.x - p.x, d.z - p.z) < 14)) void this.load().catch(() => { this.busy = null }) } return }
    if (!e.indoors) { this.close(e); return }
    const t = e.time; for (const f of this.flames) f.value = 0.8 + 0.16 * Math.sin(t * 9.1) * Math.sin(t * 5.3 + 1) + 0.1 * Math.sin(t * 23.7) + 0.08 * Math.sin(t * 2.1)
    if ((this.clink -= dt) < 0) { this.clink = 5 + Math.random() * 9; e.sound.play('cup_clink', ...this.at(1.8, -6), 0.35) }
    GUESTS.forEach(([x, z, y, h], i) => { const [px, pz] = this.at(x, z); if (e.player.seat && Math.hypot(px - e.player.pos.x, pz - e.player.pos.z) < 0.7) return; e.sitters.push({ id: 9e6 + i + Math.round(Math.abs(this.here!.x)) * 10, x: px, y: FLOOR + y, z: pz, h: this.face(h), clip: 'sit' } satisfies Sitter) })
    const [bx, bz] = this.at(2.95, -5.0); e.sitters.push({ id: 9e6 + 9, x: bx, y: FLOOR, z: bz, h: this.face(-1.57), clip: 'sell' })
  }
}
