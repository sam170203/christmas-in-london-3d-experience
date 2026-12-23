/** Directed traffic lanes (the British keep left) built from the street map. Pure data. */
import type { City } from './city'
export interface Lane { p: Float32Array; cum: Float32Array; len: number; next: number[]; speed: number; width: number; road: number; main: boolean }
const SPEED: Record<string, number> = { trunk: 9.5, primary: 8.8, secondary: 8.4, tertiary: 7.6, unclassified: 6.4, residential: 5.6 }
/** cut a polyline `a` metres from its start and `b` from its end */
function trim(p: number[], a: number, b: number): number[] {
  const cum = [0]; for (let i = 2; i < p.length; i += 2) cum.push(cum[cum.length - 1]! + Math.hypot(p[i]! - p[i - 2]!, p[i + 1]! - p[i - 1]!)); const L = cum[cum.length - 1]!; if (L < (a + b) * 1.6) { const k = L / ((a + b) * 1.6 || 1); a *= k; b *= k }
  const at = (s: number) => { let i = 1; while (i < cum.length - 1 && cum[i]! < s) i++; const t = (s - cum[i - 1]!) / (cum[i]! - cum[i - 1]! || 1); return [p[i * 2 - 2]! + (p[i * 2]! - p[i * 2 - 2]!) * t, p[i * 2 - 1]! + (p[i * 2 + 1]! - p[i * 2 - 1]!) * t] }
  const o = at(a); for (let i = 1; i < cum.length - 1; i++) if (cum[i]! > a + 0.2 && cum[i]! < L - b - 0.2) o.push(p[i * 2]!, p[i * 2 + 1]!); o.push(...at(L - b)); return o
}
/** shift a polyline to the left of travel */
export function offsetLeft(p: number[], d: number): number[] {
  const n = p.length / 2, o: number[] = []
  for (let i = 0; i < n; i++) { let nx = 0, nz = 0; for (const [a, b] of [[i - 1, i], [i, i + 1]] as const) { if (a < 0 || b >= n) continue; const dx = p[b * 2]! - p[a * 2]!, dz = p[b * 2 + 1]! - p[a * 2 + 1]!, l = Math.hypot(dx, dz) || 1; nx += dz / l; nz += -dx / l } const l = Math.hypot(nx, nz) || 1; o.push(p[i * 2]! + (nx / l) * d, p[i * 2 + 1]! + (nz / l) * d) }
  return o
}
export const finish = (p: number[]) => { const cum = new Float32Array(p.length / 2); for (let i = 1; i < cum.length; i++) cum[i] = cum[i - 1]! + Math.hypot(p[i * 2]! - p[i * 2 - 2]!, p[i * 2 + 1]! - p[i * 2 - 1]!); return { p: Float32Array.from(p), cum, len: cum[cum.length - 1]! } }
/** position and unit heading at distance s */
export function sample(l: { p: Float32Array; cum: Float32Array; len: number }, s: number): [number, number, number, number] { const c = l.cum; let i = 1; while (i < c.length - 1 && c[i]! < s) i++; const L = c[i]! - c[i - 1]! || 1, t = Math.max(0, Math.min(1, (s - c[i - 1]!) / L)), ax = l.p[i * 2 - 2]!, az = l.p[i * 2 - 1]!, dx = l.p[i * 2]! - ax, dz = l.p[i * 2 + 1]! - az, q = Math.hypot(dx, dz) || 1; return [ax + dx * t, az + dz * t, dx / q, dz / q] }
/** smooth turn between two lanes */
export function connector(a: Lane, b: Lane): { p: Float32Array; cum: Float32Array; len: number } {
  const [x0, z0, dx, dz] = sample(a, a.len), [x1, z1, ex, ez] = sample(b, 0), d = Math.hypot(x1 - x0, z1 - z0) * 0.42, o: number[] = []
  for (let i = 0; i <= 8; i++) { const t = i / 8, u = 1 - t, c0 = u * u * u, c1 = 3 * u * u * t, c2 = 3 * u * t * t, c3 = t * t * t; o.push(c0 * x0 + c1 * (x0 + dx * d) + c2 * (x1 - ex * d) + c3 * x1, c0 * z0 + c1 * (z0 + dz * d) + c2 * (z1 - ez * d) + c3 * z1) } return finish(o)
}
export function buildLanes(city: Pick<City, 'roads'>): Lane[] {
  const lanes: Lane[] = [], starts = new Map<string, number[]>(), ends: string[] = [], K = (x: number, z: number) => `${Math.round(x * 2)}_${Math.round(z * 2)}`, deg = new Map<string, number>()
  for (const r of city.roads) for (const i of [0, r.p.length - 2]) { const k = K(r.p[i]!, r.p[i + 1]!); deg.set(k, (deg.get(k) ?? 0) + 1) }
  city.roads.forEach((r, ri) => {
    const add = (p: number[], off: number) => { const k0 = K(p[0]!, p[1]!), k1 = K(p[p.length - 2]!, p[p.length - 1]!), j0 = (deg.get(k0) ?? 0) > 2 ? 6.5 : 0.6, j1 = (deg.get(k1) ?? 0) > 2 ? 6.5 : 0.6, q = offsetLeft(trim(p, j0, j1), off), id = lanes.length; lanes.push({ ...finish(q), next: [], speed: SPEED[r.c] ?? 6, width: r.w, road: ri, main: r.c === 'primary' || r.c === 'trunk' || r.c === 'secondary' }); ends.push(k1); const l = starts.get(k0); if (l) l.push(id); else starts.set(k0, [id]) }
    if (r.o) { if (r.w > 5.6) { add(r.p, r.w * 0.24); add(r.p, -r.w * 0.24) } else add(r.p, 0) }
    else { const back: number[] = []; for (let i = r.p.length - 2; i >= 0; i -= 2) back.push(r.p[i]!, r.p[i + 1]!); const o = Math.min(2.2, r.w * 0.25); add(r.p, o); add(back, o) }
  })
  lanes.forEach((l, i) => { const [x, z, dx, dz] = sample(l, l.len); for (const j of starts.get(ends[i]!) ?? []) { const m = lanes[j]!, [mx, mz, ex, ez] = sample(m, 0), dot = dx * ex + dz * ez; if (m.road === l.road && dot < -0.5) continue; if (dot < -0.75) continue
    // two-lane streets: do not weave from one lane to the other
    const lat = Math.abs((mx - x) * -dz + (mz - z) * dx); if (dot > 0.9 && lat > 2.6) continue; l.next.push(j) } })
  return lanes
}
/** Lanes that belong to loops one can drive forever: vehicles never have to vanish at a dead end. */
export function livelyLanes(lanes: Lane[]): Uint8Array {
  const ok = new Uint8Array(lanes.length).fill(1); let change = true; const prev: number[][] = lanes.map(() => []); lanes.forEach((l, i) => l.next.forEach((j) => prev[j]!.push(i)))
  while (change) { change = false; for (let i = 0; i < lanes.length; i++) if (ok[i] && (!lanes[i]!.next.some((j) => ok[j]) || !prev[i]!.some((j) => ok[j]))) { ok[i] = 0; change = true } } return ok
}
