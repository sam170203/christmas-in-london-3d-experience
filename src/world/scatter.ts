/** Street furniture and trees placed from the map. Pure data. */
import type { City } from './city'
import { hash3 } from './random'
export interface Item { kind: string; x: number; y: number; z: number; yaw: number; s: number }
const GRAND = new Set(['primary', 'trunk', 'secondary'])

/** nearest-kerb lookup so furniture faces the street properly */
export class Kerbs {
  private m = new Map<number, number[]>(); private seg: number[] = []
  constructor(city: City, private S = 12) {
    for (const r of city.kerbs) for (let i = 0, n = r.length; i < n; i += 2) { const k = this.seg.length, ax = r[i]! / 100, az = r[i + 1]! / 100, bx = r[(i + 2) % n]! / 100, bz = r[(i + 3) % n]! / 100; this.seg.push(ax, az, bx, bz); const L = Math.hypot(bx - ax, bz - az), m = Math.max(1, Math.ceil(L / S)); let last = NaN; for (let q = 0; q <= m; q++) { const c = this.key(ax + ((bx - ax) * q) / m, az + ((bz - az) * q) / m); if (c !== last) { const l = this.m.get(c); if (l) l.push(k); else this.m.set(c, [k]) } last = c } }
  }
  private key(x: number, z: number) { return (Math.floor(x / this.S) + 500) * 4096 + Math.floor(z / this.S) + 500 }
  /** nearest kerb point; (nx,nz) points from the pavement to the road; d signed: + = on the pavement */
  nearest(x: number, z: number): { d: number; x: number; z: number; nx: number; nz: number } | null {
    let best: { d: number; x: number; z: number; nx: number; nz: number } | null = null, bd = 1e9; const S = this.S
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (const k of this.m.get(this.key(x + i * S, z + j * S)) ?? []) {
      const ax = this.seg[k]!, az = this.seg[k + 1]!, ex = this.seg[k + 2]! - ax, ez = this.seg[k + 3]! - az, L2 = ex * ex + ez * ez || 1, t = Math.max(0, Math.min(1, ((x - ax) * ex + (z - az) * ez) / L2)), px = ax + ex * t, pz = az + ez * t, d = Math.hypot(x - px, z - pz)
      if (d < bd) { bd = d; const l = Math.sqrt(L2), nx = ez / l, nz = -ex / l; best = { d: ((x - px) * nx + (z - pz) * nz) > 0 ? -d : d, x: px, z: pz, nx, nz } }
    }
    return best
  }
}
export function planScatter(city: City, beacons: Float32Array): { items: Item[]; lampHeads: [number, number, number, number][] } {
  const items: Item[] = [], kerbs = new Kerbs(city), heads: [number, number, number, number][] = [], P = 0.12
  const put = (kind: string, x: number, z: number, yaw: number, s = 1, y = P) => items.push({ kind, x, y, z, yaw, s })
  const face = (x: number, z: number, toRoad: boolean) => { const k = kerbs.nearest(x, z); return k ? Math.atan2(k.nx, k.nz) + (toRoad ? 0 : Math.PI) : hash3(Math.round(x), Math.round(z), 1) * 6.28 }
  const grand: number[] = []; for (const r of city.roads) if (GRAND.has(r.c)) for (let i = 0; i < r.p.length; i += 2) grand.push(r.p[i]!, r.p[i + 1]!)
  const isGrand = (x: number, z: number) => { for (let i = 0; i < grand.length; i += 2) if (Math.abs(grand[i]! - x) < 16 && Math.abs(grand[i + 1]! - z) < 16) return true; return false }
  const roadSeg = city.roads.filter((r) => GRAND.has(r.c))
  const onGrand = (x: number, z: number) => isGrand(x, z) || roadSeg.some((r) => { for (let i = 0; i + 3 < r.p.length; i += 2) { const ax = r.p[i]!, az = r.p[i + 1]!, ex = r.p[i + 2]! - ax, ez = r.p[i + 3]! - az, t = Math.max(0, Math.min(1, ((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez || 1))); if ((ax + ex * t - x) ** 2 + (az + ez * t - z) ** 2 < 196) return true } return false })
  city.lamps.forEach(([x, z, yaw], i) => {
    if (yaw > 8) { put('lamp_dolphin', x, z, face(x, z, true)); heads.push([x, 3.12 + P, z, 0.8]); return }
    const g = onGrand(x, z); put(g ? 'lamp_regent' : 'lamp_lantern', x, z, yaw); heads.push([x, (g ? 5.6 : 4.2) + P, z, g ? 1.2 : 0.8])
    const h = hash3(i, 7, 7), tx = Math.cos(yaw), tz = -Math.sin(yaw)
    if (g && h < 0.06) for (let k = 0; k < 2; k++) put(h < 0.035 ? 'phone_box' : 'phone_box_k2', x + tx * (2.6 + k * 1.15), z + tz * (2.6 + k * 1.15), yaw + Math.PI)
    else if (g && h > 0.93) put('litter_bin', x + tx * 1.8, z + tz * 1.8, yaw)
    else if (h > 0.915 && g) put('advert_column', x - tx * 4, z - tz * 4, yaw)
  })
  const pts = (k: string) => city.points[k] ?? []
  for (const [x, z] of pts('bench')) put('bench', x, z, face(x, z, hash3(Math.round(x * 3), Math.round(z * 3), 2) < 0.5))
  for (const [x, z] of pts('post_box')) put('pillar_box', x, z, face(x, z, false))
  for (const [x, z] of pts('waste_basket')) put('litter_bin', x, z, face(x, z, false))
  for (const [x, z] of pts('bollard')) put('bollard', x, z, 0)
  for (const [x, z] of pts('bus_stop')) { const k = kerbs.nearest(x, z); if (k) put('bus_stop', k.x - k.nx * 0.55, k.z - k.nz * 0.55, Math.atan2(k.nx, k.nz)) }
  for (let i = 0; i < beacons.length; i += 2) put('belisha_beacon', beacons[i]!, beacons[i + 1]!, 0)
  const zebraAt = (x: number, z: number) => { for (let i = 0; i < beacons.length; i += 2) if (Math.abs(beacons[i]! - x) < 7 && Math.abs(beacons[i + 1]! - z) < 7) return true; return false }
  for (const [x, z, a, w] of city.crossings) { if (w < 5.5 || zebraAt(x, z)) continue; const tx = Math.sin(a), tz = Math.cos(a), cx = -tz, cz = tx, h = w / 2 + 0.65; for (const s of [-1, 1]) { const px = x + cx * s * h + tx * s * 1.9, pz = z + cz * s * h + tz * s * 1.9, k = kerbs.nearest(px, pz); if (k && k.d > 0.25 && k.d < 3) put('traffic_signal', px, pz, Math.atan2(tx * s, tz * s)) } }
  for (const [x, z] of pts('tree')) { const r = hash3(Math.round(x * 5), Math.round(z * 5), 4); put('tree' + Math.floor(r * 3), x, z, r * 40, 0.8 + 0.5 * hash3(Math.round(x * 5), Math.round(z * 5), 6)) }
  return { items, lampHeads: heads }
}
