/** Everything about the sound engine that can be decided without a browser. */
import type { AudioContextState, EmitterSpec, Gait, LoopRule, Surface, VehicleState, ZoneId } from './types'

export const clamp01 = (x: number): number => (x > 0 ? (x < 1 ? x : 1) : 0)         // NaN becomes 0
export const lerp = (a: number, b: number, t: number): number => a + (b - a) * t
export const smooth = (a: number, b: number, x: number): number => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t) }

/** Small deterministic generator so that behaviour can be tested. */
export const rng = (seed: number) => {
  let a = seed >>> 0
  return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296 }
}

/* ------------------------------------------------------------------ seamless loops */

/** Number of leading samples that are codec delay (digital near-silence), never more than `max`. */
export function leadingSilence(ch: Float32Array[], max: number, eps = 1e-4): number {
  const n = Math.min(max, ch[0]?.length ?? 0)
  for (let i = 0; i < n; i++) for (const c of ch) if (Math.abs(c[i]!) > eps) return i
  return n
}
export function trailingSilence(ch: Float32Array[], max: number, eps = 1e-4): number {
  const len = ch[0]?.length ?? 0, n = Math.min(max, len)
  for (let i = 0; i < n; i++) for (const c of ch) if (Math.abs(c[len - 1 - i]!) > eps) return i
  return n
}

/**
 * Folds the last `overlap` seconds over the beginning, so the result repeats without a click or a dip.
 * 'power' suits noise-like recordings (the two ends are unrelated), 'linear' suits material that already matches.
 */
export function makeSeamless(ch: Float32Array[], sampleRate: number, overlap: number, curve: 'power' | 'linear' = 'power'): Float32Array<ArrayBuffer>[] {
  const pad = Math.round(sampleRate * 0.08), a = leadingSilence(ch, pad), z = trailingSilence(ch, pad)
  const len = (ch[0]?.length ?? 0) - a - z
  const n = Math.max(0, Math.min(Math.round(overlap * sampleRate), Math.floor(len / 2)))
  const out = len - n
  return ch.map(c => {
    const o = new Float32Array(Math.max(out, 0))
    o.set(c.subarray(a, a + out))
    for (let i = 0; i < n; i++) {
      const t = (i + 0.5) / n
      const up = curve === 'power' ? Math.sin(t * Math.PI / 2) : t, dn = curve === 'power' ? Math.cos(t * Math.PI / 2) : 1 - t
      o[i] = c[a + i]! * up + c[a + out + i]! * dn
    }
    return o
  })
}

/** Where to loop inside a decoded buffer of `duration` seconds whose original was `seconds` long. The decoder may have added silence in front. */
export function periodicWindow(rule: Extract<LoopRule, { mode: 'periodic' }>, lead: number, duration: number): { start: number; end: number } {
  const period = rule.end - rule.start
  let start = rule.start + lead
  if (start + period > duration) start = Math.max(0, duration - period)
  return { start, end: start + period }
}

/* ------------------------------------------------------------------ ambience */

export type BedId = 'amb_city' | 'amb_street_busy' | 'amb_crowd' | 'amb_market' | 'amb_cafe' | 'amb_river' | 'amb_wind' | 'amb_snow_hush'
export const BEDS: BedId[] = ['amb_city', 'amb_street_busy', 'amb_crowd', 'amb_market', 'amb_cafe', 'amb_river', 'amb_wind', 'amb_snow_hush']

const z = (c: AudioContextState, id: ZoneId): number => clamp01(c.zones[id] ?? 0)

/** Loudness wanted from every ambience bed. */
export function bedTargets(c: AudioContextState): Record<BedId, number> {
  const crowd = clamp01(c.crowd), traffic = clamp01(c.traffic), river = clamp01(c.river), snow = clamp01(c.snow), wind = clamp01(c.wind), inn = clamp01(c.indoors)
  const market = clamp01(Math.max(z(c, 'leicester') * 0.95, z(c, 'covent') * 0.8, z(c, 'southbank') * 0.7, z(c, 'trafalgar') * 0.35))
  const hush = 1 - 0.35 * snow                                         // falling snow swallows the city
  return {
    amb_city: (0.55 - 0.2 * Math.max(crowd, traffic)) * hush,
    amb_street_busy: Math.pow(traffic, 0.8) * 0.85 * hush,
    amb_crowd: Math.pow(crowd, 0.9) * 0.9 * (1 - 0.45 * market) * (1 - 0.15 * snow),
    amb_market: market * (0.35 + 0.65 * crowd),
    amb_cafe: inn * 0.9,
    amb_river: Math.pow(river, 0.8) * 0.9,
    amb_wind: clamp01(wind * 0.75 + river * 0.12) * (1 - 0.3 * crowd),
    amb_snow_hush: snow * 0.7,
  }
}

