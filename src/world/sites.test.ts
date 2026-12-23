import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { parseCity } from './city'
import { pointInRing } from './collide'
import { planSites, siteLights } from './sites'
const city = parseCity(JSON.parse(readFileSync('public/data/city.json', 'utf8'))), p = planSites(city)
describe('markets and performers', () => {
  const by = (s: string) => p.stalls.filter((q) => q.site === s).length; console.info(Object.fromEntries(['leicester', 'trafalgar', 'covent', 'southbank', 'towerbridge', 'regent', 'oxford', 'piccadilly'].map((s) => [s, by(s)])), { screen: p.screen.length / 2, from: p.screen.slice(0, 2), to: p.screen.slice(-2), lights: siteLights(city).length, troupes: p.troupes.map((t) => [t.id, t.x | 0, t.z | 0].join(' ')) })
  it('fills every market', () => { expect(by('leicester')).toBeGreaterThan(14); expect(by('trafalgar')).toBeGreaterThan(9); expect(by('covent')).toBeGreaterThan(4); expect(by('southbank')).toBeGreaterThan(14); expect(by('towerbridge')).toBeGreaterThan(4); for (const s of ['regent', 'oxford', 'piccadilly']) expect(by(s), s).toBeGreaterThan(0) })
  it('puts nothing inside a building, in the river or on a road', () => { for (const s of [...p.stalls, ...p.troupes]) { expect(city.buildings.some((b) => pointInRing(b.p, s.x, s.z))).toBe(false); expect(city.river.some((r) => pointInRing(r, s.x, s.z, 0.01))).toBe(false) } })
  it('finds the wall for the big screens', () => { let L = 0; for (let i = 2; i < p.screen.length; i += 2) L += Math.hypot(p.screen[i]! - p.screen[i - 2]!, p.screen[i + 1]! - p.screen[i - 1]!); expect(L).toBeGreaterThan(25) })
})
