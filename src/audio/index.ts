import { AudioEngine } from './engine'

/** The one sound engine of the experience. See tools/audio/README.md for how the files in public/audio are made. */
export const audio = new AudioEngine(`${import.meta.env.BASE_URL}audio/`)

export type { AudioContextState, EmitterSpec, Gait, Listener, PlayOptions, Programme, Surface, VehicleKind, VehicleState, ZoneId } from './types'
