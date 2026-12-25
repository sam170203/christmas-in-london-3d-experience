import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { CollisionWorld } from './collide'
import { MARKET, inMarket, marketWalks, underMarketRoof } from './market'
import { parseCity } from './city'
import { planSites } from './sites'
const meta = JSON.parse(readFileSync('public/models/landmarks/landmarks.json', 'utf8')).covent_market as { position: number[]; yaw: number; collision: { poly: [number, number][] }[]; columns: Record<'granite' | 'iron', [number, number][]> }
const solid = () => { const w = new CollisionWorld(); for (const c of meta.collision) w.addRing(c.poly.flatMap(([x, z]) => inMarket(x, z)), 1); for (const [x, z] of meta.columns.granite) w.addCircle(...inMarket(x, z), 0.44); for (const [x, z] of meta.columns.iron) w.addCircle(...inMarket(x, z), 0.2); return w }
const plan = planSites(parseCity(JSON.parse(readFileSync('public/data/city.json', 'utf8')))), here = plan.stalls.filter((s) => underMarketRoof(s.x, s.z))
describe('Covent Garden Market', () => {
  it('stands where the model stands', () => { expect(meta.position[0]).toBeCloseTo(MARKET.x, 3); expect(meta.position[2]).toBeCloseTo(MARKET.z, 3); expect(meta.yaw).toBeCloseTo(MARKET.yaw, 4) })
  it('has its rows of stalls and its choir, clear of walls and columns', () => { const w = solid(); expect(here.length).toBeGreaterThan(18); for (const s of here) expect(w.resolve(s.x, s.z, 1.1).hit).toBeFalsy(); const c = plan.troupes.find((t) => t.id === 'market')!; expect(underMarketRoof(c.x, c.z)).toBe(true) })
  it('can be walked from end to end', () => {
    const w = solid(); for (const s of here) w.addCircle(s.x, s.z, 1.5)
    const bad: string[] = []; for (const p of marketWalks()) for (let i = 0; i + 3 < p.p.length; i += 2) for (let t = 0; t <= 1; t += 0.1) { const x = p.p[i]! + (p.p[i + 2]! - p.p[i]!) * t, z = p.p[i + 1]! + (p.p[i + 3]! - p.p[i + 1]!) * t; if (w.resolve(x, z, 0.3).hit) { const dx = x - MARKET.x, dz = z - MARKET.z, c = Math.cos(MARKET.yaw), n = Math.sin(MARKET.yaw); bad.push(`${(dx * c - dz * n).toFixed(1)},${(dx * n + dz * c).toFixed(1)}`) } }
    expect(bad).toEqual([])
  })
})
