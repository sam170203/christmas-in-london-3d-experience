/** npx tsx tools/city/lights.ts -> tools/city/.cache/{lights,heights}.bin for bake_light.py */
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { parseCity } from '../../src/world/city'
import { planBuilding, runPoint, windowLit, FRONT, PARTY } from '../../src/world/layout'
import { decorLights, planDecor } from '../../src/world/decor'
import { footbridge, onFootbridge } from '../../src/world/bridges'
import { siteLights } from '../../src/world/sites'

const city = parseCity(JSON.parse(readFileSync('public/data/city.json', 'utf8')))
/** x,y,z, r,g,b (already times intensity) */
const L: number[] = []
const add = (x: number, y: number, z: number, i: number, c: readonly [number, number, number]) => L.push(x, y, z, c[0] * i, c[1] * i, c[2] * i)
const LAMP = [1, 0.77, 0.48] as const, FLOOD = [1, 0.82, 0.58] as const, GRAND = new Set(['regent', 'dept', 'portland'])
for (const [x, z, yaw] of city.lamps) yaw > 8 ? add(x, 3.5, z, 14, [1, 0.8, 0.55]) : add(x + Math.sin(yaw) * 0.9, 5.4, z + Math.cos(yaw) * 0.9, 15, LAMP)
// lamps along Hungerford's footbridges
for (const s of [1, -1] as const) for (let a = -122; a <= 142; a += 16.5) { const [x, z] = onFootbridge(a, s), y = footbridge(x, z)!; add(x, y + 3.2, z, 12, LAMP) }
let shops = 0
for (const b of city.buildings) {
  const plan = planBuilding(b, city.streets)
  for (const s of plan.shops) for (let k = 0; k < s.n; k++) {
    const r = plan.runs[s.run]!, p = runPoint(r, (s.bay + k + 0.5) * r.bw), nx = -p.tz, nz = p.tx
    add(p.x + nx * 0.7, 1.9, p.z + nz * 0.7, 2.1 * r.bw * s.intensity * 0.55, s.glow); shops++
    if (k === Math.floor((s.n - 1) / 2)) add(p.x + nx * 0.6, plan.ground * 0.85, p.z + nz * 0.6, 1.4, [1, 0.78, 0.5])
  }
  // grand stone fronts are washed with light from the ledge above the shops
  if (GRAND.has(b.style)) for (const r of plan.runs) if (r.type === FRONT && r.bays) for (let k = 0; k < r.bays; k++) { const p = runPoint(r, (k + 0.5) * r.bw); add(p.x - p.tz * 1.25, plan.ground + 1.0, p.z + p.tx * 1.25, 3.1, FLOOD); if (plan.nf > 3 && k % 2 === 0) add(p.x - p.tz * 1.2, plan.ground + plan.fh * (plan.nf - 1) + 0.4, p.z + p.tx * 1.2, 2.2, FLOOD) }
  plan.runs.forEach((r, ri) => { if (r.type === PARTY || !r.bays) return; for (let f = 1; f <= plan.nf; f++) { let e = 0; for (let k = 0; k < r.bays; k++) e += windowLit(b, ri, k, f, plan.litFrac); if (e > 0.3) { const p = runPoint(r, r.L / 2); add(p.x - p.tz * 0.9, plan.ground + (f - 0.5) * plan.fh, p.z + p.tx * 0.9, 0.42 * e * (r.type === FRONT ? 1 : 0.7), [1, 0.68, 0.38]) } } })
}
const decor = planDecor(city), dl = decorLights(decor)
for (const d of [...dl, ...siteLights(city)]) add(d.x, d.y, d.z, d.i, d.c)
mkdirSync('tools/city/.cache', { recursive: true })
writeFileSync('tools/city/.cache/lights.bin', Buffer.from(new Float32Array(L).buffer))
const H: number[] = []; for (const b of city.buildings) H.push(b.h, b.p.length / 2, ...b.p)
writeFileSync('tools/city/.cache/heights.bin', Buffer.from(new Float32Array(H).buffer))
const n: Record<string, number> = {}; for (const h of decor.hangings) n[h.street] = (n[h.street] ?? 0) + 1
console.log('lights', L.length / 6, 'shop bays', shops, 'hangings', n)
