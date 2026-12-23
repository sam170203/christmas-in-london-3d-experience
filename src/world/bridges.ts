/** Hungerford's twin footbridges: steps up from either bank, then a high deck over the Thames. Metres; same frame as the model. */
const CX = 1000, CZ = 429, YAW = -0.45902, C = Math.cos(YAW), S = Math.sin(YAW), DECK = 6.6, PAVE = 0.12
const WEST = -127, WEST_TOP = -113, EAST = 146, EAST_TOP = 132
/** height of the footbridge at a spot, or null where there is none */
export function footbridge(x: number, z: number, margin = 0): number | null {
  const dx = x - CX, dz = z - CZ, lx = dx * C - dz * S, lz = Math.abs(dx * S + dz * C) - 24.5
  if (Math.abs(lz) > 2.6 + margin || lx < WEST - margin || lx > EAST + margin) return null
  const t = Math.min(1, (lx - WEST) / (WEST_TOP - WEST), (EAST - lx) / (EAST - EAST_TOP)); return PAVE + (DECK - PAVE) * Math.max(0, t)
}
/** a spot on one of them: `along` runs from the Embankment (-127) to the South Bank (146), side -1 looks to Waterloo, 1 to Westminster */
export const onFootbridge = (along: number, side: 1 | -1, off = 0): [number, number] => { const z = side * 24.5 + off; return [CX + along * C + z * S, CZ - along * S + z * C] }
/** the pieces of a wall from a to b that do not cross a footbridge, as [from, to] fractions of its length */
export function clearOfFootbridges(ax: number, az: number, bx: number, bz: number, half = 2.35): [number, number][] {
  const lx = (x: number, z: number) => (x - CX) * C - (z - CZ) * S, lz = (x: number, z: number) => (x - CX) * S + (z - CZ) * C, u0 = lx(ax, az), u1 = lx(bx, bz), v0 = lz(ax, az), v1 = lz(bx, bz); let out: [number, number][] = [[0, 1]]
  for (const m of [-24.5, 24.5]) {
    let a = 0, b = 1
    for (const [p, q, lo, hi] of [[u0, u1, WEST, EAST], [v0, v1, m - half, m + half]] as const) { const d = q - p; if (Math.abs(d) < 1e-9) { if (p < lo || p > hi) b = -1; continue } const s = (lo - p) / d, t = (hi - p) / d; a = Math.max(a, Math.min(s, t)); b = Math.min(b, Math.max(s, t)) }
    if (b > a) out = out.flatMap(([s, t]) => [[s, Math.min(t, a)], [Math.max(s, b), t]] as [number, number][]).filter(([s, t]) => t - s > 1e-6)
  }
  return out
}
/** the handrails: x, z, x, z */
export const RAILS: [number, number, number, number][] = ([1, -1] as const).flatMap((s) => [-2.35, 2.35].map((o) => [...onFootbridge(WEST, s, o), ...onFootbridge(EAST, s, o)] as [number, number, number, number]))
