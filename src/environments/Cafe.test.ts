import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { parseCity } from '@/world/city'
import { CollisionWorld, pointInRing } from '@/world/collide'
import { cafeDoors } from './Cafe'
const city = parseCity(JSON.parse(readFileSync('public/data/city.json', 'utf8'))), walls = new CollisionWorld(8)
for (const b of city.buildings) { const n = b.p.length / 2; for (let i = 0; i < n; i++) { const j = (i + 1) % n; walls.addSegment(b.p[i * 2]!, b.p[i * 2 + 1]!, b.p[j * 2]!, b.p[j * 2 + 1]!) } }
const doors = cafeDoors({ city, walls })
describe('cafés one can step into', () => {
  it('has plenty, each with a name', () => { console.info(doors.length, 'cafés'); expect(doors.length).toBeGreaterThan(40); expect(doors.every((d) => d.name.length > 2)).toBe(true) })
  it('opens onto the street, with the room behind it', () => {
    for (const d of doors) {
      expect(Math.hypot(d.nx, d.nz)).toBeCloseTo(1, 3)
      expect(city.buildings.some((b) => pointInRing(b.p, d.x + d.nx * 1.3, d.z + d.nz * 1.3))).toBe(false)
      expect(city.buildings.some((b) => pointInRing(b.p, d.x - d.nx * 0.6, d.z - d.nz * 0.6))).toBe(true)
    }
  })
})
