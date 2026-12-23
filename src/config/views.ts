/** Cameras that are composed by hand: the opening shot and the wish. Metres; x east, y up, z south. */
export const WISH_VIEW = { stand: [2026.95, 304.3] as [number, number], companion: [2026.6, 303.78] as [number, number], yaw: 50, from: [2020.4, 2.05, 309.7] as [number, number, number], to: [2023.4, 1.6, 307.4] as [number, number, number], look: [2150, 15, 222] as [number, number, number], fov: 44 }
/** the title drifts along these: start, end, look-at start, look-at end, seconds */
export const TITLE_SHOTS: { a: [number, number, number]; b: [number, number, number]; la: [number, number, number]; lb: [number, number, number]; s: number; fov: number }[] = [
  { a: [-300, 1.75, -134], b: [-311, 1.95, -160], la: [-330, 7.0, -205], lb: [-345, 7.6, -230], s: 46, fov: 52 },
]
