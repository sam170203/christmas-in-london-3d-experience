import { BEDS, Chance, Playlist, Shuffle, StepClock, VehicleEvents, airCutoff, bedTargets, clamp01, engineMix, musicTone, nearbySpot, outsideTone, pickEmitters, rng, stepSound, voiceRate } from './logic'
import { Loader, type Loop } from './loader'
import type { AudioContextState, EmitterSpec, Listener, LoopDef, Manifest, PlayOptions, Programme, Track, VehicleKind } from './types'

const SILENT = 'data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEARKwAAIhYAQACABAAZGF0YQAAAAA='
const NEAREST = 4            // positional loops playing at once
const XFADE = 3.2            // seconds between music programmes

const quiet = (p: Promise<unknown> | undefined | void): void => { if (p) p.catch(() => undefined) }
const glide = (p: AudioParam, v: number, t: number, tc: number): void => { if (Number.isFinite(v)) { p.cancelScheduledValues(t); p.setTargetAtTime(v, t, tc) } }

/** One streamed piece of music. */
interface Deck { el: HTMLAudioElement; gain: GainNode; kind: Programme | 'wish' | null; token: number; until: number }
/** A looping source that fades in when wanted and is released when it has been silent for a while. */
interface Voice { id: string; def: LoopDef; gain: GainNode; out: AudioNode; src: AudioBufferSourceNode | null; loading: boolean; idle: number; level: number; timer: ReturnType<typeof setTimeout> | 0; dead: boolean }
interface Live { spec: EmitterSpec; voice: Voice; pan: PannerNode; lp: BiquadFilterNode }

export class AudioEngine {
  /** Called at every footfall, e.g. for camera or avatar animation. */
  onStep: ((side: -1 | 1) => void) | null = null
  private ctx: AudioContext | null = null
  private loader: Loader | null = null
  private man: Manifest | null = null
  private ready: Promise<void> | null = null
  private base = ''
  private vol = { music: 0.7, ambience: 0.8 }
  private muted = false
  private programme: Programme = 'none'
  private wishing = false
  private paused = false
  private n!: { master: GainNode; music: GainNode; duck: GainNode; musicLp: BiquadFilterNode; amb: GainNode; outside: BiquadFilterNode; outGain: GainNode; fx: GainNode; room: GainNode; veh: BiquadFilterNode; vehGain: GainNode }
  private decks: Deck[] = []
  private lists = new Map<string, Playlist>()
  private beds = new Map<string, Voice>()
  private motors = new Map<string, Voice>()
  private specs = new Map<string, EmitterSpec>()
  private live = new Map<string, Live>()
  private rr = new Map<string, Shuffle>()
  private steps = new StepClock()
  private talk = new Chance(Math.random, 0.9)
  private toll = new Chance(Math.random, 0.5)
  private people: Shuffle | null = null
  private events = new VehicleEvents()
  private lastVehicle: VehicleKind | null = null
  private at: Listener = { x: 0, y: 1.6, z: 0, fx: 0, fz: -1 }
  private slow = 0
  private token = 0

  constructor(base = 'audio/') { this.base = base }

  /** Call from the first click, tap or key press. Safe to call again. */
  unlock(): Promise<void> {
    if (typeof window === 'undefined') return Promise.resolve()
    if (this.ctx) { this.paused = false; quiet(this.ctx.resume()); return this.ready ?? Promise.resolve() }
    try { this.build() } catch { this.ctx = null; return Promise.resolve() }
    for (const d of this.decks) quiet(d.el.play())                     // blessed inside the gesture, so later changes of track may start by themselves
    quiet(this.ctx!.resume())
    this.ready = this.start()
    return this.ready
  }

  suspend(): void { this.paused = true; for (const d of this.decks) d.el.pause(); quiet(this.ctx?.suspend()) }
  resume(): void {
    this.paused = false
    if (!this.ctx) return
    quiet(this.ctx.resume())
    for (const d of this.decks) if (d.kind) quiet(d.el.play())
  }

  setVolumes(v: { music?: number; ambience?: number }): void {
    if (v.music !== undefined) this.vol.music = clamp01(v.music)
    if (v.ambience !== undefined) this.vol.ambience = clamp01(v.ambience)
    this.applyVolumes()
  }
  setMuted(m: boolean): void { this.muted = m; this.applyVolumes() }

