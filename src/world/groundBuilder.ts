/** Kerbs, road markings and crossings, derived from the street plan. Pure data, runs in the city worker. */
import type { City } from './city'
import { hash3, mulberry } from './random'

export interface GroundExtras {
  /** kerb stones: position, normal, uv (metres along, across) */
  kerb: { position: Float32Array; normal: Int8Array; uv: Float32Array; index: Uint32Array }
  /** painted things: uv into the marking atlas (or -1 for plain paint), tint */
  marks: { position: Float32Array; uv: Float32Array; color: Uint8Array; index: Uint32Array }
  /** Belisha beacons at zebra crossings: x,z */
  beacons: Float32Array
}
/** Atlas cells (4 x 4) drawn in render/markings.ts */
export const MARK = { PLAIN: -1, LOOK_RIGHT: 0, LOOK_LEFT: 1, MANHOLE: 2, DRAIN: 3, TACTILE: 4, ARROW: 5, BUS: 6, STUD: 7, MANHOLE2: 8, SLOW: 9 } as const

export function buildGroundExtras(city: City): GroundExtras {
  const kp: number[] = [], kn: number[] = [], ku: number[] = [], ki: number[] = []
  const mp: number[] = [], mu: number[] = [], mc: number[] = [], mi: number[] = [], beacons: number[] = []
  const Y = 0.12, W = 0.3, YM = 0.007
  const decal = (cx: number, cz: number, tx: number, tz: number, w: number, l: number, cell: number, col: [number, number, number], y = YM) => {
    // t = direction of travel; w across, l along
    const nx = -tz, nz = tx, k = mp.length / 3, hw = w / 2, hl = l / 2
    const c: [number, number][] = [[-1, -1], [1, -1], [1, 1], [-1, 1]]
    for (const [a, b] of c) { mp.push(cx + nx * hw * a + tx * hl * b, y, cz + nz * hw * a + tz * hl * b); mc.push(col[0] * 255, col[1] * 255, col[2] * 255, 255); if (cell < 0) mu.push(-1, -1); else mu.push(((cell % 4) + (a + 1) / 2) / 4, 1 - (Math.floor(cell / 4) + 1 - (b + 1) / 2) / 4) }
    mi.push(k, k + 1, k + 2, k, k + 2, k + 3)
  }
  const near = new Map<string, [number, number, number, number][]>()
  for (const c of city.crossings) { const key = `${Math.floor(c[0] / 20)}_${Math.floor(c[1] / 20)}`; const l = near.get(key); if (l) l.push(c); else near.set(key, [c]) }
  const crossingNear = (x: number, z: number, r: number) => { const i = Math.floor(x / 20), j = Math.floor(z / 20); for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (const c of near.get(`${i + a}_${j + b}`) ?? []) if ((c[0] - x) ** 2 + (c[1] - z) ** 2 < r * r) return true; return false }
  const YEL: [number, number, number] = [0.86, 0.6, 0.1], WHT: [number, number, number] = [0.8, 0.8, 0.76]
  for (const ring of city.kerbs) {
    const n = ring.length / 2, P = (i: number): [number, number] => [ring[((i % n) + n) % n * 2]! / 100, ring[((i % n) + n) % n * 2 + 1]! / 100]
    // road is on the left in map view (north up): in x,z that is (dz, -dx)
    const left = (i: number): [number, number] => { const a = P(i), b = P(i + 1), dx = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dx, dz) || 1; return [dz / l, -dx / l] }
    const mit = Array.from({ length: n }, (_, i): [number, number] => { const a = left(i - 1), b = left(i), k = Math.max(0.35, 1 + a[0] * b[0] + a[1] * b[1]); return [(a[0] + b[0]) / k, (a[1] + b[1]) / k] })
    let s = 0
    for (let i = 0; i < n; i++) {
      const j = (i + 1) % n, a = P(i), b = P(i + 1), N = left(i), len = Math.hypot(b[0] - a[0], b[1] - a[1]), ma = mit[i]!, mb = mit[j]!
      if (len < 0.01) continue
      const q = (oa: number, ya: number, ob: number, yb: number, nor: [number, number, number], v0: number, v1: number) => {
        const k = kp.length / 3
        kp.push(a[0] + ma[0] * oa, ya, a[1] + ma[1] * oa, b[0] + mb[0] * oa, ya, b[1] + mb[1] * oa, b[0] + mb[0] * ob, yb, b[1] + mb[1] * ob, a[0] + ma[0] * ob, yb, a[1] + ma[1] * ob)
        for (let e = 0; e < 4; e++) kn.push(nor[0] * 127, nor[1] * 127, nor[2] * 127, 0)
        ku.push(s, v0, s + len, v0, s + len, v1, s, v1); ki.push(k, k + 1, k + 2, k, k + 2, k + 3)
      }
      q(0.045, 0, 0.03, Y - 0.02, [N[0], 0.1, N[1]], 0, 0.1)
      q(0.03, Y - 0.02, 0.005, Y + 0.003, [N[0] * 0.7, 0.7, N[1] * 0.7], 0.1, 0.13)
      q(0.005, Y + 0.003, -W, Y + 0.003, [0, 1, 0], 0.13, 0.43)
      // double yellow lines, cut in short pieces so they stop at crossings
      for (const off of [0.32, 0.5]) {
        const m = Math.max(1, Math.round(len / 3))
        for (let e = 0; e < m; e++) {
          const t0 = e / m, t1 = (e + 1) / m, L = (t: number, o: number): [number, number] => [a[0] + ma[0] * o + (b[0] + mb[0] * o - a[0] - ma[0] * o) * t, a[1] + ma[1] * o + (b[1] + mb[1] * o - a[1] - ma[1] * o) * t]
          const c = L((t0 + t1) / 2, off); if (crossingNear(c[0], c[1], 6.5)) continue
          const k = mp.length / 3, v = [L(t0, off), L(t1, off), L(t1, off + 0.085), L(t0, off + 0.085)]
          for (const w of v) { mp.push(w[0], YM, w[1]); mu.push(-1, -1); mc.push(YEL[0] * 255, YEL[1] * 255, YEL[2] * 255, 255) }
          mi.push(k, k + 1, k + 2, k, k + 2, k + 3)
        }
      }
      if (hash3(Math.round(s), i, 3) < len / 22 && len > 0.8) { const g = 0.24; decal((a[0] + b[0]) / 2 + N[0] * g, (a[1] + b[1]) / 2 + N[1] * g, (b[0] - a[0]) / len, (b[1] - a[1]) / len, 0.42, 0.5, MARK.DRAIN, [0.9, 0.9, 0.9], YM + 0.002) }
      s += len
    }
  }
  // lane lines and manholes along the carriageways
  city.roads.forEach((r, ri) => {
    const rnd = mulberry(ri * 97 + 5); let carry = 0
    for (let k = 0; k + 3 < r.p.length; k += 2) {
      const x0 = r.p[k]!, z0 = r.p[k + 1]!, dx = r.p[k + 2]! - x0, dz = r.p[k + 3]! - z0, len = Math.hypot(dx, dz); if (len < 0.05) continue
      const tx = dx / len, tz = dz / len
      for (let s = carry; s < len; s += 6) {
        const x = x0 + tx * s, z = z0 + tz * s
        if (r.w >= 6 && !crossingNear(x, z, 7)) decal(x, z, tx, tz, 0.11, r.o ? 2 : 3.6, MARK.PLAIN, WHT)
        if (rnd() < 0.16) decal(x - tz * (rnd() - 0.5) * r.w * 0.5, z + tx * (rnd() - 0.5) * r.w * 0.5, tx, tz, 0.72, 0.72, rnd() < 0.6 ? MARK.MANHOLE : MARK.MANHOLE2, [1, 1, 1], YM + 0.001)
      }
      carry = (6 - ((len - carry) % 6)) % 6
    }
  })
  city.crossings.forEach(([x, z, ang, w], ci) => {
    const tx = Math.sin(ang), tz = Math.cos(ang) * 1, cx = -tz, cz = tx, half = w / 2 + 0.2
    const zebra = w < 7 && hash3(ci, 4, 2) < 0.42
    if (zebra) {
      const n = Math.max(3, Math.round((2 * half) / 1.1)) | 1, bw = (2 * half) / n
      for (let i = 0; i < n; i += 2) decal(x + cx * (-half + bw * (i + 0.5)), z + cz * (-half + bw * (i + 0.5)), tx, tz, bw, 3, MARK.PLAIN, WHT)
      for (const s of [-1, 1]) beacons.push(x + cx * s * (half + 0.55) + tx * 1.9 * s, z + cz * s * (half + 0.55) + tz * 1.9 * s)
      for (const s of [-1, 1]) for (let i = 0; i < 8; i++) decal(x + cx * (-half + (2 * half * (i + 0.5)) / 8), z + cz * (-half + (2 * half * (i + 0.5)) / 8), tx, tz, 0.5, 0.1, MARK.PLAIN, WHT) , decal(x + tx * s * 2.6, z + tz * s * 2.6, cx, cz, 0.12, half * 1.6, MARK.PLAIN, WHT)
    } else {
      for (const s of [-1, 1]) {
        for (let i = 0; i < Math.round(half * 4); i++) { const o = -half + 0.25 + i * 0.5; if (o < half) decal(x + cx * o + tx * s * 1.7, z + cz * o + tz * s * 1.7, tx, tz, 0.12, 0.12, MARK.STUD, [0.85, 0.85, 0.85], YM + 0.001) }
        decal(x + tx * s * 3.4, z + tz * s * 3.4, cx, cz, 0.3, half * 0.92, MARK.PLAIN, WHT)
        if (w > 5) decal(x + cx * s * (half - 1.15), z + cz * s * (half - 1.15), -cx * s, -cz * s, 2.6, 1.15, s > 0 ? MARK.LOOK_RIGHT : MARK.LOOK_LEFT, WHT, YM + 0.002)
      }
    }
    for (const s of [-1, 1]) decal(x + cx * s * (half + 0.95), z + cz * s * (half + 0.95), cx, cz, 2.8, 1.0, MARK.TACTILE, zebra ? [0.62, 0.52, 0.38] : [0.5, 0.16, 0.12], Y + 0.006)
  })
  return {
    kerb: { position: new Float32Array(kp), normal: new Int8Array(kn), uv: new Float32Array(ku), index: new Uint32Array(ki) },
    marks: { position: new Float32Array(mp), uv: new Float32Array(mu), color: new Uint8Array(mc), index: new Uint32Array(mi) }, beacons: new Float32Array(beacons),
  }
}