/** How walls, windows and a vehicle body colour the outside world. */
export function outsideTone(c: AudioContextState): { gain: number; cutoff: number } {
  const inn = clamp01(c.indoors), cab = c.vehicle?.inside ? 1 : 0
  const shut = Math.max(inn, cab * 0.8)
  return { gain: 1 - 0.68 * shut, cutoff: 18000 * Math.pow(900 / 18000, shut) }
}

const MUSIC_BIAS: Partial<Record<ZoneId, number>> = { oxford: 0.92, covent: 0.86, leicester: 0.9, trafalgar: 0.85, southbank: 0.92, towerbridge: 1.06, streets: 1.04 }

/**
 * Music sits a little lower where a district has its own life, steps back for buskers and choirs, and is muffled in a loud vehicle.
 * `live` is how strongly nearby street musicians are heard, 0..1.
 */
export function musicTone(c: AudioContextState, live: number): { gain: number; cutoff: number } {
  let w = 0, b = 0
  for (const k in c.zones) { const q = clamp01(c.zones[k as ZoneId] ?? 0); w += q; b += q * (MUSIC_BIAS[k as ZoneId] ?? 1) }
  const bias = w > 0 ? b / w : 1
  const v = c.vehicle, noise = v ? clamp01((v.kind === 'bus' ? 0.75 : v.kind === 'cab' ? 0.5 : 0.35) * (0.45 + 0.55 * clamp01(v.rpm01))) * (v.inside ? 1 : 0.6) : 0
  return { gain: bias * (1 - 0.9 * clamp01(live)) * (1 - 0.42 * noise), cutoff: 20000 * Math.pow(0.16, noise) }
}

/* ------------------------------------------------------------------ emitters */

/** Full level close by, then a smooth fall to nothing at `radius`. */
export function falloff(d: number, radius: number): number {
  if (!(radius > 0) || d >= radius) return 0
  const near = Math.min(radius * 0.12, 4), t = clamp01((d - near) / (radius - near))
  return Math.pow(1 - t, 2) / (1 + 1.6 * t)
}
/** Air and corners take the top off distant sources. */
export const airCutoff = (d: number, radius: number): number => 17000 * Math.pow(0.12, clamp01(d / Math.max(radius, 1)))

export interface Heard { id: string; level: number; d: number }
/** The nearest few audible emitters; `current` ones get a small bonus so they do not flicker at the edge. */
export function pickEmitters(all: Iterable<EmitterSpec>, x: number, y: number, zz: number, max: number, current: ReadonlySet<string>): Heard[] {
  const out: Heard[] = []
  for (const e of all) {
    const d = Math.hypot(e.x - x, (e.y - y) * 0.6, e.z - zz), level = falloff(d, e.radius) * (e.gain ?? 1)
    if (level > 0.004) out.push({ id: e.id, level, d })
  }
  const s = (h: Heard) => h.level * (current.has(h.id) ? 1.25 : 1)
  return out.sort((a, b) => s(b) - s(a)).slice(0, max)
}

/* ------------------------------------------------------------------ footsteps */

export interface Step { side: -1 | 1; gain: number; rate: number; pan: number }
const CADENCE: Record<Gait, number> = { idle: 0, walk: 1.86, run: 2.72 }

/** Emits footfalls with the unevenness of a person: longer and shorter steps, a slightly heavier foot, occasional scuffs. */
export class StepClock {
  private phase = 0.7
  private side: -1 | 1 = 1
  private gap = 1
  private last: Gait = 'idle'
  constructor(private r: () => number = Math.random) {}
  update(dt: number, gait: Gait): Step | null {
    if (gait === 'idle') {
      const fin = this.last !== 'idle' && this.phase > 0.45                       // the trailing foot comes to rest
      this.last = 'idle'; this.phase = 0.7
      if (!fin) return null
      this.side = this.side === 1 ? -1 : 1
      return { side: this.side, gain: 0.3 + this.r() * 0.1, rate: 0.96 + this.r() * 0.06, pan: this.side * 0.1 }
    }
    this.last = gait
    this.phase += Math.min(dt, 0.25) * CADENCE[gait]
    if (this.phase < this.gap) return null
    this.phase = Math.min(this.phase - this.gap, 0.3)
    this.gap = 1 + (this.r() - 0.5) * 0.11 + (this.side === 1 ? 0.018 : -0.018)
    this.side = this.side === 1 ? -1 : 1
    const base = gait === 'run' ? 0.86 : 0.56
    return { side: this.side, gain: base * (0.82 + this.r() * 0.3) * (this.side === 1 ? 1 : 0.93), rate: (gait === 'run' ? 1.03 : 0.98) * (0.95 + this.r() * 0.1), pan: this.side * (0.08 + this.r() * 0.06) }
  }
}
export const stepSound = (s: Surface): string => (s === 'cobble' ? 'step_cobble' : s === 'wood' ? 'step_wood' : 'step_stone')

