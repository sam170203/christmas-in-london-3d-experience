import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { parseCity } from '@/world/city'
import { CollisionWorld, pointInRing } from '@/world/collide'
import { PathGraph, kerbWalks } from '@/world/graph'
import { Kerbs } from '@/world/scatter'
import { CrowdSim } from './crowdSim'
const city = parseCity(JSON.parse(readFileSync('public/data/city.json', 'utf8'))), walls = new CollisionWorld(); for (const b of city.buildings) if (b.chains.length) walls.addRing(b.p, 1, b.h); for (const r of city.river) walls.addRing(r, 0.01, 1.2)
const K = new Kerbs(city), road = (x: number, z: number) => { const q = K.nearest(x, z); return !!q && q.d < -0.3 }, g = new PathGraph({ walks: [...city.walks, ...kerbWalks(city, walls)] }, walls, road)
describe('crowd on Regent Street', () => {
  const s = new CrowdSim(g, walls, () => 1, 24); let ms = 0, inside = 0, onRoad = 0, still = 0, n = 0, near = 0, gone = 0
  for (let k = 0; k < 60 * 20; k++) { const t = performance.now(); s.update(0.05, -311, -166, 230, () => true, k === 0); ms += performance.now() - t; if (k % 40 || k < 100) continue; for (const p of s.people) { n++; if (!Number.isFinite(p.x)) gone++; if (road(p.x, p.z)) onRoad++; if (p.act === 'walk' && p.v < 0.15) still++; for (const o of s.people) if (o.id > p.id && Math.hypot(o.x - p.x, o.z - p.z) < 0.32) near++; if (k % 400 === 0) for (const b of city.buildings) if (b.chains.length && Math.hypot(b.cx - p.x, b.cz - p.z) < b.radius && pointInRing(b.p, p.x, p.z)) inside++ } }
  console.info({ people: s.people.length, msPerStep: ms / 1200, inside, onRoad: onRoad / n, still: still / n, overlapping: near / n })
  it('is busy, stays on the pavement and out of the walls', () => { expect(s.people.length).toBeGreaterThan(200); expect(gone).toBe(0); expect(inside).toBeLessThan(4); expect(onRoad / n).toBeLessThan(0.12) })
  it('keeps moving without walking through one another', () => { expect(still / n).toBeLessThan(0.12); expect(near / n).toBeLessThan(0.05); expect(ms / 1200).toBeLessThan(6) })
  it('has company of every kind', () => { const a = new Set(s.people.map((p) => p.act)); for (const k of ['walk', 'talk', 'photo', 'pose'] as const) expect(a.has(k), k).toBe(true); expect(s.people.some((p) => p.lead >= 0)).toBe(true) })
})
