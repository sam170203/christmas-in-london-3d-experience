/** Fetches and decodes on demand. Nothing in here ever throws at the caller: a missing sound is simply silent. */
import { leadingSilence, makeSeamless, periodicWindow } from './logic'
import type { LoopDef } from './types'

export interface Loop { buffer: AudioBuffer; start: number; end: number }

export class Loader {
  private raw = new Map<string, Promise<AudioBuffer | null>>()
  private baked = new Map<string, { p: Promise<Loop | null>; bytes: number; used: number; pins: number }>()
  private clock = 0
  constructor(private ctx: BaseAudioContext, private base: string, private budget = 110e6) {}

  private async decode(file: string): Promise<AudioBuffer | null> {
    for (let i = 0; i < 2; i++) {
      try {
        const r = await fetch(this.base + file)
        if (!r.ok) { if (r.status === 404) return null; throw new Error(String(r.status)) }
        return await this.ctx.decodeAudioData(await r.arrayBuffer())
      } catch { if (i === 0) await new Promise(f => setTimeout(f, 1200)) }
    }
    return null
  }

  /** Short sounds are kept for good. */
  shot(file: string): Promise<AudioBuffer | null> {
    let p = this.raw.get(file)
    if (!p) { p = this.decode(file); this.raw.set(file, p); void p.then(b => { if (!b) this.raw.delete(file) }) }
    return p
  }

  /** Long loops are prepared once, kept while in use, and dropped oldest first when memory runs over the budget. */
  loop(id: string, def: LoopDef): Promise<Loop | null> {
    let e = this.baked.get(id)
    if (!e) {
      const entry = { p: Promise.resolve<Loop | null>(null), bytes: 0, used: 0, pins: 0 }
      entry.p = this.decode(def.file).then(b => {
        if (!b) { this.baked.delete(id); return null }
        const l = this.bake(b, def)
        entry.bytes = l.buffer.length * l.buffer.numberOfChannels * 4
        return l
      }).catch(() => { this.baked.delete(id); return null })
      this.baked.set(id, (e = entry))
    }
    e.used = ++this.clock
    return e.p
  }
  pin(id: string): void { const e = this.baked.get(id); if (e) e.pins++ }
  unpin(id: string): void { const e = this.baked.get(id); if (e) { e.pins = Math.max(0, e.pins - 1); this.trim() } }

  private bake(b: AudioBuffer, def: LoopDef): Loop {
    const ch = Array.from({ length: b.numberOfChannels }, (_, i) => b.getChannelData(i)), r = def.loop
    if (r.mode === 'overlap') {
      const s = makeSeamless(ch, b.sampleRate, r.overlap, r.curve), o = this.ctx.createBuffer(s.length, Math.max(1, s[0]!.length), b.sampleRate)
      s.forEach((d, i) => o.copyToChannel(d, i))
      return { buffer: o, start: 0, end: o.duration }
    }
    const lead = b.duration > def.seconds + 0.002 ? leadingSilence(ch, Math.round(b.sampleRate * 0.08)) / b.sampleRate : 0
    if (r.mode === 'periodic') return { buffer: b, ...periodicWindow(r, lead, b.duration) }
    return { buffer: b, start: 0, end: b.duration }
  }

  private trim(): void {
    let sum = 0
    for (const e of this.baked.values()) sum += e.bytes
    if (sum <= this.budget) return
    for (const [id, e] of [...this.baked].filter(([, e]) => !e.pins && e.bytes).sort((a, b) => a[1].used - b[1].used)) {
      if (sum <= this.budget) return
      sum -= e.bytes; this.baked.delete(id)
    }
  }
}