  /** 'ambient' is accepted as another word for 'none': only the sounds of the city. */
  setProgramme(p: Programme | 'ambient'): void {
    const q: Programme = p === 'ambient' ? 'none' : p
    if (q === this.programme) return
    this.programme = q
    if (!this.wishing) this.nextTrack(XFADE)
  }
  playWish(): void {
    if (this.wishing) return
    this.wishing = true
    if (this.man) this.cue(this.man.wish, 'wish', 2.8, 0.05)
  }
  endWish(): void {
    if (!this.wishing) return
    this.wishing = false
    this.nextTrack(4)
  }

  addEmitter(e: EmitterSpec): void { this.specs.set(e.id, { ...e }); const l = this.live.get(e.id); if (l) { if (l.spec.sound === e.sound) { l.spec = this.specs.get(e.id)!; this.place(l.pan, e.x, e.y, e.z) } else this.drop(e.id) } }
  removeEmitter(id: string): void { this.specs.delete(id); this.drop(id) }

  /** Plays a one-shot from the manifest, e.g. 'bus_bell', 'camera', 'ui_tick'. With a position it is heard from there. */
  play(name: string, o: PlayOptions = {}): void {
    const def = this.man?.shots[name]
    if (!def || !this.ctx || this.paused) return
    let s = this.rr.get(name)
    if (!s) this.rr.set(name, (s = new Shuffle(def.files.length, Math.min(3, def.files.length - 1))))
    this.fire(def.files[Math.max(0, s.next())]!, def.gain * (o.gain ?? 1), o)
  }

  /** Once per frame. */
  update(dt: number, listener: Listener, c: AudioContextState): void {
    const x = this.ctx
    this.at = listener
    if (!x || !this.man || this.paused || !(dt > 0)) return
    const t = x.currentTime
    this.orient(x.listener, listener, t)
    const step = this.steps.update(dt, c.vehicle ? 'idle' : c.gait)
    if (step) {
      const wood = c.surface === 'wood'
      this.play(stepSound(c.surface), { gain: step.gain * (c.indoors > 0.5 ? 0.8 : 1) * (wood ? 1.05 : 1), rate: step.rate })
      this.onStep?.(step.side)
    }
    for (const e of this.events.update(dt, c.vehicle)) this.play(e, { gain: c.vehicle?.inside ? 0.7 : 1 })
    this.vehicle(c, t)
    this.slow += dt
    if (this.slow < 0.1) return
    const d = this.slow
    this.slow = 0
    const live = this.emitters(c, d, t), out = outsideTone(c), tone = musicTone(c, live)
    glide(this.n.outside.frequency, out.cutoff, t, 0.35)
    glide(this.n.outGain.gain, out.gain * (this.wishing ? 0.3 : 1), t, 0.5)
    glide(this.n.duck.gain, this.wishing ? 1 : tone.gain, t, 0.6)
    glide(this.n.musicLp.frequency, this.wishing ? 20000 : tone.cutoff, t, 0.4)
    const w = bedTargets(c)
    for (const id of BEDS) this.bed(id, w[id], d, t)
    this.music(t)
    if (!this.wishing && this.talk.update(d, voiceRate(c))) this.speak(c)
    const far = Math.max(c.zones.trafalgar ?? 0, c.zones.southbank ?? 0, c.zones.streets ?? 0, (c.zones.towerbridge ?? 0) * 0.7, (c.zones.covent ?? 0) * 0.6)
    if (!this.wishing && !c.vehicle && this.toll.update(d, far > 0.25 ? 1 / 210 : 0)) this.bells(c)
  }

