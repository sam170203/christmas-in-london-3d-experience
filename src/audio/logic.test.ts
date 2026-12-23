import { describe, expect, it } from 'vitest'
import { Chance, Playlist, Shuffle, StepClock, VehicleEvents, bedTargets, engineMix, falloff, leadingSilence, makeSeamless, musicTone, nearbySpot, outsideTone, periodicWindow, pickEmitters, rng, voiceRate } from './logic'
import type { AudioContextState, VehicleState } from './types'

const SR = 44100
const base: AudioContextState = { zones: {}, gait: 'idle', surface: 'stone', indoors: 0, river: 0, crowd: 0, traffic: 0, wind: 0, snow: 0, vehicle: null }
const bus: VehicleState = { kind: 'bus', rpm01: 0.5, speed: 8, throttle: 0.6, brake: 0, inside: true }

describe('loops', () => {
  it('folds noise into a loop with no jump and no dip', () => {
    const r = rng(3), n = SR * 6, x = new Float32Array(n)
    let y = 0
    for (let i = 0; i < n; i++) { y += (r() * 2 - 1 - y) * 0.2; x[i] = y }
    const lead = 1105, padded = new Float32Array(n + lead)
    padded.set(x, lead)
    const o = makeSeamless([padded], SR, 1.5)[0]!
    expect(o.length).toBeLessThanOrEqual(n - 1.5 * SR + 2)
    let typical = 0
    for (let i = 1; i < o.length; i++) typical = Math.max(typical, Math.abs(o[i]! - o[i - 1]!))
    expect(Math.abs(o[0]! - o[o.length - 1]!)).toBeLessThanOrEqual(typical)
    const rms = (a: number, b: number) => Math.sqrt(o.subarray(a, b).reduce((s, v) => s + v * v, 0) / (b - a))
    expect(rms(0, 1.5 * SR) / rms(2 * SR, 3.5 * SR)).toBeGreaterThan(0.85)
    expect(rms(0, 1.5 * SR) / rms(2 * SR, 3.5 * SR)).toBeLessThan(1.15)
  })
  it('keeps a matching tone intact with the linear curve', () => {
    const n = SR * 3, x = new Float32Array(n), f = 100                      // whole periods in the overlap
    for (let i = 0; i < n; i++) x[i] = Math.sin(2 * Math.PI * f * i / SR + 0.4)
    const o = makeSeamless([x], SR, 0.5, 'linear')[0]!
    for (let i = 0; i < 200; i++) expect(Math.abs(o[i]! - x[i]!)).toBeLessThan(0.01)
  })
  it('finds codec delay but never eats real sound', () => {
    const x = new Float32Array(5000); x[700] = 0.1
    expect(leadingSilence([x], 3000)).toBe(700)
    expect(leadingSilence([x], 300)).toBe(300)
  })
  it('keeps engine loops exactly one period long', () => {
    const w = periodicWindow({ mode: 'periodic', start: 0.15, end: 4.15 }, 0.026, 4.33)
    expect(w.end - w.start).toBeCloseTo(4, 9)
    expect(w.end).toBeLessThanOrEqual(4.33)
    expect(periodicWindow({ mode: 'periodic', start: 0.15, end: 4.15 }, 0.026, 4.16).end).toBeLessThanOrEqual(4.16)
  })
})

describe('mix', () => {
  it('follows the world', () => {
    const a = bedTargets({ ...base, crowd: 1, traffic: 1, zones: { oxford: 1 } }), b = bedTargets({ ...base, river: 1, zones: { southbank: 1 } })
    expect(a.amb_street_busy).toBeGreaterThan(0.6); expect(a.amb_crowd).toBeGreaterThan(0.6); expect(a.amb_river).toBe(0)
    expect(b.amb_river).toBeGreaterThan(0.6); expect(b.amb_cafe).toBe(0)
  })
  it('never leaves 0..1, even with bad input', () => {
    for (const v of [-3, 0, 0.5, 1, 9, NaN]) for (const x of Object.values(bedTargets({ ...base, crowd: v, traffic: v, river: v, snow: v, wind: v, indoors: v, zones: { covent: v } }))) { expect(x).toBeGreaterThanOrEqual(0); expect(x).toBeLessThanOrEqual(1) }
  })
  it('muffles the street indoors and the music in a bus', () => {
    expect(outsideTone({ ...base, indoors: 1 }).cutoff).toBeLessThan(1000)
    expect(musicTone({ ...base, vehicle: bus }, 0).cutoff).toBeLessThan(musicTone(base, 0).cutoff)
    expect(musicTone({ ...base, vehicle: bus }, 0).gain).toBeLessThan(1)
    expect(musicTone(base, 1).gain).toBeLessThan(0.15)
  })
  it('crossfades engine layers at constant power', () => {
    for (let r = 0; r <= 1; r += 0.1) { const m = engineMix({ ...bus, rpm01: r, throttle: 1 }, [0.9, 1.3], [0.7, 1.4]); expect((m.idle / 0.8) ** 2 + m.drive ** 2).toBeCloseTo(1, 5) }
    expect(engineMix({ ...bus, rpm01: 1 }, [0.9, 1.3], [0.7, 1.4]).driveRate).toBeCloseTo(1.4)
  })
})

