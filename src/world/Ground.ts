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
export async function loadGround(base: string, ex: GroundExtras): Promise<THREE.Group> {
  const root = new THREE.Group(); root.name = 'ground'
  const u = groundUniforms, T = (n: string, srgb: boolean) => loadPacked(`${base}textures/${n}.webp`, srgb)
  const [buf, ...tx] = await Promise.all([fetch(base + 'data/ground.bin.gz').then(maybeGunzip), T('asphalt_a', true), T('asphalt_b', false), T('slabs_a', true), T('slabs_b', false), T('setts_a', true), T('setts_b', false)])
  ;[u.uAsphA.value, u.uAsphB.value, u.uSlabA.value, u.uSlabB.value, u.uSettA.value, u.uSettB.value] = tx as THREE.Texture[]; u.uMarks.value = markingAtlas()
  const n = new DataView(buf).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))) as Record<string, { v: [number, number]; i: [number, number] }>, blob = buf.slice(4 + n)
  const add = (g: THREE.BufferGeometry, m: THREE.Material, name: string) => { const mesh = new THREE.Mesh(g, m); mesh.name = name; mesh.matrixAutoUpdate = false; mesh.layers.set(LAYER.NO_MIRROR); root.add(mesh); return mesh }
  for (const [k, { v, i }] of Object.entries(head)) {
    const xz = new Float32Array(blob, v[0], v[1] * 2), p = new Float32Array(v[1] * 3), nn = new Int8Array(v[1] * 4)
    for (let q = 0; q < v[1]; q++) { p[q * 3] = xz[q * 2]!; p[q * 3 + 1] = Y[k]!; p[q * 3 + 2] = xz[q * 2 + 1]!; nn[q * 4 + 1] = 127 }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nn, 4, true)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(blob, i[0], i[1]), 1))
    add(g, k === 'river' ? makeRiverMaterial() : makeGroundMaterial(k as 'road'), k)
  }
  const kg = new THREE.BufferGeometry(); kg.setAttribute('position', new THREE.BufferAttribute(ex.kerb.position, 3)); kg.setAttribute('normal', new THREE.BufferAttribute(ex.kerb.normal, 4, true)); kg.setAttribute('uv', new THREE.BufferAttribute(ex.kerb.uv, 2)); kg.setIndex(new THREE.BufferAttribute(ex.kerb.index, 1)); add(kg, makeGroundMaterial('kerb'), 'kerbs')
  const mg = new THREE.BufferGeometry(), nm = new Int8Array((ex.marks.position.length / 3) * 4); for (let q = 1; q < nm.length; q += 4) nm[q] = 127
  mg.setAttribute('position', new THREE.BufferAttribute(ex.marks.position, 3)); mg.setAttribute('normal', new THREE.BufferAttribute(nm, 4, true)); mg.setAttribute('uv', new THREE.BufferAttribute(ex.marks.uv, 2)); mg.setAttribute('color', new THREE.BufferAttribute(ex.marks.color, 4, true)); mg.setIndex(new THREE.BufferAttribute(ex.marks.index, 1)); add(mg, makeGroundMaterial('marks'), 'marks').renderOrder = 2
  return root
}
