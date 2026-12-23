/** River walls, parapets and the arches of Waterloo Bridge, extruded from the shoreline. Runs in the worker. */
import type { City } from './city'
import { MeshBuilder, type MeshArrays } from './meshBuilder'
import { M } from './layout'
import { pointInRing } from './collide'
import { clearOfFootbridges } from './bridges'
type V3 = [number, number, number]
export function buildEmbankment(city: City): MeshArrays[] {
  const cells = new Map<string, MeshBuilder>(), P = 0.12
  const cell = (x: number, z: number) => { const k = `${Math.floor(x / 200)}_${Math.floor(z / 200)}`; let b = cells.get(k); if (!b) cells.set(k, (b = new MeshBuilder())); return b }
  const bridges = city.bridge.map((r) => Float32Array.from(r, (v) => v / 100))
  for (const ring of city.river) {
    const n = ring.length / 2; let s0 = 0, on = false
    for (let i = 0; i < n; i++) {
      const px = ring[i * 2]! / 100, pz = ring[i * 2 + 1]! / 100, ex = ring[((i + 1) % n) * 2]! / 100 - px, ez = ring[((i + 1) % n) * 2 + 1]! / 100 - pz
      for (const [f0, f1] of clearOfFootbridges(px, pz, px + ex, pz + ez, 2.62)) {
      const ax = px + ex * f0, az = pz + ez * f0, bx = px + ex * f1, bz = pz + ez * f1, L = Math.hypot(bx - ax, bz - az); if (L < 0.05) continue
      if (ax < -900 || ax > 2900) { continue }
      const wx = (bz - az) / L, wz = -(bx - ax) / L, mx = (ax + bx) / 2 - wx * 1.5, mz = (az + bz) / 2 - wz * 1.5, bridge = bridges.findIndex((b) => pointInRing(b, mx, mz))
      if (bridge >= 0 && !on) s0 = 0; on = bridge >= 0; const isWaterloo = bridge === 0 || (bridge >= 0 && L > 100), big = on && isWaterloo
      const step = big ? 2 : 6, m = Math.max(1, Math.ceil(L / step))
      for (let k = 0; k < m; k++) {
        const t0 = k / m, t1 = (k + 1) / m, x0 = ax + (bx - ax) * t0, z0 = az + (bz - az) * t0, x1 = ax + (bx - ax) * t1, z1 = az + (bz - az) * t1, b = cell(x0, z0), at = (x: number, z: number, o: number, y: number): V3 => [x + wx * o, y, z + wz * o]
        const l0 = s0 + L * t0, l1 = s0 + L * t1, span = L / Math.max(1, Math.round(L / 48)), arch = (l: number) => { const u = ((l / span) % 1) * 2 - 1; return Math.abs(u) > 0.93 ? -7 : -5.1 + 3.9 * Math.sqrt(1 - (u / 0.93) ** 2) }
        const lo0 = on ? (big ? arch(L * t0) : -0.9) : -7, lo1 = on ? (big ? arch(L * t1) : -0.9) : -7
        // looking from the water: outward normal = +w. Order b,a so that the face looks at the river
        b.tint = on ? [0.95, 0.94, 0.9] : [0.72, 0.71, 0.68]; const wm = on ? M.PORTLAND : M.GRANITE
        const q = (p: V3, r: V3, u: V3, v: V3, mt: number, w: number, h: number, ao: [number, number, number, number] = [1, 1, 1, 1]) => b.quad(p, r, u, v, mt, [[0, 0], [w, 0], [w, h], [0, h]], ao), w = l1 - l0
        q(at(x1, z1, 0, lo1), at(x0, z0, 0, lo0), at(x0, z0, 0, P), at(x1, z1, 0, P), wm, w, 6, on ? [1, 1, 1, 1] : [0.45, 0.45, 1, 1])
        // parapet: plinth, wall, coping
        const H = on ? 1.12 : 1.02, T = -0.34; q(at(x1, z1, 0.04, P - 0.2), at(x0, z0, 0.04, P - 0.2), at(x0, z0, 0.04, P + H), at(x1, z1, 0.04, P + H), wm, w, H); q(at(x0, z0, T, P), at(x1, z1, T, P), at(x1, z1, T, P + H), at(x0, z0, T, P + H), wm, w, H, [0.75, 0.75, 1, 1])
        b.tint = [0.85, 0.84, 0.8]; q(at(x0, z0, T - 0.06, P + H), at(x1, z1, T - 0.06, P + H), at(x1, z1, T - 0.06, P + H + 0.13), at(x0, z0, T - 0.06, P + H + 0.13), wm, w, 0.13); q(at(x1, z1, 0.1, P + H), at(x0, z0, 0.1, P + H), at(x0, z0, 0.1, P + H + 0.13), at(x1, z1, 0.1, P + H + 0.13), wm, w, 0.13); q(at(x0, z0, T - 0.06, P + H + 0.13), at(x1, z1, T - 0.06, P + H + 0.13), at(x1, z1, 0.1, P + H + 0.13), at(x0, z0, 0.1, P + H + 0.13), wm, w, 0.5)
      }
      s0 += L
      }
    }
  }
  return [...cells.values()].map((b) => b.build())
}
