/** Cameras that are composed by hand: the opening shot and the wish. Metres; x east, y up, z south. */
export const WISH_VIEW = { stand: [2031, 319] as [number, number], yaw: 52, from: [2024.5, 1.9, 326.5] as [number, number, number], to: [2027.2, 1.72, 324.2] as [number, number, number], look: [2150, 17, 222] as [number, number, number], fov: 46 }
/** the title drifts along these: start, end, look-at start, look-at end, seconds */
export const TITLE_SHOTS: { a: [number, number, number]; b: [number, number, number]; la: [number, number, number]; lb: [number, number, number]; s: number; fov: number }[] = [
  { a: [-300, 1.75, -134], b: [-311, 1.95, -160], la: [-330, 7.0, -205], lb: [-345, 7.6, -230], s: 46, fov: 52 },
]
