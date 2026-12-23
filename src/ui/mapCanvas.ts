/** The city map: drawn once, used by the pocket map and the full one. Streets glow like they do from a plane. */
import type { City } from '@/world/city'
export const MAP = { x0: -700, z0: -800, w: 3260, h: 1880, k: 0.9 }
let sheet: HTMLCanvasElement | null = null
export const mapSheet = () => sheet
export const toMap = (x: number, z: number): [number, number] => [(x - MAP.x0) * MAP.k, (z - MAP.z0) * MAP.k]
export function drawMap(city: City) {
  const c = document.createElement('canvas'); c.width = MAP.w * MAP.k; c.height = MAP.h * MAP.k; const g = c.getContext('2d')!; g.setTransform(MAP.k, 0, 0, MAP.k, -MAP.x0 * MAP.k, -MAP.z0 * MAP.k)
  g.fillStyle = '#1a2d50'; g.fillRect(MAP.x0, MAP.z0, MAP.w, MAP.h)
  const ring = (p: ArrayLike<number>, s = 1) => { for (let i = 0; i < p.length; i += 2) if (i) g.lineTo(p[i]! * s, p[i + 1]! * s); else g.moveTo(p[0]! * s, p[1]! * s); g.closePath() }
  g.beginPath(); for (const r of city.river) ring(r, 0.01); g.fillStyle = '#0a1630'; g.fill(); g.strokeStyle = 'rgba(150,180,230,.35)'; g.lineWidth = 2; g.stroke()
  g.beginPath(); for (const b of city.buildings) ring(b.p); g.fillStyle = '#27406b'; g.fill()
  g.lineJoin = g.lineCap = 'round'
  for (const [min, col, extra] of [[0, 'rgba(242,195,122,.30)', 0], [0, 'rgba(255,222,165,.55)', -2.5]] as const) { g.strokeStyle = col; for (const r of city.roads) { g.lineWidth = Math.max(2.2, r.w + extra + min); g.beginPath(); for (let i = 0; i < r.p.length; i += 2) if (i) g.lineTo(r.p[i]!, r.p[i + 1]!); else g.moveTo(r.p[0]!, r.p[1]!); g.stroke() } }
  g.strokeStyle = 'rgba(255,222,165,.22)'; g.lineWidth = 1.6; g.setLineDash([3, 4]); for (const w of city.walks) if (w.t === 2) { g.beginPath(); for (let i = 0; i < w.p.length; i += 2) if (i) g.lineTo(w.p[i]!, w.p[i + 1]!); else g.moveTo(w.p[0]!, w.p[1]!); g.stroke() } g.setLineDash([])
  g.beginPath(); for (const l of Object.values(city.marks)) for (const p of l) ring(p); g.fillStyle = '#e8d5ac'; g.globalAlpha = 0.75; g.fill(); g.globalAlpha = 1
  sheet = c
}
