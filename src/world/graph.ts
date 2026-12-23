/** Footpath network: where Londoners walk and how the guide finds a way. Pure data, no three.js. */
import type { City } from './city'
import type { CollisionWorld } from './collide'
export interface Edge { to: number; len: number; w: number; crossing: boolean }
export class PathGraph {
  readonly x: number[] = []; readonly z: number[] = []; readonly adj: Edge[][] = []; private grid = new Map<number, number[]>(); private readonly S = 16
  private id(x: number, z: number) { const S = this.S, i = Math.floor(x / S), j = Math.floor(z / S); for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (const k of this.grid.get(this.key(i + a, j + b)) ?? []) if (Math.abs(this.x[k]! - x) < 0.8 && Math.abs(this.z[k]! - z) < 0.8) return k; const n = this.x.length; this.x.push(x); this.z.push(z); this.adj.push([]); const c = this.key(i, j), l = this.grid.get(c); if (l) l.push(n); else this.grid.set(c, [n]); return n }
  private key(i: number, j: number) { return (i + 2048) * 8192 + j + 2048 }
  link(a: number, b: number, w: number, crossing: boolean) { if (a === b || this.adj[a]!.some((e) => e.to === b)) return; const len = Math.hypot(this.x[a]! - this.x[b]!, this.z[a]! - this.z[b]!); crossing ||= [0.25, 0.5, 0.75].some((t) => this.onRoad(this.x[a]! + (this.x[b]! - this.x[a]!) * t, this.z[a]! + (this.z[b]! - this.z[a]!) * t)); this.adj[a]!.push({ to: b, len, w, crossing }); this.adj[b]!.push({ to: a, len, w, crossing }) }
  constructor(city: Pick<City, 'walks'>, walls?: CollisionWorld, private onRoad: (x: number, z: number) => boolean = () => false) {
    for (const p of city.walks) { let q = -1; for (let i = 0; i < p.p.length; i += 2) { const n = this.id(p.p[i]!, p.p[i + 1]!); if (q >= 0 && !(walls && this.blocked(q, n, walls))) this.link(q, n, p.w, p.t === 1); q = n } }
    // The map leaves small gaps (squares, station forecourts). Close them wherever one could simply walk across.
    if (walls) for (const reach of [6, 14, 28, 60]) { const comp = this.components(); for (let a = 0; a < this.x.length; a++) { let best = -1, bd = reach; for (const b of this.near(this.x[a]!, this.z[a]!, reach)) { if (comp[b] === comp[a]) continue; const d = Math.hypot(this.x[a]! - this.x[b]!, this.z[a]! - this.z[b]!); if (d < bd && walls.ray(this.x[a]!, this.z[a]!, (this.x[b]! - this.x[a]!) / d, (this.z[b]! - this.z[a]!) / d, d) >= d) { bd = d; best = b } } if (best >= 0) { this.link(a, best, 1.6, false); const from = comp[a]!, to = comp[best]!; if (from !== to) for (let i = 0; i < comp.length; i++) if (comp[i] === from) comp[i] = to } } }
    if (walls) this.shortcuts(walls)
  }
  /** some mapped paths run through covered arcades: our buildings are solid, so nobody can follow them */
  private blocked(a: number, b: number, walls: CollisionWorld) { const dx = this.x[b]! - this.x[a]!, dz = this.z[b]! - this.z[a]!, d = Math.hypot(dx, dz); return d > 0.01 && walls.ray(this.x[a]!, this.z[a]!, dx / d, dz / d, d, 3) < d }
  /** people cut across squares and quiet streets: link neighbours the map only joins by a long way round */
  private shortcuts(walls: CollisionWorld) {
    const n = this.x.length, dist = new Map<number, number>()
    for (let a = 0; a < n; a++) {
      const cand = this.near(this.x[a]!, this.z[a]!, 26).filter((b) => b > a && !this.adj[a]!.some((e) => e.to === b)); if (!cand.length) continue
      cand.sort((p, q) => Math.hypot(this.x[p]! - this.x[a]!, this.z[p]! - this.z[a]!) - Math.hypot(this.x[q]! - this.x[a]!, this.z[q]! - this.z[a]!))
      dist.clear(); dist.set(a, 0); const st = [a]; while (st.length) { const k = st.shift()!, d = dist.get(k)!; for (const e of this.adj[k]!) { const m = d + e.len; if (m < 90 && m < (dist.get(e.to) ?? 1e9)) { dist.set(e.to, m); st.push(e.to) } } }
      let made = 0; for (const b of cand) { const d = Math.hypot(this.x[a]! - this.x[b]!, this.z[a]! - this.z[b]!); if (d < 1 || (dist.get(b) ?? 1e9) < d * 2.6 + 12 || walls.ray(this.x[a]!, this.z[a]!, (this.x[b]! - this.x[a]!) / d, (this.z[b]! - this.z[a]!) / d, d) < d) continue; this.link(a, b, 1.6, false); if (++made > 1) break }
    }
  }
  near(x: number, z: number, r: number): number[] { const S = this.S, out: number[] = []; for (let i = Math.floor((x - r) / S); i <= Math.floor((x + r) / S); i++) for (let j = Math.floor((z - r) / S); j <= Math.floor((z + r) / S); j++) for (const k of this.grid.get(this.key(i, j)) ?? []) if ((this.x[k]! - x) ** 2 + (this.z[k]! - z) ** 2 <= r * r) out.push(k); return out }
  nearest(x: number, z: number, max = 120): number { for (let r = 12; r <= max * 2; r *= 2) { let b = -1, bd = r * r; for (const k of this.near(x, z, r)) { const d = (this.x[k]! - x) ** 2 + (this.z[k]! - z) ** 2; if (d <= bd && this.adj[k]!.length) { bd = d; b = k } } if (b >= 0) return b } return -1 }
  components(): Int32Array { const c = new Int32Array(this.x.length).fill(-1); let n = 0; for (let i = 0; i < c.length; i++) { if (c[i]! >= 0) continue; const st = [i]; c[i] = n; while (st.length) for (const e of this.adj[st.pop()!]!) if (c[e.to]! < 0) { c[e.to] = n; st.push(e.to) } n++ } return c }
  /** shortest walk as x,z pairs, start and end included; null when there is none */
  route(x0: number, z0: number, x1: number, z1: number): number[] | null {
    const s = this.nearest(x0, z0), t = this.nearest(x1, z1); if (s < 0 || t < 0) return null
    const g = new Map<number, number>([[s, 0]]), from = new Map<number, number>(), heap: [number, number][] = [[0, s]], done = new Set<number>(), h = (k: number) => Math.hypot(this.x[k]! - this.x[t]!, this.z[k]! - this.z[t]!)
    const push = (f: number, k: number) => { heap.push([f, k]); let i = heap.length - 1; while (i) { const p = (i - 1) >> 1; if (heap[p]![0] <= heap[i]![0]) break; [heap[p], heap[i]] = [heap[i]!, heap[p]!]; i = p } }
    const pop = () => { const r = heap[0]!, l = heap.pop()!; if (heap.length) { heap[0] = l; let i = 0; for (;;) { let m = i; for (const c of [2 * i + 1, 2 * i + 2]) if (c < heap.length && heap[c]![0] < heap[m]![0]) m = c; if (m === i) break; [heap[m], heap[i]] = [heap[i]!, heap[m]!]; i = m } } return r[1] }
    while (heap.length) {
      const k = pop(); if (k === t) { const p = [x1, z1]; for (let q: number | undefined = t; q !== undefined; q = from.get(q)) p.unshift(this.x[q]!, this.z[q]!); p.unshift(x0, z0); return p }
      if (done.has(k)) continue; done.add(k)
      for (const e of this.adj[k]!) { const d = g.get(k)! + e.len * (e.crossing ? 1.3 : 1); if (d < (g.get(e.to) ?? 1e9)) { g.set(e.to, d); from.set(e.to, k); push(d + h(e.to), e.to) } }
    }
    return null
  }
}
/** Pavements on both sides of every street, following the kerb: the map only draws some of them. */
export function kerbWalks(city: Pick<City, 'kerbs'>, walls: CollisionWorld): City['walks'] {
  const out: City['walks'] = []
  for (const r of city.kerbs) {
    const n = r.length / 2; let run: number[] = [], w = 2; const flush = () => { if (run.length >= 4) out.push({ p: run, t: 0, w }); run = [] }, step = 7
    let acc = step; for (let i = 0; i <= n; i++) { const a = (i % n) * 2, b = ((i + 1) % n) * 2, ax = r[a]! / 100, az = r[a + 1]! / 100, ex = r[b]! / 100 - ax, ez = r[b + 1]! / 100 - az, L = Math.hypot(ex, ez); if (L < 0.01) continue; const nx = -ez / L, nz = ex / L; let s = step - acc
      while (s < L) { const x = ax + (ex / L) * s, z = az + (ez / L) * s, free = walls.ray(x + nx * 0.05, z + nz * 0.05, nx, nz, 7); if (free > 1.3) { const o = Math.min(free * 0.5, 2.6), px = x + nx * o, pz = z + nz * o; w = Math.max(0.6, Math.min(4, (o - 0.5) * 2)); if (run.length && Math.hypot(px - run[run.length - 2]!, pz - run[run.length - 1]!) > 13) flush(); run.push(Math.round(px * 100) / 100, Math.round(pz * 100) / 100) } else flush(); s += step } acc = (acc + L) % step }
    flush()
  }
  return out
}
export const pathLength = (p: number[]) => { let l = 0; for (let i = 2; i < p.length; i += 2) l += Math.hypot(p[i]! - p[i - 2]!, p[i + 1]! - p[i - 1]!); return l }
