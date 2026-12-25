import * as THREE from 'three'
import { describe, expect, it } from 'vitest'
import { CityStream } from './CityStream'
import { UNIT_STRIDE } from './tileBuilder'
type Grow = { grow(b: { geo: THREE.InstancedBufferGeometry; buf: THREE.InstancedInterleavedBuffer; cap: number; n: number }, need: number): void }
describe('building parts', () => {
  it('lets go of the old drawing limit when a street needs more of them', () => {
    // three.js remembers how many copies the first buffer held, and only forgets it on dispose: without that, new windows are never drawn
    const s = Object.create(CityStream.prototype) as Grow, geo = new THREE.InstancedBufferGeometry(), b = { geo, buf: null as never as THREE.InstancedInterleavedBuffer, cap: 0, n: 0 }; let forgotten = 0; geo.addEventListener('dispose', () => forgotten++)
    s.grow(b, 40); const first = b.cap; (b.buf.array as Float32Array).fill(7, 0, UNIT_STRIDE); b.n = 1; forgotten = 0; s.grow(b, first + 1)
    expect(b.cap).toBeGreaterThan(first); expect((b.buf.array as Float32Array)[UNIT_STRIDE - 1]).toBe(7); expect(forgotten).toBe(1)
  })
})