  /* ---------------------------------------------------------------- set-up */
  private build(): void {
    const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext
    const x = (this.ctx = new AC({ latencyHint: 'interactive' }))
    this.loader = new Loader(x, this.base)
    const g = (v = 1): GainNode => { const n = x.createGain(); n.gain.value = v; return n }
    const lp = (f: number): BiquadFilterNode => { const n = x.createBiquadFilter(); n.type = 'lowpass'; n.frequency.value = f; n.Q.value = 0.5; return n }
    const n = (this.n = { master: g(0), music: g(), duck: g(), musicLp: lp(20000), amb: g(), outside: lp(18000), outGain: g(), fx: g(), room: g(0.16), veh: lp(9000), vehGain: g(0.9) })
    const safe = x.createDynamicsCompressor()
    safe.threshold.value = -7; safe.knee.value = 6; safe.ratio.value = 10; safe.attack.value = 0.004; safe.release.value = 0.18
    n.duck.connect(n.musicLp).connect(n.music).connect(n.master)
    n.outGain.connect(n.outside).connect(n.amb).connect(n.master)
    n.fx.connect(n.amb)
    n.veh.connect(n.vehGain).connect(n.amb)
    const v = x.createConvolver()
    v.buffer = this.street(x)
    n.room.connect(v).connect(n.amb)
    n.master.connect(safe).connect(x.destination)
    for (let i = 0; i < 3; i++) {
      const el = new Audio()
      el.preload = 'auto'; el.src = SILENT
      el.setAttribute('playsinline', '')
      const gain = g(0)
      x.createMediaElementSource(el).connect(gain).connect(n.duck)
      const d: Deck = { el, gain, kind: null, token: 0, until: 0 }
      el.addEventListener('ended', () => this.ended(d))
      el.addEventListener('error', () => { if (d.kind && d.kind !== 'wish') setTimeout(() => { if (d.kind && d.kind === this.programme && !this.wishing) this.nextTrack(1) }, 4000) })
      this.decks.push(d)
    }
    this.applyVolumes()
  }

  private async start(): Promise<void> {
    try {
      const r = await fetch(this.base + 'manifest.json')
      if (!r.ok) return
      this.man = (await r.json()) as Manifest
    } catch { return }
    this.people = new Shuffle(this.man.voices.length)
    if (this.wishing) this.cue(this.man.wish, 'wish', 1.5, 0.05)
    else this.nextTrack(1.5)
    for (const k of ['step_stone', 'ui_tick']) for (const f of this.man.shots[k]?.files ?? []) void this.loader!.shot(f)
  }

  private applyVolumes(): void {
    if (!this.ctx) return
    const t = this.ctx.currentTime, curve = (v: number) => v * v                     // a slider that feels even to the ear
    glide(this.n.master.gain, this.muted ? 0 : 1, t, 0.06)
    glide(this.n.music.gain, curve(this.vol.music) * 1.8, t, 0.08)
    glide(this.n.amb.gain, curve(this.vol.ambience) * 1.25, t, 0.08)
  }

  /** Two house fronts and a wet road: a few hard echoes and a short soft tail. */
  private street(x: BaseAudioContext): AudioBuffer {
    const sr = x.sampleRate, len = Math.floor(sr * 0.9), b = x.createBuffer(2, len, sr), r = rng(7)
    for (let c = 0; c < 2; c++) {
      const d = b.getChannelData(c)
      let lp = 0
      for (let i = 0; i < len; i++) { const t = i / sr; lp += (r() * 2 - 1 - lp) * (0.5 * Math.exp(-t * 3) + 0.08); d[i] = lp * Math.exp(-t * 7.5) * 0.35 * (1 - Math.exp(-t * 60)) }
      for (const [ms, a] of c ? [[23, 0.5], [41, 0.3], [67, 0.22], [96, 0.14]] as const : [[19, 0.5], [47, 0.32], [61, 0.2], [109, 0.13]] as const) { const i = Math.floor(ms / 1000 * sr); for (let k = 0; k < 40; k++) d[i + k] = (d[i + k] ?? 0) + a * Math.sin(Math.PI * k / 40) * 0.22 }
    }
    return b
  }

  /* ---------------------------------------------------------------- music */
  private nextTrack(fade: number): void {
    if (!this.ctx) return
    const p = this.programme
    if (p === 'none' || !this.man) { this.fadeDecks(fade); return }
    const list = this.man.music[p]
    let l = this.lists.get(p)
    if (!l) this.lists.set(p, (l = new Playlist(list.length)))
    const i = l.next()
    if (i < 0) this.fadeDecks(fade)
    else this.cue(list[i]!, p, fade, Math.min(fade, 1.2))
  }

