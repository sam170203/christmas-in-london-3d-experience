import { describe, expect, it } from 'vitest'
import { CollisionWorld, pointInRing } from './collide'
describe('collision', () => {
  const w = new CollisionWorld(); w.addRing([0, 0, 10, 0, 10, 10, 0, 10]); w.addCircle(20, 0, 0.5)
  it('keeps a walker outside a building', () => { const q = w.sweep(-3, 5, 6, 0, 0.35); expect(q.x).toBeLessThanOrEqual(-0.34); expect(q.hit).toBeTruthy() })
  it('never tunnels, even at speed', () => { const q = w.sweep(-30, 5, 100, 0, 0.35); expect(q.x).toBeLessThan(0) })
  it('slides along walls', () => { const q = w.sweep(-0.3, 5, 1, 3, 0.35); expect(q.z).toBeGreaterThan(7) })
  it('goes round lamp posts', () => { const q = w.resolve(20.2, 0.1, 0.35); expect(Math.hypot(q.x - 20, q.z)).toBeGreaterThanOrEqual(0.849) })
  it('casts rays to walls', () => { expect(w.ray(-5, 5, 1, 0, 50)).toBeCloseTo(5); expect(w.ray(-5, 5, -1, 0, 50)).toBe(50) })
  it('knows inside from outside', () => { expect(pointInRing([0, 0, 10, 0, 10, 10, 0, 10], 5, 5)).toBe(true); expect(pointInRing([0, 0, 10, 0, 10, 10, 0, 10], 15, 5)).toBe(false) })
})