describe('emitters', () => {
  it('fades to nothing at the radius', () => {
    expect(falloff(0, 30)).toBe(1); expect(falloff(30, 30)).toBe(0); expect(falloff(10, 0)).toBe(0)
    let p = 1; for (let d = 0; d < 31; d += 0.5) { const g = falloff(d, 30); expect(g).toBeLessThanOrEqual(p); p = g }
  })
  it('keeps only the nearest few', () => {
    const e = Array.from({ length: 9 }, (_, i) => ({ id: `e${i}`, sound: 'x', x: i * 5, y: 0, z: 0, radius: 40 }))
    expect(pickEmitters(e, 0, 0, 0, 3, new Set()).map(h => h.id)).toEqual(['e0', 'e1', 'e2'])
    expect(pickEmitters(e, 500, 0, 0, 3, new Set())).toEqual([])
  })
})

describe('people', () => {
  it('walks at a human pace and stops cleanly', () => {
    const count = (g: 'walk' | 'run') => { const s = new StepClock(rng(1)); let n = 0; for (let i = 0; i < 600; i++) if (s.update(1 / 60, g)) n++; return n / 10 }
    expect(count('walk')).toBeGreaterThan(1.6); expect(count('walk')).toBeLessThan(2.1)
    expect(count('run')).toBeGreaterThan(2.4); expect(count('run')).toBeLessThan(3)
    const s = new StepClock(rng(1)); let n = 0
    for (let i = 0; i < 25; i++) s.update(1 / 60, 'walk')
    for (let i = 0; i < 600; i++) if (s.update(1 / 60, 'idle')) n++
    expect(n).toBeLessThanOrEqual(1)
  })
  it('alternates feet with uneven timing', () => {
    const s = new StepClock(rng(5)), t: number[] = [], side: number[] = []
    for (let i = 0; i < 6000; i++) { const q = s.update(1 / 240, 'walk'); if (q) { t.push(i / 240); side.push(q.side) } }
    for (let i = 1; i < side.length; i++) expect(side[i]).toBe(-side[i - 1]!)
    const gaps = t.slice(1).map((x, i) => x - t[i]!)
    expect(Math.max(...gaps) - Math.min(...gaps)).toBeGreaterThan(0.02)
  })
  it('does not repeat itself', () => {
    const s = new Shuffle(24, 10, rng(2)), last: number[] = []
    for (let i = 0; i < 300; i++) { const k = s.next(); expect(last.slice(-10)).not.toContain(k); last.push(k) }
    const p = new Playlist(4, rng(4)); const seq = Array.from({ length: 40 }, () => p.next())
    for (let i = 0; i < 40; i += 4) expect(new Set(seq.slice(i, i + 4)).size).toBe(4)
    for (let i = 1; i < 40; i++) expect(seq[i]).not.toBe(seq[i - 1])
    expect(new Shuffle(1, 0, rng(1)).next()).toBe(0); expect(new Shuffle(0).next()).toBe(-1)
  })
  it('speaks more often in a throng, and never on an empty street', () => {
    const run = (crowd: number) => { const c = new Chance(rng(9)), q = voiceRate({ ...base, crowd }); let n = 0; for (let i = 0; i < 6000; i++) if (c.update(0.1, q)) n++; return n }
    expect(run(0)).toBe(0); expect(run(1)).toBeGreaterThan(50); expect(run(1)).toBeLessThan(100); expect(run(0.3)).toBeLessThan(run(1))
    expect(voiceRate({ ...base, crowd: 1, vehicle: bus })).toBe(0)
  })
  it('places passers-by beside or behind', () => {
    const r = rng(11)
    for (let i = 0; i < 200; i++) { const p = nearbySpot({ x: 5, y: 1.6, z: 2, fx: 0, fz: -1 }, r), d = Math.hypot(p.x - 5, p.z - 2); expect(d).toBeGreaterThan(3); expect(d).toBeLessThan(10); expect((-(p.z - 2)) / d).toBeLessThan(0.75) }
  })
})

describe('vehicle moments', () => {
  it('has doors, brakes and air', () => {
    const e = new VehicleEvents(), out: string[] = []
    const run = (v: VehicleState | null, n = 1) => { for (let i = 0; i < n; i++) out.push(...e.update(1 / 60, v)) }
    run(null, 5); run({ ...bus, speed: 0 }, 5); run({ ...bus, speed: 8 }, 30); run({ ...bus, speed: 3, brake: 0.9, throttle: 0 }, 30); run({ ...bus, speed: 0, brake: 1 }, 10); run(null, 3)
    expect(out).toEqual(['car_door', 'brake_squeal', 'air_hiss', 'car_door'])
  })
})