  private fadeDecks(fade: number, keep?: Deck): void {
    const t = this.ctx!.currentTime
    for (const d of this.decks) if (d !== keep && d.kind) {
      d.kind = null
      const mine = ++d.token
      d.until = t + fade
      glide(d.gain.gain, 0, t, fade / 4)
      setTimeout(() => { if (d.token === mine) { d.el.pause(); d.el.removeAttribute('src'); d.el.load() } }, fade * 1000 + 250)
    }
  }

  private cue(tr: Track, kind: Programme | 'wish', fadeOut: number, fadeIn: number): void {
    const t = this.ctx!.currentTime, d = this.decks.filter(q => !q.kind).sort((a, b) => a.until - b.until)[0] ?? this.decks[0]!
    this.fadeDecks(fadeOut, d)
    d.kind = kind; d.token = ++this.token + 1000
    d.gain.gain.cancelScheduledValues(t)
    d.gain.gain.setValueAtTime(0, t)
    d.gain.gain.setTargetAtTime(1, t + (kind === 'wish' ? Math.min(fadeOut, 1.6) : 0), fadeIn / 3)
    d.el.src = this.base + tr.file
    const go = () => { if (d.kind === kind && !this.paused) quiet(d.el.play()) }
    if (kind === 'wish') setTimeout(go, Math.min(fadeOut, 1.6) * 1000)
    else go()
  }

  /** Pieces have real endings, so the next one starts in the last breath of the one before. */
  private music(t: number): void {
    if (this.wishing || this.programme === 'none') return
    const d = this.decks.find(q => q.kind === this.programme)
    if (d && Number.isFinite(d.el.duration) && d.el.duration > 20 && d.el.duration - d.el.currentTime < 1.4 && t > d.until) { d.until = t + 6; this.nextTrack(1.6) }
  }
  private ended(d: Deck): void { if (d.kind && d.kind === this.programme && !this.wishing) this.nextTrack(0.5); else if (d.kind === 'wish') d.kind = null }

  /* ---------------------------------------------------------------- loops */
  private voice(id: string, def: LoopDef, out: AudioNode): Voice {
    const gain = this.ctx!.createGain()
    gain.gain.value = 0
    gain.connect(out)
    return { id, def, gain, out, src: null, loading: false, idle: 0, level: 0, timer: 0, dead: false }
  }

  /** Brings a loop to `level`; loads it the first time and lets go of it after `rest` silent seconds. */
  private feed(v: Voice, level: number, dt: number, t: number, tc: number, rest = 12): void {
    v.level = level
    if (level > 0.012) {
      v.idle = 0
      if (!v.src && !v.loading && !v.timer) {
        v.loading = true
        void this.loader!.loop(v.id, v.def).then(l => { v.loading = false; if (l && !v.dead && !v.src) this.spin(v, l) })
      }
    } else if (v.src || v.timer) { v.idle += dt; if (v.idle > rest) this.still(v) }
    glide(v.gain.gain, level * v.def.gain, t, tc)
  }
  private spin(v: Voice, l: Loop): void {
    const x = this.ctx!, s = x.createBufferSource(), r = v.def.loop
    s.buffer = l.buffer
    if (r.mode === 'repeat') {
      s.onended = () => {
        if (v.src !== s) return
        v.src = null; this.loader?.unpin(v.id)
        const [a, b] = r.gap
        v.timer = setTimeout(() => { v.timer = 0; if (!v.dead && v.level > 0.012 && !this.paused) void this.loader!.loop(v.id, v.def).then(q => { if (q && !v.dead && !v.src) this.spin(v, q) }) }, (a + Math.random() * (b - a)) * 1000)
      }
      s.start(x.currentTime + 0.02)
    } else {
      s.loop = true; s.loopStart = l.start; s.loopEnd = l.end
      s.start(x.currentTime + 0.02, l.start + Math.random() * (l.end - l.start))
    }
    s.connect(v.gain)
    v.src = s
    this.loader!.pin(v.id)
  }
  private still(v: Voice): void {
    if (v.timer) { clearTimeout(v.timer); v.timer = 0 }
    if (!v.src) return
    const s = v.src
    v.src = null
    try { s.onended = null; s.stop(); s.disconnect() } catch { /* already stopped */ }
    this.loader?.unpin(v.id)
  }

