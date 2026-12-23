/**
 * Where London's Christmas decorations hang. Pure and deterministic: the renderer draws this plan
 * and tools/city/lights.ts bakes light from the very same numbers.
 */
import { FRONT, type Building, type City } from './city'
import { hash3 } from './random'

export interface Span { ax: number; az: number; bx: number; bz: number; w: number; x: number; z: number; tx: number; tz: number; street: string }
export type FestoonStyle = 'angel' | 'stars' | 'lantern' | 'bulbs' | 'curtain' | 'mistletoe'
export interface Hanging extends Span { style: FestoonStyle; y: number; seed: number }
export interface BigTree { id: string; x: number; z: number; h: number; r: number; style: 'warm' | 'trafalgar' | 'white' }
export interface DecorPlan { hangings: Hanging[]; trees: BigTree[] }

/** How each street is dressed: style, spacing (m), hanging height (m) */
export const STREET_DECOR: Record<string, { style: FestoonStyle; gap: number; y: number; max: number }> = {
  'Regent Street': { style: 'angel', gap: 36, y: 13.2, max: 42 },
  'Oxford Street': { style: 'stars', gap: 17, y: 11.0, max: 40 },
  'Carnaby Street': { style: 'lantern', gap: 11, y: 7.2, max: 18 },
  'Kingly Street': { style: 'bulbs', gap: 9, y: 6.0, max: 14 },
  'Neal Street': { style: 'bulbs', gap: 9, y: 6.4, max: 16 },
  'James Street': { style: 'mistletoe', gap: 12, y: 7.0, max: 20 },
  'Long Acre': { style: 'curtain', gap: 22, y: 8.6, max: 24 },
  'Seven Dials': { style: 'bulbs', gap: 9, y: 6.6, max: 24 }, 'Monmouth Street': { style: 'bulbs', gap: 14, y: 6.8, max: 20 }, 'Earlham Street': { style: 'bulbs', gap: 13, y: 6.6, max: 20 },
  'South Molton Street': { style: 'bulbs', gap: 10, y: 6.5, max: 16 }, 'Cecil Court': { style: 'bulbs', gap: 7, y: 5.4, max: 10 }, 'New Row': { style: 'bulbs', gap: 7, y: 5.6, max: 10 },
  'Floral Street': { style: 'bulbs', gap: 10, y: 6.0, max: 13 }, 'Heddon Street': { style: 'bulbs', gap: 9, y: 6.4, max: 16 }, 'Old Compton Street': { style: 'lantern', gap: 20, y: 7.0, max: 18 },
  'Gerrard Street': { style: 'lantern', gap: 9, y: 6.6, max: 15 }, 'Lisle Street': { style: 'lantern', gap: 14, y: 6.4, max: 14 }, 'Southampton Street': { style: 'curtain', gap: 15, y: 8.0, max: 18 }, 'Henrietta Street': { style: 'bulbs', gap: 13, y: 7.0, max: 18 }, 'King Street': { style: 'bulbs', gap: 13, y: 7.0, max: 20 },
  'Villiers Street': { style: 'bulbs', gap: 11, y: 6.4, max: 16 }, 'Irving Street': { style: 'bulbs', gap: 9, y: 6.4, max: 18 }, 'Shad Thames': { style: 'bulbs', gap: 13, y: 7.2, max: 14 }, 'Jermyn Street': { style: 'curtain', gap: 24, y: 8.4, max: 20 }, Piccadilly: { style: 'curtain', gap: 34, y: 11.5, max: 40 }, 'Coventry Street': { style: 'curtain', gap: 20, y: 9.5, max: 34 }, 'Swiss Court': { style: 'bulbs', gap: 9, y: 6.6, max: 26 }, "Foubert's Place": { style: 'bulbs', gap: 8, y: 6, max: 12 }, 'Ganton Street': { style: 'bulbs', gap: 9, y: 6, max: 14 },
}
export const TREES: BigTree[] = [
  { id: 'covent', x: 788, z: -193, h: 17, r: 5.2, style: 'warm' },
  { id: 'trafalgar', x: 456, z: 221, h: 22, r: 4.6, style: 'trafalgar' },
  { id: 'leicester', x: 318, z: -66, h: 11, r: 3.6, style: 'white' },
]
class Grid {
  private m = new Map<number, number[]>()
  constructor(private bs: Building[], private S = 24) { for (const b of bs) { const r = b.radius; for (let i = Math.floor((b.cx - r) / S); i <= (b.cx + r) / S; i++) for (let j = Math.floor((b.cz - r) / S); j <= (b.cz + r) / S; j++) { const k = i * 4096 + j, l = this.m.get(k); if (l) l.push(b.id); else this.m.set(k, [b.id]) } } }
  /** nearest building edge hit by a ray; returns distance and outward normal */
  ray(x: number, z: number, dx: number, dz: number, max: number, skip: number): { d: number; nx: number; nz: number; id: number } | null {
    let best: { d: number; nx: number; nz: number; id: number } | null = null; const seen = new Set<number>()
    for (let s = 0; s <= max + this.S; s += this.S * 0.5) {
      const i = Math.floor((x + dx * s) / this.S), j = Math.floor((z + dz * s) / this.S)
      for (let a = -1; a <= 1; a++) for (let c = -1; c <= 1; c++) for (const id of this.m.get((i + a) * 4096 + j + c) ?? []) {
        if (seen.has(id)) continue; seen.add(id); const p = this.bs[id]!.p, n = p.length
        for (let k = 0; k < n; k += 2) {
          const ax = p[k]!, az = p[k + 1]!, ex = p[(k + 2) % n]! - ax, ez = p[(k + 3) % n]! - az, den = dx * ez - dz * ex; if (Math.abs(den) < 1e-6) continue
          const t = ((ax - x) * ez - (az - z) * ex) / den, u = ((ax - x) * dz - (az - z) * dx) / den
          if (u < 0 || u > 1 || t < (id === skip ? 0.5 : 0.05) || t > max || (best && t >= best.d)) continue
          const l = Math.hypot(ex, ez) || 1; best = { d: t, nx: -ez / l, nz: ex / l, id }
        }
      }
    }
    return best
  }
}
export function planDecor(city: City): DecorPlan {
  const grid = new Grid(city.buildings), hangings: Hanging[] = []
  const by = new Map<string, Hanging[]>()
  for (const b of city.buildings) for (const [i0, cnt, type, st] of b.chains) {
    if (type !== FRONT || st < 0) continue
    const name = city.streets[st]!, d = STREET_DECOR[name]; if (!d || b.h < d.y + 1.2) continue
    const n = b.p.length / 2
    for (let k = 0; k < cnt; k++) {
      const i = (i0 + k) % n, j = (i + 1) % n, ax = b.p[i * 2]!, az = b.p[i * 2 + 1]!, ex = b.p[j * 2]! - ax, ez = b.p[j * 2 + 1]! - az, L = Math.hypot(ex, ez); if (L < 1.2) continue
      const nx = -ez / L, nz = ex / L
      for (let s = Math.min(L / 2, 1.5); s < L; s += 2.5) {
        const x = ax + (ex / L) * s, z = az + (ez / L) * s, h = grid.ray(x + nx * 0.1, z + nz * 0.1, nx, nz, d.max, b.id)
        if (!h || h.d < 5 || h.id === b.id || h.nx * nx + h.nz * nz > -0.88 || city.buildings[h.id]!.h < d.y + 0.8) continue
        const bx = x + nx * (h.d + 0.1), bz = z + nz * (h.d + 0.1)
        const l = by.get(name) ?? []; if (!by.has(name)) by.set(name, l)
        l.push({ ax: x, az: z, bx, bz, w: h.d, x: (x + bx) / 2, z: (z + bz) / 2, tx: nx, tz: nz, street: name, style: d.style, y: d.y, seed: Math.round(x * 13 + z * 7) & 0xffff })
      }
    }
  }
  for (const [name, l] of by) {
    const d = STREET_DECOR[name]!, out: Hanging[] = []
    // walk along the street: sort by the dominant axis, then keep evenly spaced ones
    const sx = Math.max(...l.map((q) => q.x)) - Math.min(...l.map((q) => q.x)), sz = Math.max(...l.map((q) => q.z)) - Math.min(...l.map((q) => q.z))
    l.sort((p, q) => (sx > sz ? p.x - q.x : p.z - q.z))
    for (const q of l) if (out.every((o) => (o.x - q.x) ** 2 + (o.z - q.z) ** 2 >= d.gap * d.gap)) out.push(q)
    hangings.push(...out)
  }
  return { hangings, trees: TREES }
}
export interface DecorLight { x: number; y: number; z: number; i: number; c: [number, number, number] }
const WARM: [number, number, number] = [1, 0.74, 0.42], WHITE: [number, number, number] = [1, 0.86, 0.66], COOL: [number, number, number] = [0.78, 0.86, 1]
/** Point lights equivalent to the decorations. */
export function decorLights(p: DecorPlan): DecorLight[] {
  const out: DecorLight[] = []
  for (const h of p.hangings) {
    const at = (t: number, y: number, i: number, c: [number, number, number]) => out.push({ x: h.ax + (h.bx - h.ax) * t, y, z: h.az + (h.bz - h.az) * t, i, c })
    if (h.style === 'angel') { for (const t of [0.26, 0.42, 0.58, 0.74]) at(t, h.y - 0.6, 20, WHITE) }
    else if (h.style === 'stars') for (const t of [0.2, 0.5, 0.8]) at(t, h.y - 1.2, 11, h.seed % 5 ? WHITE : COOL)
    else if (h.style === 'curtain') for (const t of [0.25, 0.5, 0.75]) at(t, h.y - 1, 7, WHITE)
    else if (h.style === 'lantern') for (const t of [0.3, 0.7]) at(t, h.y - 0.8, 6, hash3(h.seed, 1, 1) < 0.35 ? [1, 0.45, 0.25] : WARM)
    else for (const t of [0.25, 0.75]) at(t, h.y - 0.5, h.style === 'mistletoe' ? 7 : 4.5, WARM)
  }
  for (const t of p.trees) for (let k = 0; k < 24; k++) { const f = (k + 0.5) / 24, a = k * 2.4, r = t.r * (1 - f) * 0.95 + 0.5; out.push({ x: t.x + Math.cos(a) * r, y: 1.6 + f * (t.h - 2), z: t.z + Math.sin(a) * r, i: 9 * (1.25 - f * 0.5), c: t.style === 'warm' ? WARM : WHITE }) }
  return out
}
