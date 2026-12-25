import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { parseCity } from './city'
import { buildLanes, livelyLanes, sample } from './lanes'
const L = buildLanes(parseCity(JSON.parse(readFileSync('public/data/city.json', 'utf8')))), ok = livelyLanes(L)
describe('the way by road', () => {
  /** can a vehicle that needs `wide` metres go from one place to the other? */
  const way = (wide: number, a: [number, number], b: [number, number]) => {
    const use = (i: number) => !!ok[i] && L[i]!.width >= wide, near = ([x, z]: [number, number]) => { const out: number[] = []; L.forEach((l, i) => { if (!use(i)) return; for (let s = 0; s <= l.len; s += 4) { const [p, q] = sample(l, s); if (Math.hypot(p - x, q - z) < 16) { out.push(i); return } } }); return out }
    const seen = new Set(near(a)), q = [...seen], goal = new Set(near(b)); expect(q.length).toBeGreaterThan(0); expect(goal.size).toBeGreaterThan(0); while (q.length) for (const j of L[q.pop()!]!.next) if (use(j) && !seen.has(j)) { seen.add(j); q.push(j) }
    return [...goal].some((i) => seen.has(i))
  }
  const regent: [number, number] = [-300, -155], tower: [number, number] = [2150, 222]
  for (const [who, wide] of [['the bus', 5], ['a cab', 0]] as const) it(`takes ${who} from Regent Street to Tower Bridge`, () => { expect(way(wide, regent, tower)).toBe(true) }) // coming back, the real one-way streets lead away from the map: drive yourself, or use the map
})