  private bed(id: string, level: number, dt: number, t: number): void {
    let v = this.beds.get(id)
    if (!v) { const def = this.man!.loops[id]; if (!def || level <= 0.012) return; this.beds.set(id, (v = this.voice(id, def, this.n.outGain))); if (id === 'amb_cafe') { v.gain.disconnect(); v.gain.connect(this.n.fx) } }
    this.feed(v, level, dt, t, 0.9)
  }

  /** Returns how strongly live music is heard, so the programme can step aside. */
  private emitters(c: AudioContextState, dt: number, t: number): number {
    const l = this.at, near = pickEmitters(this.specs.values(), l.x, l.y, l.z, NEAREST, new Set(this.live.keys())), keep = new Set<string>()
    let live = 0
    near.forEach((h, i) => {
      const spec = this.specs.get(h.id)!, def = this.man!.loops[spec.sound]
      if (!def) return
      let e = this.live.get(h.id)
      if (!e) {
        const x = this.ctx!, pan = this.panner(i < 2 ? 'HRTF' : 'equalpower'), lp = x.createBiquadFilter()
        lp.type = 'lowpass'; lp.Q.value = 0.4; lp.frequency.value = airCutoff(h.d, spec.radius)
        lp.connect(pan).connect(this.n.outGain)
        this.place(pan, spec.x, spec.y, spec.z)
        e = { spec, voice: this.voice(spec.sound, def, lp), pan, lp }
        this.live.set(h.id, e)
      }
      keep.add(h.id)
      this.feed(e.voice, h.level, dt, t, 0.25)
      glide(e.lp.frequency, airCutoff(h.d, spec.radius), t, 0.3)
      if (def.musical && (e.voice.src || e.voice.timer)) live = Math.max(live, Math.min(1, h.level * 1.7))
    })
    for (const [id, e] of this.live) if (!keep.has(id)) { this.feed(e.voice, 0, dt, t, 0.3, 2.5); if (!e.voice.src && !e.voice.timer && !e.voice.loading) this.drop(id) }
    return live * (1 - 0.6 * clamp01(c.indoors)) * (c.vehicle?.inside ? 0.4 : 1)
  }
  private drop(id: string): void {
    const e = this.live.get(id)
    if (!e) return
    this.live.delete(id)
    e.voice.dead = true
    if (this.ctx) glide(e.voice.gain.gain, 0, this.ctx.currentTime, 0.08)
    setTimeout(() => { this.still(e.voice); e.voice.gain.disconnect(); e.lp.disconnect(); e.pan.disconnect() }, 500)
  }

  private vehicle(c: AudioContextState, t: number): void {
    const v = c.vehicle, dt = 1 / 60
    if (v) {
      const def = this.man!.engines[v.kind]
      if (!def) return
      if (this.lastVehicle !== v.kind) { this.lastVehicle = v.kind; for (const [, m] of this.motors) this.feed(m, 0, dt, t, 0.15) }
      const m = engineMix(v, def.idleRate, def.driveRate), idle = this.motor(def.idle), drive = this.motor(def.drive), tyres = this.motor('tyres_wet')
      glide(this.n.veh.frequency, m.cutoff, t, 0.12)
      if (idle) { this.feed(idle, Math.max(0.013, m.idle * def.gain * m.body), dt, t, 0.09); if (idle.src) glide(idle.src.playbackRate, m.idleRate, t, 0.09) }
      if (drive) { this.feed(drive, Math.max(0.013, m.drive * def.gain * m.body), dt, t, 0.09); if (drive.src) glide(drive.src.playbackRate, m.driveRate, t, 0.09) }
      if (tyres) this.feed(tyres, m.tyres, dt, t, 0.15, 8)
      for (const [id, q] of this.motors) if (id !== def.idle && id !== def.drive && id !== 'tyres_wet') this.feed(q, 0, dt, t, 0.3, 3)
    } else if (this.motors.size) {
      this.lastVehicle = null
      for (const m of this.motors.values()) this.feed(m, 0, dt, t, 0.35, 3)
    }
  }
  private motor(id: string): Voice | null {
    let m = this.motors.get(id)
    if (!m) { const def = this.man!.loops[id]; if (!def) return null; this.motors.set(id, (m = this.voice(id, def, this.n.veh))) }
    return m
  }

