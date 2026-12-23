import { LANDMARKS, PLACES, placeAt } from '@/config/places'
import { useStore } from '@/store'
import type { Engine, System } from './engine'
/** Something one can walk up to. `use` runs on E. */
export interface Spot { id: string; x: number; z: number; r: number; key?: string; text: string | (() => string); use(e: Engine): void; when?: (e: Engine) => boolean }
/** Finds the nearest thing worth doing, shows its quiet prompt, and introduces places as they are reached. */
export class Interactions implements System {
  private grid = new Map<number, Spot[]>(); private live: Spot[] = []; private readonly S = 16; private t = 0; current: Spot | null = null; /** inside a building only its own spots count */ room: Spot[] | null = null
  private key(x: number, z: number) { return (Math.floor(x / this.S) + 1024) * 4096 + Math.floor(z / this.S) + 1024 }
  add(s: Spot) { const k = this.key(s.x, s.z), l = this.grid.get(k); if (l) l.push(s); else this.grid.set(k, [s]) }
  /** spots that move (parked vehicles, performers) */
  setLive(l: Spot[]) { this.live = l }
  private near(x: number, z: number): Spot | null { let b: Spot | null = null, bd = 1; const see = (s: Spot) => { const d = Math.hypot(s.x - x, s.z - z) / s.r; if (d < bd) { bd = d; b = s } }; if (this.room) { this.room.forEach(see); return b } for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) this.grid.get(this.key(x + i * this.S, z + j * this.S))?.forEach(see); this.live.forEach(see); return b }
  update(dt: number, e: Engine) {
    const s = useStore.getState(); if (s.phase !== 'playing') { if (s.prompt) s.set({ prompt: null }); return }
    if (this.current && e.input.hit('KeyE')) { const c = this.current; this.current = null; s.set({ prompt: null }); c.use(e); this.t = 0.35; return }
    if ((this.t -= dt) > 0) return; this.t = 0.12
    const p = e.focus, riding = !!s.riding; let c = riding || s.seated || e.ride ? null : this.near(p.x, p.z); if (c?.when && !c.when(e)) c = null
    if (c !== this.current || (c && s.prompt?.text !== (typeof c.text === 'string' ? c.text : c.text()))) { this.current = c; s.set({ prompt: c ? { id: c.id, key: c.key ?? 'E', text: typeof c.text === 'string' ? c.text : c.text() } : null }) }
    if (e.indoors) return
    const pl = placeAt(p.x, p.z); if (pl && s.discover(pl.id)) { s.set({ card: { id: pl.id, title: pl.title, body: pl.body } }); e.sound?.chime(); if (useStore.getState().discovered.filter((d) => PLACES.some((q) => q.id === d)).length >= 5 && !s.wishFound) e.hintWish() }
    if (!useStore.getState().card) for (const l of LANDMARKS) if (Math.hypot(l.x - p.x, l.z - p.z) < l.r && s.discover(l.id)) { s.set({ card: { id: l.id, title: l.name, body: l.body } }); e.sound?.chime(); break }
  }
}
