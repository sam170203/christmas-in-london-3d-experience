import { audio, type AudioContextState, type ZoneId } from '@/audio'
import { PLACES } from '@/config/places'
import { useStore } from '@/store'
import type { Engine, System } from './engine'
const ZONES: Partial<Record<string, ZoneId>> = { regent: 'regent', oxford: 'oxford', piccadilly: 'piccadilly', leicester: 'leicester', covent: 'covent', trafalgar: 'trafalgar', southbank: 'southbank', eye: 'southbank', embankment: 'southbank', towerbridge: 'towerbridge', carnaby: 'streets', chinatown: 'streets', sevendials: 'streets' }
/** Tells the sound engine what the visitor would be hearing. */
export class Sound implements System {
  private river: { x: number; z: number }[] = []; private last = ''; ctx: AudioContextState = { zones: {}, gait: 'idle', surface: 'stone', indoors: 0, river: 0, crowd: 0.4, traffic: 0.4, wind: 0.3, snow: 0, vehicle: null }
  constructor(river: number[][]) { for (const r of river) for (let i = 0; i < r.length; i += 2) { const n = r.length, ax = r[i]! / 100, az = r[i + 1]! / 100, bx = r[(i + 2) % n]! / 100, bz = r[(i + 3) % n]! / 100, m = Math.max(1, Math.ceil(Math.hypot(bx - ax, bz - az) / 30)); for (let k = 0; k < m; k++) this.river.push({ x: ax + ((bx - ax) * k) / m, z: az + ((bz - az) * k) / m }) } }
  async unlock() { try { await audio.unlock() } catch (e) { console.warn('sound is unavailable', e) } }
  chime() { try { audio.play('ui_tick', { gain: 0.6 }) } catch { /* silence is fine */ } }
  play(id: string, x?: number, z?: number, gain = 1) { try { audio.play(id, x === undefined ? { gain } : { x, y: 1.4, z: z!, gain }) } catch { /* silence is fine */ } }
  wish(on: boolean) { try { if (on) audio.playWish(); else audio.endWish() } catch { /* */ } }
  emitter(id: string, sound: string, x: number, y: number, z: number, radius: number, gain = 1) { try { audio.addEmitter({ id, sound, x, y, z, radius, gain }) } catch { /* */ } }
  silence(id: string) { try { audio.removeEmitter(id) } catch { /* */ } }
  update(dt: number, e: Engine) {
    const st = useStore.getState().settings, k = `${st.programme}|${st.music}|${st.ambience}|${st.muted}`
    if (k !== this.last) { this.last = k; audio.setProgramme(st.programme === 'ambient' ? 'none' : st.programme); audio.setVolumes({ music: st.music, ambience: st.ambience }); audio.setMuted(st.muted) }
    const p = e.camera.position, c = this.ctx, z: Partial<Record<ZoneId, number>> = {}; for (const l of PLACES) { const id = ZONES[l.id]; if (!id) continue; const w = Math.max(0, 1.25 - Math.hypot(p.x - l.x, p.z - l.z) / l.r); if (w > 0) z[id] = Math.min(1, Math.max(z[id] ?? 0, w * 1.6)) } c.zones = z
    let d = 1e9; for (const r of this.river) { const q = (r.x - p.x) ** 2 + (r.z - p.z) ** 2; if (q < d) d = q } c.river = Math.max(0, 1 - Math.sqrt(d) / 70)
    c.gait = e.player.seat || useStore.getState().phase !== 'playing' || useStore.getState().riding ? 'idle' : e.player.gait; c.indoors += ((e.indoors ? 1 : 0) - c.indoors) * Math.min(1, dt * 3); c.wind = 0.25 + 0.35 * c.river + 0.15 * Math.sin(e.time * 0.09); c.snow = e.weather?.amount ?? 0
    c.surface = e.indoors ? 'wood' : e.floor(e.player.pos.x, e.player.pos.z) < 0.05 ? 'road' : Math.hypot(p.x - 825, p.z + 212) < 90 ? 'cobble' : 'stone'
    const y = e.camera.rotation.y; audio.update(dt, { x: p.x, y: p.y, z: p.z, fx: -Math.sin(y), fz: -Math.cos(y) }, c)
  }
}