  /* ---------------------------------------------------------------- single sounds */
  private fire(file: string, gain: number, o: PlayOptions & { room?: number; hrtf?: boolean }): void {
    const x = this.ctx!
    void this.loader!.shot(file).then(b => {
      if (!b || this.paused) return
      const s = x.createBufferSource(), g = x.createGain()
      s.buffer = b
      s.playbackRate.value = Math.min(4, Math.max(0.25, o.rate ?? 1))
      s.connect(g)
      let last: AudioNode = g, v = gain
      if (o.x !== undefined && o.z !== undefined) {
        const p = this.panner(o.hrtf ? 'HRTF' : 'equalpower'), d = Math.hypot(o.x - this.at.x, o.z - this.at.z)
        this.place(p, o.x, o.y ?? this.at.y, o.z)
        v *= 1 / (1 + Math.max(0, d - 2) * 0.12)
        g.connect(p); last = p
      }
      g.gain.value = v
      last.connect(this.n.fx)
      last.connect(this.n.room)
      s.onended = () => { g.disconnect(); if (last !== g) last.disconnect() }
      s.start()
    }).catch(() => undefined)
  }
  private speak(c: AudioContextState): void {
    const i = this.people?.next() ?? -1, v = i >= 0 ? this.man!.voices[i] : undefined
    if (!v) return
    const p = nearbySpot(this.at, Math.random)
    this.fire(v.file, v.gain * (0.75 + 0.25 * clamp01(c.crowd)), { ...p, rate: 0.98 + Math.random() * 0.04, hrtf: true })
  }
  private bells(c: AudioContextState): void {
    const river = Math.max(c.zones.southbank ?? 0, (c.zones.trafalgar ?? 0) * 0.8), name = Math.random() < 0.25 + 0.5 * river ? 'clock_quarter' : 'church_bells'
    const a = Math.random() * Math.PI * 2
    this.play(name, { gain: 0.4, x: this.at.x + Math.cos(a) * 9, y: this.at.y + 6, z: this.at.z + Math.sin(a) * 9 })
  }

  /* ---------------------------------------------------------------- space */
  private panner(model: PanningModelType): PannerNode {
    const p = this.ctx!.createPanner()
    p.panningModel = model; p.distanceModel = 'linear'; p.rolloffFactor = 0            // distance is handled by our own curves
    return p
  }
  private place(p: PannerNode, x: number, y: number, z: number): void {
    if (p.positionX) { p.positionX.value = x; p.positionY.value = y; p.positionZ.value = z } else (p as unknown as { setPosition(x: number, y: number, z: number): void }).setPosition(x, y, z)
  }
  private orient(l: AudioListener, p: Listener, t: number): void {
    const k = Math.hypot(p.fx, p.fz)
    if (!Number.isFinite(p.x + p.y + p.z + k)) return
    const fx = k > 1e-5 ? p.fx / k : 0, fz = k > 1e-5 ? p.fz / k : -1
    if (l.positionX) {
      l.positionX.setTargetAtTime(p.x, t, 0.02); l.positionY.setTargetAtTime(p.y, t, 0.02); l.positionZ.setTargetAtTime(p.z, t, 0.02)
      l.forwardX.setTargetAtTime(fx, t, 0.02); l.forwardY.setTargetAtTime(0, t, 0.02); l.forwardZ.setTargetAtTime(fz, t, 0.02)
      l.upX.value = 0; l.upY.value = 1; l.upZ.value = 0
    } else {
      const o = l as unknown as { setPosition(x: number, y: number, z: number): void; setOrientation(a: number, b: number, c: number, d: number, e: number, f: number): void }
      o.setPosition(p.x, p.y, p.z); o.setOrientation(fx, 0, fz, 0, 1, 0)
    }
  }
}
