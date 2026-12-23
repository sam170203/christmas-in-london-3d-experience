export type ZoneId = 'regent' | 'oxford' | 'piccadilly' | 'leicester' | 'covent' | 'trafalgar' | 'southbank' | 'towerbridge' | 'streets'
export type Programme = 'jazz' | 'peaceful' | 'orchestral' | 'none'
export type Gait = 'idle' | 'walk' | 'run'
export type Surface = 'stone' | 'cobble' | 'wood' | 'road'
export type VehicleKind = 'bus' | 'cab' | 'car'

export interface Listener { x: number; y: number; z: number; /** forward, need not be normalised */ fx: number; fz: number }

export interface VehicleState { kind: VehicleKind; /** 0 idle .. 1 red line */ rpm01: number; /** m/s */ speed: number; throttle: number; brake: number; inside: boolean }

/** What the world tells the sound engine every frame. All numbers are 0..1 unless noted. */
export interface AudioContextState {
  zones: Partial<Record<ZoneId, number>>
  gait: Gait
  surface: Surface
  indoors: number
  river: number
  crowd: number
  traffic: number
  wind: number
  snow: number
  vehicle: VehicleState | null
}

export interface EmitterSpec { id: string; /** a loop id from the manifest, e.g. 'carol_choir' */ sound: string; x: number; y: number; z: number; /** metres at which it has faded out */ radius: number; gain?: number }
export interface PlayOptions { gain?: number; x?: number; y?: number; z?: number; rate?: number }

/* ---------- public/audio/manifest.json ---------- */
export type LoopRule =
  /** recorded texture: the end is folded over the start on load */
  | { mode: 'overlap'; overlap: number; curve: 'power' | 'linear' }
  /** exactly periodic content between two times (seconds of the original file) */
  | { mode: 'periodic'; start: number; end: number }
  /** a performance with a real ending: plays, rests, plays again */
  | { mode: 'repeat'; gap: [number, number] }

export interface Track { id: string; file: string; title: string; composer: string; seconds: number; lufs: number }
export interface LoopDef { file: string; seconds: number; channels: 1 | 2; gain: number; loop: LoopRule; /** competes with the music programme */ musical?: boolean }
export interface ShotDef { files: string[]; gain: number }
export interface VoiceDef { file: string; seconds: number; text: string; gain: number }
export interface EngineDef { idle: string; drive: string; idleRate: [number, number]; driveRate: [number, number]; gain: number }
export interface Manifest {
  version: number
  music: Record<Exclude<Programme, 'none'>, Track[]>
  wish: Track
  loops: Record<string, LoopDef>
  shots: Record<string, ShotDef>
  voices: VoiceDef[]
  engines: Record<VehicleKind, EngineDef>
}
