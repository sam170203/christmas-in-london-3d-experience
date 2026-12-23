import * as THREE from 'three'
import type { GroundExtras } from './groundBuilder'
import { groundUniforms, makeGroundMaterial, makeRiverMaterial } from '@/render/groundMaterial'
import { markingAtlas } from '@/render/markings'
import { loadPacked } from '@/render/surfaces'
import { LAYER } from '@/render/pipeline'
import { PAVE_Y } from './layout'

const Y: Record<string, number> = { road: 0, pave: PAVE_Y, setts: PAVE_Y + 0.004, grass: PAVE_Y + 0.02, river: -5 }
async function maybeGunzip(r: Response): Promise<ArrayBuffer> {
  const b = await r.arrayBuffer(), h = new Uint8Array(b, 0, 2)
  return h[0] === 0x1f && h[1] === 0x8b ? new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : b
}
/** Cut a city-wide mesh into tiles that share its vertices, so that only what is in view gets drawn. */
export function tiles(g: THREE.BufferGeometry, size: number): THREE.BufferGeometry[] {
  const idx = g.index!.array, pos = g.attributes.position!.array, cells = new Map<number, number[]>()
  for (let i = 0; i < idx.length; i += 3) {
    const a = idx[i]!, b = idx[i + 1]!, c = idx[i + 2]!, k = (Math.floor((pos[a * 3]! + pos[b * 3]! + pos[c * 3]!) / 3 / size) + 512) * 1024 + Math.floor((pos[a * 3 + 2]! + pos[b * 3 + 2]! + pos[c * 3 + 2]!) / 3 / size) + 512
    let e = cells.get(k); if (!e) cells.set(k, (e = [])); e.push(a, b, c)
  }
  return [...cells.values()].map((e) => {
    const t = new THREE.BufferGeometry(); for (const [n, q] of Object.entries(g.attributes)) t.setAttribute(n, q); t.setIndex(new THREE.BufferAttribute(new Uint32Array(e), 1))
    let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; for (const v of e) { const x = pos[v * 3]!, z = pos[v * 3 + 2]!; if (x < x0) x0 = x; if (x > x1) x1 = x; if (z < z0) z0 = z; if (z > z1) z1 = z }
    t.boundingSphere = new THREE.Sphere(new THREE.Vector3((x0 + x1) / 2, pos[e[0]! * 3 + 1]!, (z0 + z1) / 2), Math.hypot(x1 - x0, z1 - z0) / 2 + 0.5); return t
  })
}
/** how far away paint and kerbs are still worth drawing */
const REACH: Record<string, number> = { marks: 260, kerbs: 340 }
export function cullGround(root: THREE.Object3D, x: number, z: number) { for (const m of root.children) { const r = REACH[m.name]; if (r) { const s = (m as THREE.Mesh).geometry.boundingSphere!; m.visible = Math.hypot(s.center.x - x, s.center.z - z) < s.radius + r } } }
export async function loadGround(base: string, ex: GroundExtras): Promise<THREE.Group> {
  const root = new THREE.Group(); root.name = 'ground'
  const u = groundUniforms, T = (n: string, srgb: boolean) => loadPacked(`${base}textures/${n}.webp`, srgb)
  const [buf, ...tx] = await Promise.all([fetch(base + 'data/ground.bin.gz').then(maybeGunzip), T('asphalt_a', true), T('asphalt_b', false), T('slabs_a', true), T('slabs_b', false), T('setts_a', true), T('setts_b', false)])
  ;[u.uAsphA.value, u.uAsphB.value, u.uSlabA.value, u.uSlabB.value, u.uSettA.value, u.uSettB.value] = tx as THREE.Texture[]; u.uMarks.value = markingAtlas()
  const n = new DataView(buf).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))) as Record<string, { v: [number, number]; i: [number, number] }>, blob = buf.slice(4 + n)
  const add = (g: THREE.BufferGeometry, m: THREE.Material, name: string, order = 0) => { for (const t of name === 'river' ? [g] : tiles(g, 170)) { const mesh = new THREE.Mesh(t, m); mesh.name = name; mesh.renderOrder = order; mesh.matrixAutoUpdate = false; mesh.layers.set(LAYER.NO_MIRROR); root.add(mesh) } }
  for (const [k, { v, i }] of Object.entries(head)) {
    const xz = new Float32Array(blob, v[0], v[1] * 2), p = new Float32Array(v[1] * 3), nn = new Int8Array(v[1] * 4)
    for (let q = 0; q < v[1]; q++) { p[q * 3] = xz[q * 2]!; p[q * 3 + 1] = Y[k]!; p[q * 3 + 2] = xz[q * 2 + 1]!; nn[q * 4 + 1] = 127 }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nn, 4, true)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(blob, i[0], i[1]), 1))
    add(g, k === 'river' ? makeRiverMaterial() : makeGroundMaterial(k as 'road'), k)
  }
  const kg = new THREE.BufferGeometry(); kg.setAttribute('position', new THREE.BufferAttribute(ex.kerb.position, 3)); kg.setAttribute('normal', new THREE.BufferAttribute(ex.kerb.normal, 4, true)); kg.setAttribute('uv', new THREE.BufferAttribute(ex.kerb.uv, 2)); kg.setIndex(new THREE.BufferAttribute(ex.kerb.index, 1)); add(kg, makeGroundMaterial('kerb'), 'kerbs')
  const mg = new THREE.BufferGeometry(), nm = new Int8Array((ex.marks.position.length / 3) * 4); for (let q = 1; q < nm.length; q += 4) nm[q] = 127
  mg.setAttribute('position', new THREE.BufferAttribute(ex.marks.position, 3)); mg.setAttribute('normal', new THREE.BufferAttribute(nm, 4, true)); mg.setAttribute('uv', new THREE.BufferAttribute(ex.marks.uv, 2)); mg.setAttribute('color', new THREE.BufferAttribute(ex.marks.color, 4, true)); mg.setIndex(new THREE.BufferAttribute(ex.marks.index, 1)); add(mg, makeGroundMaterial('marks'), 'marks', 2)
  return root
}
