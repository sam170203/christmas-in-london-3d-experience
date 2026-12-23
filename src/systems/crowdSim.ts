/** Who is out tonight: walkers, couples, friends stopped to talk, people taking photographs. Pure simulation; Crowd.ts draws it. */
import type { PathGraph } from '@/world/graph'
import type { CollisionWorld } from '@/world/collide'
import { mulberry, type Rand } from '@/world/random'
export type Act = 'walk' | 'run' | 'idle' | 'talk' | 'phone' | 'photo' | 'pose' | 'look' | 'sing' | 'play' | 'sit' | 'sell' | 'clap' | 'sax' | 'wave'
export interface Person { id: number; who: number; act: Act; x: number; z: number; h: number; v: number; pace: number; phase: number; a: number; b: number; t: number; off: number; want: number; lead: number; side: number; wait: number; bag: number; fixed: boolean; startle: number; born: number; /** set when not on the ground (a bench, a stage) */ y?: number }
/** a little scene that always happens in the same place */
export interface Scene { x: number; z: number; h: number; act: Act; who?: number; y?: number; bag?: number }
export class CrowdSim {
  readonly people: Person[] = []; private rnd: Rand = mulberry(2026); private uid = 0; private cell = new Map<number, Person[]>(); private edges: { a: number; b: number; len: number; w: number }[] = []; private cum: number[] = []; private ex = 1e9; private ez = 1e9; scenes: Scene[] = []; private placed = new Set<number>()
  /** is a vehicle about to pass this point? */
  danger: (x: number, z: number) => boolean = () => false
  constructor(private g: PathGraph, private walls: CollisionWorld, private busy: (x: number, z: number) => number, private variants: number, readonly R = 85) {}
  private refresh(x: number, z: number) { this.ex = x; this.ez = z; this.edges = []; this.cum = []; let c = 0; for (const a of this.g.near(x, z, this.R)) for (const e of this.g.adj[a]!) if (e.to > a && !e.crossing && e.len > 1.5 && Math.hypot(this.g.x[e.to]! - x, this.g.z[e.to]! - z) < this.R * 1.2) { const m = (this.g.x[a]! + this.g.x[e.to]!) / 2, n = (this.g.z[a]! + this.g.z[e.to]!) / 2; c += (e.len * Math.min(3, e.w + 0.4) * this.busy(m, n)) / (0.55 + (Math.hypot(m - x, n - z) / 38) ** 2); this.edges.push({ a, b: e.to, len: e.len, w: e.w }); this.cum.push(c) } }
  private pick(px: number, pz: number, r0: number, hidden: (x: number, z: number) => boolean): { a: number; b: number; t: number; w: number; x: number; z: number } | null { const T = this.cum[this.cum.length - 1]; if (!T) return null; for (let k = 0; k < 14; k++) { const q = this.rnd() * T; let lo = 0, hi = this.cum.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (this.cum[m]! < q) lo = m + 1; else hi = m } const e = this.edges[lo]!, t = this.rnd() * e.len, x = this.g.x[e.a]! + ((this.g.x[e.b]! - this.g.x[e.a]!) * t) / e.len, z = this.g.z[e.a]! + ((this.g.z[e.b]! - this.g.z[e.a]!) * t) / e.len, d = Math.hypot(x - px, z - pz); if (d > this.R || d < r0 || (d < 48 && r0 > 3 && !hidden(x, z))) continue; const s = this.rnd() < 0.5; return s ? { a: e.a, b: e.b, t, w: e.w, x, z } : { a: e.b, b: e.a, t: e.len - t, w: e.w, x, z } } return null }
  private make(o: Partial<Person>): Person { const p: Person = { id: this.uid++, who: Math.floor(this.rnd() * this.variants), act: 'walk', x: 0, z: 0, h: 0, v: 0, pace: 1.02 + this.rnd() * 0.55, phase: this.rnd(), a: -1, b: -1, t: 0, off: 0, want: 0, lead: -1, side: 0, wait: 0, bag: this.rnd(), fixed: false, startle: 0, born: 0, ...o }; this.people.push(p); return p }
  private spawn(px: number, pz: number, r0: number, hidden: (x: number, z: number) => boolean) {
    const e = this.pick(px, pz, r0, hidden); if (!e) return; const w = Math.min(3.2, e.w), off = (this.rnd() - 0.5) * w, dx = this.g.x[e.b]! - this.g.x[e.a]!, dz = this.g.z[e.b]! - this.g.z[e.a]!, l = Math.hypot(dx, dz) || 1, h = Math.atan2(dx, -dz), nx = -dz / l, nz = dx / l, r = this.rnd(), start = this.walls.sweep(e.x, e.z, nx * off, nz * off, 0.3), x = start.x, z = start.z, two = (act: Act, b: Act, gap: number, turn = 0) => { const a = h + turn, sx = Math.sin(a) * gap * 0.5, sz = -Math.cos(a) * gap * 0.5, c = this.walls.sweep(x, z, sx, sz, 0.35), d = this.walls.sweep(x, z, -sx, -sz, 0.35), face = Math.atan2(d.x - c.x, -(d.z - c.z)); this.make({ act, x: c.x, z: c.z, h: face, wait: 30 + this.rnd() * 60, a: e.a, b: e.b, t: e.t, off }); this.make({ act: b, x: d.x, z: d.z, h: face + Math.PI, wait: 1e9, a: e.b, b: e.a, t: l - e.t, off: -off }) }
    if (r < 0.10 && w > 1.2) { two('talk', this.rnd() < 0.6 ? 'talk' : 'idle', 0.95, this.rnd() * 6.28); if (this.rnd() < 0.35) { const p = this.people[this.people.length - 1]!, o = this.people[this.people.length - 2]!, mx = (p.x + o.x) / 2, mz = (p.z + o.z) / 2, q = this.walls.sweep(mx, mz, -Math.cos(o.h) * 0.85, -Math.sin(o.h) * 0.85, 0.35); this.make({ act: 'idle', x: q.x, z: q.z, h: Math.atan2(mx - q.x, -(mz - q.z)), wait: 60, a: e.a, b: e.b, t: e.t, off }) } return }
    if (r < 0.16 && w > 1.2) { two('photo', 'pose', 2.7); return }
    if (r < 0.21) { const q = this.walls.resolve(x, z, 0.4); this.make({ act: this.rnd() < 0.5 ? 'phone' : 'look', x: q.x, z: q.z, h: h + (this.rnd() - 0.5) * 3, wait: 14 + this.rnd() * 40, a: e.a, b: e.b, t: e.t, off }); return }
    const p = this.make({ x, z, h, a: e.a, b: e.b, t: e.t, off, want: off }); p.v = p.pace
    if (r < 0.52) { const s = this.rnd() < 0.5 ? 1 : -1, mate = this.walls.sweep(x, z, nx * 0.62 * s, nz * 0.62 * s, 0.24), c = this.make({ x: mate.x, z: mate.z, h, a: e.a, b: e.b, t: e.t, off, lead: p.id, side: 0.62 * s, pace: p.pace }); c.v = p.v }
  }
  private hash() { this.cell.clear(); for (const p of this.people) { const k = Math.floor(p.x / 2) * 65536 + Math.floor(p.z / 2), l = this.cell.get(k); if (l) l.push(p); else this.cell.set(k, [p]) } }
  around(x: number, z: number, r: number, f: (p: Person, d: number) => void) { for (let i = Math.floor((x - r) / 2); i <= Math.floor((x + r) / 2); i++) for (let j = Math.floor((z - r) / 2); j <= Math.floor((z + r) / 2); j++) for (const p of this.cell.get(i * 65536 + j) ?? []) { const d = Math.hypot(p.x - x, p.z - z); if (d < r) f(p, d) } }
  private next(p: Person): boolean {
    const g = this.g, es = g.adj[p.b]!, dx = g.x[p.b]! - g.x[p.a]!, dz = g.z[p.b]! - g.z[p.a]!, l = Math.hypot(dx, dz) || 1; let best = -1, bs = -1e9, cr = false
    for (const e of es) { if (e.to === p.a && es.length > 1) continue; const ex = g.x[e.to]! - g.x[p.b]!, ez = g.z[e.to]! - g.z[p.b]!, m = Math.hypot(ex, ez) || 1, dot = (dx * ex + dz * ez) / (l * m); let s = dot * 1.1 + this.rnd() * 1.5 + Math.min(0.5, e.w * 0.12); if (e.crossing) s -= 1.1; if (e.len < 2) s -= 0.2; if (s > bs) { bs = s; best = e.to; cr = e.crossing } }
    if (best < 0) return false; if (cr && this.danger((g.x[p.b]! + g.x[best]!) / 2, (g.z[p.b]! + g.z[best]!) / 2)) { p.wait = 0.8 + this.rnd(); return true }
    p.a = p.b; p.b = best; p.t = 0; const e = g.adj[p.a]!.find((q) => q.to === best); p.want = Math.max(-1.6, Math.min(1.6, (this.rnd() - 0.5) * Math.min(3.2, e?.w ?? 1))); return true
  }
  /** `hidden(x,z)`: may someone appear there unseen? */
  clear() { this.people.length = 0; this.placed.clear(); this.ex = 1e9 }
  update(dt: number, px: number, pz: number, want: number, hidden: (x: number, z: number) => boolean, first = false, cx = px, cz = pz) {
    if (Math.hypot(cx - this.ex, cz - this.ez) > 9) this.refresh(cx, cz)
    this.scenes.forEach((s, i) => { const d = Math.hypot(s.x - cx, s.z - cz); if (d < this.R + 6 && !this.placed.has(i)) { this.placed.add(i); this.make({ act: s.act, x: s.x, z: s.z, h: s.h, fixed: true, wait: 1e9, side: i, ...(s.who === undefined ? {} : { who: s.who }), ...(s.y === undefined ? {} : { y: s.y }), ...(s.bag === undefined ? {} : { bag: s.bag }) }) } })
    for (let i = this.people.length - 1; i >= 0; i--) { const p = this.people[i]!, d = Math.hypot(p.x - cx, p.z - cz); if (d > this.R * 1.22) { if (p.fixed) this.placed.delete(p.side); this.people.splice(i, 1) } }
    let extra = this.people.length - want; for (let i = this.people.length - 1; i >= 0 && extra > 0; i--) { const p = this.people[i]!; if (!p.fixed && hidden(p.x, p.z)) { this.people.splice(i, 1); extra-- } }
    for (let k = first ? want * 2 : 3; k > 0 && this.people.length < want; k--) this.spawn(cx, cz, first ? 3 : 14, hidden)
    this.hash(); const by = new Map<number, Person>(); for (const p of this.people) by.set(p.id, p)
    for (const p of this.people) {
      p.born += dt; if (p.fixed) { p.phase += dt; continue }
      if (p.startle > 0) p.startle -= dt
      if (p.act !== 'walk') { p.phase += dt; p.v = 0; p.wait -= dt; if (p.startle > 0 || (p.wait <= 0 && p.a >= 0)) { p.act = 'walk'; p.lead = -1; for (const o of this.people) if (o !== p && !o.fixed && o.act !== 'walk' && Math.hypot(o.x - p.x, o.z - p.z) < 3.4) o.wait = Math.min(o.wait, this.rnd() * 1.5) } else continue }
      const L = p.lead >= 0 ? by.get(p.lead) : undefined; if (p.lead >= 0 && (!L || L.act !== 'walk')) p.lead = -1
      const g = this.g, ax = g.x[p.a]!, az = g.z[p.a]!, ex = g.x[p.b]! - ax, ez = g.z[p.b]! - az, l = Math.hypot(ex, ez) || 1, ux = ex / l, uz = ez / l; let tx: number, tz: number, sp = p.pace
      if (L) { const c = Math.cos(L.h), s = Math.sin(L.h); tx = L.x + c * p.side + s * 1.6; tz = L.z + s * p.side - c * 1.6; const lag = (L.x - p.x) * s - (L.z - p.z) * c; sp = Math.max(0, L.v + lag * 1.2); p.a = L.a; p.b = L.b; p.t = L.t }
      else {
        p.t = (p.x - ax) * ux + (p.z - az) * uz; if (p.wait > 0) { p.wait -= dt; sp = 0 } if (p.t > l - 0.9 && !(p.wait > 0) && !this.next(p)) { const o = p.a; p.a = p.b; p.b = o }
        p.off += (p.want - p.off) * Math.min(1, dt * 0.7); const q = Math.min(l, p.t + 2.2); tx = ax + ux * q - uz * p.off; tz = az + uz * q + ux * p.off
        if (p.t < -1.5 || Math.abs((p.x - ax) * uz - (p.z - az) * ux) > 5) { tx = ax; tz = az }
      }
      if (p.startle > 0) sp = 3.1
      let dx = tx - p.x, dz = tz - p.z; const m = Math.hypot(dx, dz) || 1; dx /= m; dz /= m
      // step round whoever is in the way; keep left when meeting head-on
      this.around(p.x, p.z, 1.5, (o, d) => { if (o === p || o.id === p.lead || o.lead === p.id || d < 0.01) return; const rx = (o.x - p.x) / d, rz = (o.z - p.z) / d, f = rx * dx + rz * dz; if (d < 0.62) { dx -= rx * 0.9; dz -= rz * 0.9 } else if (f > 0.35) { const s = rx * dz - rz * dx > -0.12 ? -1 : 1, k = 0.75 * (1.5 - d); dx += dz * -s * k * -1; dz += -dx * -s * k * -1; if (f > 0.85 && d < 1 && o.v < p.v) sp *= 0.55 } })
      { const rx = px - p.x, rz = pz - p.z, d = Math.hypot(rx, rz); if (d < 1.7 && d > 0.01) { const f = (rx * dx + rz * dz) / d; if (d < 0.7) { dx -= (rx / d) * 1.2; dz -= (rz / d) * 1.2 } else if (f > 0.2) { const s = (rx * dz - rz * dx) / d > 0 ? 1 : -1, k = 1.0 * (1.7 - d); dx += -dz * -s * k; dz += dx * -s * k } } }
      const n = Math.hypot(dx, dz) || 1, wh = Math.atan2(dx / n, -dz / n); let dh = wh - p.h; dh = Math.atan2(Math.sin(dh), Math.cos(dh)); if (sp > 0.05) p.h += dh * Math.min(1, dt * 4.5); p.v += (sp * Math.max(0.25, Math.cos(dh)) - p.v) * Math.min(1, dt * 4)
      const c = this.walls.sweep(p.x, p.z, Math.sin(p.h) * p.v * dt, -Math.cos(p.h) * p.v * dt, 0.24), x = c.x, z = c.z; if (c.hit) p.want *= 0.9; p.phase += Math.hypot(x - p.x, z - p.z); p.x = x; p.z = z
    }
  }
}