/* ------------------------------------------------------------------ chance encounters */

/** Never repeats the last few picks. */
export class Shuffle {
  private recent: number[] = []
  constructor(private n: number, private memory = Math.min(10, Math.floor(n * 0.6)), private r: () => number = Math.random) {}
  next(): number {
    if (this.n <= 0) return -1
    let i = Math.floor(this.r() * this.n), guard = 0
    while (this.recent.includes(i) && guard++ < 50) i = Math.floor(this.r() * this.n)
    this.recent.push(i)
    while (this.recent.length > this.memory) this.recent.shift()
    return i
  }
}

/** A shuffled order that plays everything once before anything returns, and never the same piece twice running. */
export class Playlist {
  private bag: number[] = []
  private last = -1
  constructor(private n: number, private r: () => number = Math.random) {}
  next(): number {
    if (this.n <= 0) return -1
    if (!this.bag.length) {
      this.bag = Array.from({ length: this.n }, (_, i) => i)
      for (let i = this.n - 1; i > 0; i--) { const j = Math.floor(this.r() * (i + 1)); [this.bag[i], this.bag[j]] = [this.bag[j]!, this.bag[i]!] }
      if (this.n > 1 && this.bag[this.n - 1] === this.last) this.bag.reverse()
    }
    return (this.last = this.bag.pop()!)
  }
}

/** Fires at random moments whose average spacing follows `rate` (events per second). */
export class Chance {
  private left: number
  constructor(private r: () => number = Math.random, first = 0.6) { this.left = first }
  update(dt: number, rate: number): boolean {
    if (!(rate > 0)) return false
    this.left -= dt * rate
    if (this.left > 0) return false
    this.left = 0.45 + this.r() * 1.1
    return true
  }
}
/** Passers-by speak every 8 s in a throng and every 40 s in a quiet street. */
export const voiceRate = (c: AudioContextState): number => (c.vehicle?.inside || c.indoors > 0.6 || c.crowd < 0.06 ? 0 : 1 / lerp(40, 8, clamp01(c.crowd)))

/** A spot a few metres away, more often beside or behind than straight ahead, so nobody seems to speak from an empty view. */
export function nearbySpot(l: { x: number; y: number; z: number; fx: number; fz: number }, r: () => number): { x: number; y: number; z: number; d: number } {
  const side = r() < 0.5 ? -1 : 1, a = Math.atan2(l.fz, l.fx) + side * lerp(0.75, 2.6, r()), d = lerp(3.2, 9.5, Math.pow(r(), 0.8))
  return { x: l.x + Math.cos(a) * d, y: l.y, z: l.z + Math.sin(a) * d, d }
}

/* ------------------------------------------------------------------ vehicles */

export interface EngineMix { idle: number; drive: number; idleRate: number; driveRate: number; tyres: number; cutoff: number; body: number }
export function engineMix(v: VehicleState, idleRate: [number, number], driveRate: [number, number]): EngineMix {
  const r = clamp01(v.rpm01), th = clamp01(v.throttle), sp = clamp01(Math.abs(v.speed) / 14)
  const x = smooth(0.06, 0.42, r) * Math.PI / 2, load = 0.72 + 0.28 * th
  return {
    idle: Math.cos(x) * 0.8, drive: Math.sin(x) * load,
    idleRate: lerp(idleRate[0], idleRate[1], clamp01(r / 0.42)), driveRate: lerp(driveRate[0], driveRate[1], r),
    tyres: Math.pow(sp, 0.9) * 0.8,
    cutoff: (v.inside ? 1500 : 9000) * (0.6 + 0.4 * th + 0.35 * r), body: v.inside ? 1 : 0.85,
  }
}

/** Notices the moments that deserve a sound of their own. */
export class VehicleEvents {
  private was = 0
  private braking = 0
  private cool = 0
  private kind: string | null = null
  update(dt: number, v: VehicleState | null): string[] {
    const out: string[] = []
    this.cool = Math.max(0, this.cool - dt)
    if ((v?.kind ?? null) !== this.kind) {
      if (v && this.kind === null) out.push('car_door')
      else if (!v) out.push('car_door')
      this.kind = v?.kind ?? null; this.was = v ? Math.abs(v.speed) : 0; this.braking = 0
      return out
    }
    if (!v) return out
    const s = Math.abs(v.speed)
    this.braking = v.brake > 0.45 && s > 0.6 ? this.braking + dt : 0
    if (this.cool === 0 && this.braking > 0.25 && s < 5 && v.kind !== 'car') { out.push('brake_squeal'); this.cool = 5 }
    if (this.was > 0.35 && s <= 0.35 && v.kind === 'bus') out.push('air_hiss')
    this.was = s
    return out
  }
}
