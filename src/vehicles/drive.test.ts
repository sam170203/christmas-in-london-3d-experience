import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { parseCity } from '@/world/city'
import { CollisionWorld, pointInRing } from '@/world/collide'
import { mulberry } from '@/world/random'
import { SPECS, newPose, step } from './drive'
const none = new CollisionWorld()
describe('driving', () => {
  it('pulls away, turns right with D, brakes, then reverses', () => { const c = newPose(0, 0, 0), s = SPECS.cab; for (let i = 0; i < 240; i++) step(c, s, { go: 1, steer: 0, hand: false }, 1 / 60, none, []); expect(c.z).toBeLessThan(-12); expect(c.v).toBeGreaterThan(6); expect(c.v).toBeLessThan(s.top); for (let i = 0; i < 60; i++) step(c, s, { go: 0.3, steer: 1, hand: false }, 1 / 60, none, []); expect(c.h).toBeGreaterThan(0.2); expect(c.x).toBeGreaterThan(0.3); let t = 0; while (c.v > 0.01 && t++ < 300) step(c, s, { go: -1, steer: 0, hand: false }, 1 / 60, none, []); expect(t).toBeLessThan(120); for (let i = 0; i < 120; i++) step(c, s, { go: -1, steer: 0, hand: false }, 1 / 60, none, []); expect(c.v).toBeLessThan(-1); expect(c.v).toBeGreaterThan(-4) })
  it('always stops for somebody in the road', () => { for (const k of ['bus', 'cab', 'car'] as const) { const c = newPose(0, 0, 0), s = SPECS[k]; const man = -60; for (let i = 0; i < 1500; i++) step(c, s, { go: 1, steer: 0, hand: false }, 1 / 60, none, [], c.z - s.len / 2 - man, false); expect(c.z - s.len / 2 - man, k).toBeGreaterThan(0.6); expect(c.v).toBeLessThan(0.05) } })
  it('cannot be driven through a building, however badly it is driven', () => {
    const city = parseCity(JSON.parse(readFileSync('public/data/city.json', 'utf8'))), w = new CollisionWorld(), solid = city.buildings.filter((b) => b.chains.length && Math.hypot(b.cx + 100, b.cz + 50) < 420); for (const b of solid) w.addRing(b.p, 1, b.h); const rnd = mulberry(5); let inside = 0, far = 0
    for (const k of ['bus', 'cab', 'car'] as const) { const c = newPose(-311, -170, -0.42), s = SPECS[k]; let go = 1, st = 0; const x0 = c.x, z0 = c.z; for (let i = 0; i < 60 * 45; i++) { if (i % 50 === 0) { go = rnd() < 0.8 ? 1 : -1; st = rnd() * 2 - 1 } step(c, s, { go, steer: st, hand: rnd() < 0.05 }, 1 / 60, w, []); if (i % 10 === 0) for (const b of solid) if (Math.hypot(b.cx - c.x, b.cz - c.z) < b.radius && pointInRing(b.p, c.x, c.z)) inside++; far = Math.max(far, Math.hypot(c.x - x0, c.z - z0)) } }
    expect(inside).toBe(0); expect(far).toBeGreaterThan(15)
  })
})
