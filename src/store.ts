import { create } from 'zustand'
import type { QualityName } from './config/quality'

export type Phase = 'loading' | 'title' | 'playing' | 'paused' | 'wish'
export type Programme = 'jazz' | 'peaceful' | 'orchestral' | 'ambient'
export type TimeOfDay = 'dusk' | 'evening' | 'night'
export interface Settings {
  quality: QualityName | 'auto'; adaptive: boolean; music: number; ambience: number; muted: boolean; programme: Programme
  sensitivity: number; invertY: boolean; fov: number; headBob: boolean; snow: number; mist: number; wet: number; time: TimeOfDay; hints: boolean
}
export const DEFAULTS: Settings = { quality: 'auto', adaptive: true, music: 0.7, ambience: 0.8, muted: false, programme: 'jazz', sensitivity: 1, invertY: false, fov: 62, headBob: true, snow: 0.35, mist: 1, wet: 0.85, time: 'evening', hints: true }
export interface Prompt { id: string; key: string; text: string }
export interface Card { id: string; title: string; body: string; image?: string }
interface State {
  phase: Phase; progress: number; progressText: string; error: string | null
  settings: Settings; discovered: string[]; postcards: string[]; wishFound: boolean
  view: 'third' | 'first'; place: string; prompt: Prompt | null; card: Card | null; toast: string | null; riding: 'bus' | 'cab' | 'car' | null; auto: boolean; /** the camera is having a moment: hide the furniture */ moment: boolean; speed: number; seated: boolean; map: boolean; panel: 'none' | 'settings' | 'about' | 'postcards'; touch: boolean
  /** map marker chosen by the visitor */
  target: { x: number; z: number; name: string } | null
  set: (p: Partial<State>) => void; setting: <K extends keyof Settings>(k: K, v: Settings[K]) => void; discover: (id: string) => boolean
}
const KEY = 'christmas-in-london', SAVED = ['settings', 'discovered', 'postcards', 'wishFound', 'view'] as const
type Saved = Pick<State, (typeof SAVED)[number]>
function recall(): Partial<Saved> { try { const p = JSON.parse(globalThis.localStorage?.getItem(KEY) ?? '{}') as Partial<Saved>; return { ...p, settings: { ...DEFAULTS, ...(p.settings ?? {}) } } } catch { return {} } }
export const useStore = create<State>()((set, get) => ({
  phase: 'loading', progress: 0, progressText: '', error: null, settings: DEFAULTS, discovered: [], postcards: [], wishFound: false, view: 'third', place: '', prompt: null, card: null, toast: null, riding: null, auto: false, moment: false, speed: 0, seated: false, map: false, panel: 'none', touch: false, target: null, ...recall(),
  set: (p) => set(p), setting: (k, v) => set((s) => ({ settings: { ...s.settings, [k]: v } })),
  discover: (id) => { if (get().discovered.includes(id)) return false; set((s) => ({ discovered: [...s.discovered, id] })); return true },
}))
// Only what should outlive the evening is written, and never more than once a second.
let timer: ReturnType<typeof setTimeout> | undefined
useStore.subscribe((s, p) => { if (typeof localStorage === 'undefined' || SAVED.every((k) => s[k] === p[k])) return; clearTimeout(timer); timer = setTimeout(() => { const n = useStore.getState(), o: Record<string, unknown> = {}; for (const k of SAVED) o[k] = n[k]; for (;;) { try { localStorage.setItem(KEY, JSON.stringify(o)); return } catch { const c = o.postcards as string[]; if (!c?.length) return; o.postcards = c.slice(1) } } }, 900) })
