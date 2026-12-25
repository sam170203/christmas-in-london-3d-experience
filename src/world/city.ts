/** Typed view of public/data/city.json (written by tools/city/prepare.py). */
export type ChainTuple = [start: number, count: number, type: number, street: number, partyHeight: number]
export interface CityJson {
  v: number
  streets: string[]
  styles: string[]
  buildings: { p: number[]; h: number; s: number; r: number; c: ChainTuple[]; st: number; n: string | null }[]
  lamps: [number, number, number][]
  points: Record<string, [number, number][]>
  crossings: [number, number, number, number][]
  roads: { p: number[]; w: number; o: number; c: string; n: number }[]
  walks: { p: number[]; t: number; w: number }[]
  kerbs: number[][]
  river: number[][]
  bridge: number[][]
  region: number[][]
  marks: Record<string, number[][]>
  pave_simple: number[][]
}
export const FRONT = 0, SIDE = 1, REAR = 2, PARTY = 3
export type StyleName = 'regent' | 'portland' | 'brick' | 'redbrick' | 'stucco' | 'modern' | 'glass' | 'warehouse' | 'dept'
export interface Building {
  id: number
  /** x,z pairs in metres, counter-clockwise seen from above with north up */
  p: Float32Array
  h: number
  style: StyleName
  seed: number
  chains: ChainTuple[]
  street: string
  name: string | null
  cx: number
  cz: number
  radius: number
}
export interface City extends Omit<CityJson, 'buildings'> { buildings: Building[] }

/** Tower Bridge was moved closer, so two pieces of map meet along x = 1760. Join the roads whose ends miss each other there by a step or two. */
const SEAM = 1760
function joinSeam(roads: City['roads']): City['roads'] {
  const out = roads.map((r) => ({ ...r, p: [...r.p] })), ends = out.flatMap((r) => { const n = r.p.length - 2, inside = (i: number) => Math.sign(r.p[i]! - SEAM); return ([[0, 2], [n, n - 2]] as const).filter(([i]) => Math.abs(r.p[i]! - SEAM) < 0.02).map(([i, k]) => ({ r, i, side: inside(k) })) })
  for (const a of ends) for (const b of ends) { if (a.side >= 0 || b.side <= 0) continue; const za = a.r.p[a.i + 1]!, zb = b.r.p[b.i + 1]!; if (za !== zb && Math.abs(za - zb) < 3) a.r.p[a.i + 1] = b.r.p[b.i + 1] = (za + zb) / 2 }
  return out
}

export function parseCity(j: CityJson): City {
  const buildings = j.buildings.map((b, id): Building => {
    const p = new Float32Array(b.p.length)
    let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9
    for (let i = 0; i < p.length; i += 2) {
      const x = (p[i] = b.p[i]! / 100), z = (p[i + 1] = b.p[i + 1]! / 100)
      x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z)
    }
    return {
      id, p, h: b.h, style: j.styles[b.s] as StyleName, seed: b.r, chains: b.c, street: b.st >= 0 ? j.streets[b.st]! : '', name: b.n,
      cx: (x0 + x1) / 2, cz: (z0 + z1) / 2, radius: Math.hypot(x1 - x0, z1 - z0) / 2,
    }
  })
  return { ...j, buildings, roads: joinSeam(j.roads) }
}
