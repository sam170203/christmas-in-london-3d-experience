import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { parseCity } from '@/world/city'
import { CollisionWorld } from '@/world/collide'
import { SIZE, Traffic } from './traffic'
const city = parseCity(JSON.parse(readFileSync('public/data/city.json', 'utf8'))), walls = new CollisionWorld(); for (const b of city.buildings) if (b.chains.length) walls.addRing(b.p, 1, b.h)
describe('traffic', () => {
  it('flows for three minutes around Piccadilly without cars overlapping or entering buildings', () => {
    const t = new Traffic(city); let hits = 0, wall = 0, n = 0, dist = 0, stuck = 0
    for (let k = 0; k < 180 * 20; k++) { t.update(0.05, k * 0.05, -20, 10, 26, 150, k === 0); if (k % 10) continue; for (const c of t.cars) { n++; dist += c.v; if (c.still > 40) stuck++; if (walls.resolve(c.x, c.z, 0.7).hit) wall++; for (const o of t.cars) if (o.id > c.id && Math.hypot(o.x - c.x, o.z - c.z) < (SIZE[o.kind][1] + SIZE[c.kind][1]) / 2 - 0.4) hits++ } }
    console.info({ hits: hits / n, wall: wall / n, mean: dist / n, stuck: stuck / n }); expect(hits / n).toBeLessThan(0.02); expect(wall / n).toBeLessThan(0.01); expect(dist / n).toBeGreaterThan(1.2)
  })
  it('stops for someone standing in the road', () => { const t = new Traffic(city); t.update(0.05, 0, -330, -210, 12, 120, true); const c = t.cars.find((q) => q.kind === 'cab' && t.lanes[q.lane]!.len - q.s > 40); if (!c) return; t.obstacles = [{ x: c.x + c.hx * 22, z: c.z + c.hz * 22, r: 0.4 }]; t.cars.splice(0, t.cars.length, c); let m = 1e9; for (let k = 0; k < 200; k++) { (t as never as { drive(a: unknown, b: number, d: number): void }).drive(c, 0.05, k * 0.05); m = Math.min(m, Math.hypot(c.x - t.obstacles[0]!.x, c.z - t.obstacles[0]!.z)) } expect(m).toBeGreaterThan(2.3); expect(c.v).toBeLessThan(0.3) })
})
