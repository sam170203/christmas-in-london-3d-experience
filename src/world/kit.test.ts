import * as THREE from 'three'
import { describe, expect, it } from 'vitest'
import { buildKit, TWO_SIDED } from './kit'
import { U } from './layout'
import { mulberry } from './random'
const STANDS = new Set<number>([U.BALUSTRADE, U.URN, U.DORMER, U.CHIMNEY])
/** Looks at every piece of a building from the street and counts the rays that meet the back of a face first: there one would see straight through it. */
export function holes(lod: number) {
  const kit = buildKit(lod), out: Record<string, { share: number; at: string }> = {}, name = (id: number) => Object.entries(U).find(([, v]) => v === id)![0], n = new THREE.Vector3()
  for (const [id, u] of kit) {
    if (TWO_SIDED.has(id) || id === U.FLAG || id === U.SIGN) continue
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(u.mesh.position, 3)); g.setIndex(new THREE.BufferAttribute(u.mesh.index, 1)); g.computeBoundingBox()
    const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide })), b = g.boundingBox!, R = mulberry(id + 7), rc = new THREE.Raycaster(), from = new THREE.Vector3(), to = new THREE.Vector3(), bad = new Map<string, number>(); let hit = 0, back = 0
    // shops are met at eye height, windows from below, and what stands on a ledge has the ledge under it
    const base = id >= 20 && id <= 33 ? 1.65 : STANDS.has(id) ? 1.2 : -4
    for (let k = 0; k < 500; k++) {
      from.set((R() - 0.5) * 9, base + (R() - 0.5) * 0.6, b.max.z + 2 + R() * 4); to.set(b.min.x + (b.max.x - b.min.x) * R(), b.min.y + (b.max.y - b.min.y) * R(), b.min.z + (b.max.z - b.min.z) * R() * 0.9); if (Math.abs(to.x) > u.w / 2) continue
      rc.set(from, n.copy(to).sub(from).normalize()); const h = rc.intersectObject(m, false)[0]; if (!h) continue; hit++
      
      if (h.point.z < -0.001) { const t = -from.z / rc.ray.direction.z, x = from.x + rc.ray.direction.x * t, y = from.y + rc.ray.direction.y * t; if (Math.abs(x) > u.w / 2 - 0.01 || y < 0.01 || y > u.h - 0.01) { hit--; continue } } // that ray meets the wall around the opening first
      if (h.face!.normal.dot(rc.ray.direction) > 0.02 && h.point.z > b.min.z + 0.01) { back++; const q = [h.point.x, h.point.y, h.point.z].map((v) => v.toFixed(1)).join(','); bad.set(q, (bad.get(q) ?? 0) + 1) }
    }
    if (back / Math.max(1, hit) > 0.045) out[name(id)] = { share: +(back / hit).toFixed(3), at: [...bad].sort((x, y) => y[1] - x[1]).slice(0, 4).map((x) => x.join(' x')).join(' | ') }
  }
  return out
}
describe('building pieces', () => {
  it.each([0, 1])('have no face one can see through from the street (detail %i)', (lod) => { expect(holes(lod)).toEqual({}) })
})
