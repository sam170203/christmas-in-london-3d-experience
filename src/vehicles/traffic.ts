/** London traffic: keeps left, stops at red, waits for people. Pure simulation; Fleet.ts draws it. */
import { buildLanes, connector, livelyLanes, sample, type Lane } from '@/world/lanes'
import type { City } from '@/world/city'
import { signalPhase } from './signals'
import { mulberry, type Rand } from '@/world/random'
export type Kind = 'bus' | 'bus_modern' | 'cab' | 'car' | 'saloon' | 'hatch' | 'suv' | 'van' | 'bicycle' | 'pedicab'
export const SIZE: Record<Kind, [len: number, wid: number]> = { bus: [9.2, 2.5], bus_modern: [10.6, 2.55], cab: [4.7, 1.85], car: [3.8, 1.7], saloon: [4.7, 1.85], hatch: [4.1, 1.78], suv: [4.7, 1.95], van: [5.6, 2.0], bicycle: [1.8, 0.6], pedicab: [2.8, 1.2] }
export interface Vehicle { id: number; kind: Kind; x: number; z: number; hx: number; hz: number; v: number; steer: number; brake: number; left: number; right: number; roll: number; tint: number; lane: number; s: number; next: number; con: ReturnType<typeof connector> | null; off: number; still: number; dwell: number; served: number; mood: number; /** the visitor sits in this one: never let it vanish */ mine?: boolean }
/** anything a driver must not hit; parked ones may be passed */
export interface Obstacle { x: number; z: number; r: number; parked?: boolean }
interface Stop { s: number; x: number; z: number; ns: boolean }
const MIX: [Kind, number][] = [['bus', 0.2], ['bus_modern', 0.05], ['cab', 0.33], ['saloon', 0.12], ['hatch', 0.12], ['suv', 0.07], ['van', 0.06], ['bicycle', 0.04], ['pedicab', 0.01]]
export class Traffic {
  readonly lanes: Lane[]; readonly ok: Uint8Array; readonly cars: Vehicle[] = []; private stops: Stop[][]; private busStops: number[][]; private rnd: Rand = mulberry(77); private uid = 0; obstacles: Obstacle[] = []
  constructor(city: Pick<City, 'roads' | 'crossings' | 'points'>, private available: Kind[] = Object.keys(SIZE) as Kind[]) {
    this.lanes = buildLanes(city); this.ok = livelyLanes(this.lanes); this.stops = this.lanes.map(() => []); this.busStops = this.lanes.map(() => [])
    this.lanes.forEach((l, i) => { if (!this.ok[i]) return
      for (const [x, z, , w] of city.crossings) { if (w < 5.5) continue; const q = this.project(l, x, z); if (q && q[1] < w * 0.5 && q[0] > 4) this.stops[i]!.push({ s: q[0] - 3.4, x, z, ns: Math.abs(q[2]) < Math.abs(q[3]) }) } this.stops[i]!.sort((a, b) => a.s - b.s)
      if (l.main) for (const [x, z] of city.points.bus_stop ?? []) { const q = this.project(l, x, z); if (q && q[1] < 6 && q[4] > 0 && q[0] > 8 && q[0] < l.len - 4) this.busStops[i]!.push(q[0]) } })
  }
  /** [s, |lateral|, hx, hz, lateral (+ = left)] of a point next to a lane */
  private project(l: Lane, x: number, z: number): [number, number, number, number, number] | null { let b: [number, number, number, number, number] | null = null; for (let i = 0; i < l.cum.length - 1; i++) { const ax = l.p[i * 2]!, az = l.p[i * 2 + 1]!, ex = l.p[i * 2 + 2]! - ax, ez = l.p[i * 2 + 3]! - az, L = Math.hypot(ex, ez) || 1, t = ((x - ax) * ex + (z - az) * ez) / L; if (t < 0 || t > L) continue; const lat = ((x - ax) * ez - (z - az) * ex) / L; if (!b || Math.abs(lat) < b[1]) b = [l.cum[i]! + t, Math.abs(lat), ex / L, ez / L, lat] } return b }
  private spawn(px: number, pz: number, r0: number, r1: number): boolean {
    for (let k = 0; k < 40; k++) {
      const i = Math.floor(this.rnd() * this.lanes.length), l = this.lanes[i]!; if (!this.ok[i] || l.len < 8 || (!l.main && this.rnd() < 0.55)) continue
      const s = this.rnd() * l.len, [x, z, hx, hz] = sample(l, s), d = Math.hypot(x - px, z - pz); if (d < r0 || d > r1) continue
      let q = this.rnd(), kind: Kind = 'cab'; for (const [m, w] of MIX) { if (q < w) { kind = m; break } q -= w } if (!this.available.includes(kind)) kind = this.available.includes('cab') ? 'cab' : this.available[0]!; if (kind.startsWith('bus') && !(l.main && l.width > 5)) kind = 'cab'
      if (this.cars.some((c) => Math.hypot(c.x - x, c.z - z) < (SIZE[c.kind][0] + SIZE[kind][0]) / 2 + 5)) continue
      this.cars.push({ id: this.uid++, kind, x, z, hx, hz, v: l.speed * 0.6, steer: 0, brake: 0, left: 0, right: 0, roll: 0, tint: this.rnd(), lane: i, s, next: -1, con: null, off: 0, still: 0, dwell: 0, served: -1, mood: 0.85 + this.rnd() * 0.25 }); return true
    } return false
  }
  /** hand a vehicle to the traffic: it joins the nearest lane that goes its way */
  adopt(kind: Kind, x: number, z: number, h: number, tint: number): Vehicle | null {
    let b = -1, bs = 0, bd = 16; const hx = Math.sin(h), hz = -Math.cos(h); this.lanes.forEach((l, i) => { if (!this.ok[i] || (kind.startsWith('bus') && l.width < 5)) return; const q = this.project(l, x, z); if (!q || q[2] * hx + q[3] * hz < 0.2) return; const d = q[1] + (1 - (q[2] * hx + q[3] * hz)) * 6; if (d < bd) { bd = d; b = i; bs = q[0] } })
    if (b < 0) return null; const [, , ux, uz] = sample(this.lanes[b]!, bs), [px, pz] = sample(this.lanes[b]!, bs), off = -((x - px) * uz - (z - pz) * ux); const c: Vehicle = { id: this.uid++, kind, x, z, hx, hz, v: 0, steer: 0, brake: 0, left: 0, right: 0, roll: 0, tint, lane: b, s: bs, next: -1, con: null, off, still: 0, dwell: 0, served: -1, mood: 0.95, mine: true }; this.cars.push(c); return c
  }
  remove(c: Vehicle) { const i = this.cars.indexOf(c); if (i >= 0) this.cars.splice(i, 1) }
  /** a point at the kerb beside the nearest street, and the heading of its traffic */
  kerbside(x: number, z: number, most = 260, wide = 5.2): { x: number; z: number; h: number; lane: number; s: number } | null {
    let r: { x: number; z: number; h: number; lane: number; s: number } | null = null, bd = most; this.lanes.forEach((l, i) => { if (!this.ok[i] || l.width < wide || l.len < 24) return; for (let s = 9; s < l.len - 11; s += 4) { const [px, pz, ux, uz] = sample(l, s), d = Math.hypot(px - x, pz - z); if (d < bd && !this.stops[i]!.some((q) => q.s > s - 6 && q.s < s + 14)) { bd = d; r = { x: px, z: pz, h: Math.atan2(ux, -uz), lane: i, s } } } }); return r
  }
  private choose(c: Vehicle) { const n = this.lanes[c.lane]!.next.filter((j) => this.ok[j]), bus = c.kind.startsWith('bus'), m = bus ? n.filter((j) => this.lanes[j]!.main && this.lanes[j]!.width > 5) : n, l = m.length ? m : n; c.next = l.length ? l[Math.floor(this.rnd() * l.length)]! : -1; c.con = c.next >= 0 ? connector(this.lanes[c.lane]!, this.lanes[c.next]!) : null }
  /** red for traffic heading along this axis? */
  red(s: Stop, t: number) { const p = signalPhase(s.x, s.z, s.ns, t); return p < 0.52 || p > 0.955 }
  update(dt: number, t: number, px: number, pz: number, want: number, near = 150, first = false) {
    for (let i = this.cars.length - 1; i >= 0; i--) { const c = this.cars[i]!, d = Math.hypot(c.x - px, c.z - pz); if (!c.mine && (d > near * 1.25 || (c.still > 30 && d > 45))) this.cars.splice(i, 1) }
    for (let k = first ? want * 3 : 1; k > 0 && this.cars.length < want; k--) this.spawn(px, pz, first ? 12 : near * 0.62, near * 1.1); for (let i = this.cars.length - 1; i >= 0 && this.cars.length > want; i--) if (!this.cars[i]!.mine) this.cars.splice(i, 1)
    for (const c of this.cars) this.drive(c, dt, t)
  }
  private drive(c: Vehicle, dt: number, t: number) {
    const l = this.lanes[c.lane]!, [L, W] = SIZE[c.kind]; if (c.next < 0) this.choose(c); let want = l.speed * c.mood * (c.kind === 'bicycle' ? 0.6 : c.kind === 'pedicab' ? 0.45 : 1); const left = l.len - c.s, bend = c.con ? l.p.length && c.next >= 0 ? this.turn(c) : 0 : 0
    // slow for the corner
    if (Math.abs(bend) > 0.35) { const vc = c.kind.startsWith('bus') ? 3.4 : 4.4, d = Math.max(0, left); want = Math.min(want, Math.sqrt(vc * vc + 2 * 1.8 * d)) }
    const sig = Math.abs(bend) > 0.5 && left < 26; c.left = sig && bend > 0 ? 1 : 0; c.right = sig && bend < 0 ? 1 : 0
    let gap = 1e9, pass = false
    if (c.s < l.len) for (const s of this.stops[c.lane]!) { const d = s.s - c.s - L / 2; if (d > -1.2 && d < 40 && this.red(s, t)) { gap = Math.min(gap, Math.max(0, d) + 1.6); break } }
    if (c.kind.startsWith('bus') && c.s < l.len) { for (const s of this.busStops[c.lane]!) { const d = s - c.s - L / 2, key = c.lane * 1000 + Math.round(s); if (d > -2 && d < 30 && c.served !== key) { gap = Math.min(gap, Math.max(0, d) + 1.6); c.left = 1; if (d < 1.6 && c.v < 0.3) { c.dwell += dt; if (c.dwell > 7 + c.tint * 6) { c.served = key; c.dwell = 0 } } } } }
    const see = (x: number, z: number, r: number, len: number, v: number, parked: boolean, hx = 0, hz = 0) => { const dx = x - c.x, dz = z - c.z, f = dx * c.hx + dz * c.hz; if (f < 0.2 || f > 32) return; const lat = dx * c.hz - dz * c.hx, w = W / 2 + r + 0.3; if (Math.abs(lat) > w + (f > 14 ? -0.2 : 0)) return; const op = hx * c.hx + hz * c.hz; if (op < -0.5 && Math.abs(lat) > r + 0.4) return; if (parked && f < 24) pass = true; const g = f - L / 2 - len / 2; if (parked && Math.abs(c.off) > 1.6 && Math.abs(lat) > W / 2 + r - 0.35) return; gap = Math.min(gap, Math.max(0, g) + v * 0.9) }
    for (const o of this.cars) if (o !== c && !(c.still > 12 && o.id > c.id)) see(o.x, o.z, SIZE[o.kind][1] / 2, SIZE[o.kind][0], o.v, false, o.hx, o.hz)
    for (const o of this.obstacles) see(o.x, o.z, o.r, o.r * 2, 0, !!o.parked)
    const room = Math.max(0, gap - 2.4); want = Math.min(want, Math.sqrt(2 * 2.4 * room)); if (room < 0.15) want = 0
    c.off += ((pass ? -2.5 : 0) - c.off) * Math.min(1, dt * (pass ? 1.1 : 0.45))
    const a = Math.max(-6.5, Math.min(c.kind.startsWith('bus') ? 1.1 : 1.9, (want - c.v) * 1.8)); c.v = Math.max(0, c.v + a * dt); if (want === 0 && c.v < 0.25) c.v = 0; c.brake = a < -0.5 || c.v < 0.1 ? 1 : 0; c.still = c.v < 0.15 ? c.still + dt : 0
    c.s += c.v * dt; c.roll += c.v * dt; let q: [number, number, number, number]
    if (c.s <= l.len) q = sample(l, c.s); else if (c.con) { const o = c.s - l.len; if (o >= c.con.len) { c.lane = c.next; c.s = o - c.con.len; c.next = -1; c.con = null; this.choose(c); q = sample(this.lanes[c.lane]!, c.s) } else q = sample(c.con, o) } else { c.still = 99; q = sample(l, l.len) }
    const tx = q[0] + q[3] * c.off, tz = q[1] - q[2] * c.off, k = Math.min(1, dt * (1.2 + c.v * 0.55)); let hx = c.hx + (q[2] - c.hx) * k, hz = c.hz + (q[3] - c.hz) * k; const n = Math.hypot(hx, hz) || 1; hx /= n; hz /= n; c.steer = Math.max(-0.6, Math.min(0.6, ((c.hx * hz - c.hz * hx) / (dt * Math.max(c.v, 0.8) || 1)) * 2.7)); if (c.v > 0.02) { c.hx = hx; c.hz = hz } c.x = tx; c.z = tz
  }
  /** signed sharpness of the coming turn: + = left */
  private turn(c: Vehicle) { const a = this.lanes[c.lane]!, b = this.lanes[c.next]!, [, , x, z] = sample(a, a.len), [, , u, v] = sample(b, Math.min(3, b.len)); return -(x * v - z * u) }
}
