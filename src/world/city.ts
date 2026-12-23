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
  return { ...j, buildings }
}
