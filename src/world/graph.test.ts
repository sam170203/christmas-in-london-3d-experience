import { readFileSync } from 'node:fs'
import { beforeAll, describe, expect, it } from 'vitest'
import { parseCity, type City } from './city'
import { CollisionWorld, pointInRing } from './collide'
import { PathGraph, kerbWalks, pathLength } from './graph'
import { Kerbs } from './scatter'
import { buildLanes, livelyLanes } from './lanes'
import { PLACES } from '@/config/places'
let extra: City['walks'] = [], ms = 0, city: City, walls: CollisionWorld, g: PathGraph
beforeAll(() => { city = parseCity(JSON.parse(readFileSync('public/data/city.json', 'utf8'))); walls = new CollisionWorld(); for (const b of city.buildings) if (b.chains.length) walls.addRing(b.p, 1, b.h); for (const r of city.river) walls.addRing(r, 0.01, 1.2); const k = new Kerbs(city); extra = kerbWalks(city, walls); const t = performance.now(); g = new PathGraph({ walks: [...city.walks, ...extra] }, walls, (x, z) => { const q = k.nearest(x, z); return !!q && q.d < -0.3 }); ms = performance.now() - t })
describe('London is one connected walk', () => {
  it('reaches every district on foot from Regent Street', () => { const a = PLACES[0]!.arrive; for (const p of PLACES) { const r = g.route(a[0], a[1], p.arrive[0], p.arrive[1]); expect(r, p.name).toBeTruthy(); expect(pathLength(r!), p.name).toBeGreaterThan(p.id === 'regent' ? -1 : 20) } })
  it('drops nobody inside a building', () => { for (const p of PLACES) { const inside = city.buildings.filter((b) => b.chains.length && pointInRing(b.p, p.arrive[0], p.arrive[1])); expect(inside.map((b) => b.name), p.name).toEqual([]); const q = walls.resolve(p.arrive[0], p.arrive[1], 0.6); expect(q.hit, p.name).toBeNull(); expect(city.river.some((r) => pointInRing(r, p.arrive[0], p.arrive[1], 0.01)), p.name).toBe(false) } })
})
describe('pavements', () => {
  it('line the streets without touching a wall, and build quickly', () => { expect(extra.length).toBeGreaterThan(200); expect(ms).toBeLessThan(6000); let bad = 0, n = 0; for (const w of extra) for (let i = 0; i < w.p.length; i += 2) { n++; if (walls.resolve(w.p[i]!, w.p[i + 1]!, 0.3).hit) bad++ } console.info('pavement points', n, 'graph', g.x.length, ms | 0, 'ms'); expect(bad / n).toBeLessThan(0.02) })
})
describe('traffic lanes', () => {
  it('has a large set of lanes that never dead-end', () => { const l = buildLanes(city), ok = livelyLanes(l); const n = ok.reduce((a, b) => a + b, 0); expect(n).toBeGreaterThan(250); for (let i = 0; i < l.length; i++) if (ok[i]) expect(l[i]!.next.some((j) => ok[j])).toBe(true) })
  it('keeps left', () => { const l = buildLanes({ roads: [{ p: [0, 0, 0, 100], w: 8, o: 0, c: 'primary', n: 0 }] }); expect(l[0]!.p[0]).toBeGreaterThan(1); expect(l[1]!.p[0]).toBeLessThan(-1) })
})
