import * as THREE from 'three'
import type { City } from './city'
import type { FarCity, NearTile } from './tileBuilder'
import { UNIT_STRIDE } from './tileBuilder'
import type { UnitDef } from './kit'
import { TWO_SIDED } from './kit'
import type { GroundExtras } from './groundBuilder'
import type { MeshArrays } from './meshBuilder'
import { cityUniforms, makeCityMaterial, makeFarMaterial } from '@/render/cityMaterial'
import { bulbGeometry, makeBulbMaterial } from '@/render/bulbs'
import { LAYER } from '@/render/pipeline'
import type { Quality } from '@/config/quality'

interface NearB { mesh: THREE.Mesh; tile: NearTile; bulbs: THREE.Points | null; h: number }
interface Batch { mesh: THREE.Mesh; geo: THREE.InstancedBufferGeometry; buf: THREE.InstancedInterleavedBuffer; cap: number; n: number }

const attrs = (g: THREE.BufferGeometry, m: MeshArrays) => {
  g.setAttribute('position', new THREE.BufferAttribute(m.position, 3)); g.setAttribute('normal', new THREE.BufferAttribute(m.normal, 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(m.uv, 2))
  g.setAttribute('surf', new THREE.BufferAttribute(m.surf, 1)); g.setAttribute('color', new THREE.BufferAttribute(m.color, 4, true)); g.setIndex(new THREE.BufferAttribute(m.index, 1))
}
/** Streams fully modelled facades around the visitor and hides the painted far city wherever they are loaded. */
export class CityStream {
  readonly root = new THREE.Group()
  ready!: Promise<{ ground: GroundExtras }>
  private worker = new Worker(new URL('./city.worker.ts', import.meta.url), { type: 'module' })
  private kit: Map<number, UnitDef>[] = []
  private near = new Map<number, NearB>(); private pending = new Set<number>(); private wanted: { id: number; d: number }[] = []
  private batches = new Map<number, Batch>(); private tiles = new Float32Array(64 * 80); private tilesTex: THREE.DataTexture
  private statMat = makeCityMaterial(false); private unitMat = makeCityMaterial(true); private unitMat2 = makeCityMaterial(true, true); private bulbMat = makeBulbMaterial(); farMat = makeFarMaterial()
  private lastP = new THREE.Vector3(1e9, 0, 0); private lastD = new THREE.Vector3(); private lastC = new THREE.Vector3(1e9, 0, 0); private dirty = true
  stats = { near: 0, units: 0, tris: 0 }
  constructor(private city: City, public q: Quality) {
    this.root.name = 'city'
    this.tilesTex = new THREE.DataTexture(this.tiles, 64, 80, THREE.RedFormat, THREE.FloatType); this.tilesTex.needsUpdate = true; cityUniforms.uTiles.value = this.tilesTex
    this.ready = new Promise((res, rej) => {
      this.worker.onerror = (e) => rej(new Error(e.message || 'city worker failed'))
      this.worker.onmessage = (e) => { const m = e.data; if (m.type === 'ready') { this.kit = m.kit.map((k: [number, UnitDef][]) => new Map(k)); this.addFar(m.far); this.addWalls(m.walls); res({ ground: m.ground }) } else this.addNear(m.id, m.tile) }
    })
    this.worker.postMessage({ type: 'init', url: new URL('data/city.json', document.baseURI).href })
  }
  private addFar(f: FarCity) {
    const t = new THREE.DataTexture(f.params, f.width, f.height, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; cityUniforms.uFarP.value = t
    for (const c of f.chunks) {
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(c.position, 3)); g.setAttribute('normal', new THREE.BufferAttribute(c.normal, 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(c.uv, 2)); g.setAttribute('run', new THREE.BufferAttribute(c.run, 1)); g.setIndex(new THREE.BufferAttribute(c.index, 1))
      const m = new THREE.Mesh(g, this.farMat); m.matrixAutoUpdate = false; m.name = 'far'; this.root.add(m)
    }
  }
  private addWalls(ws: MeshArrays[]) { for (const w of ws) { const g = new THREE.BufferGeometry(); attrs(g, w); g.computeBoundingSphere(); const m = new THREE.Mesh(g, this.statMat); m.matrixAutoUpdate = false; m.name = 'embankment'; this.root.add(m) } }
  private addNear(id: number, tile: NearTile) {
    this.pending.delete(id)
    const g = new THREE.BufferGeometry(); attrs(g, tile.statics); const mesh = new THREE.Mesh(g, this.statMat); mesh.matrixAutoUpdate = false; mesh.layers.set(LAYER.NO_MIRROR); mesh.visible = false; g.computeBoundingSphere()
    let bulbs: THREE.Points | null = null
    if (tile.bulbs.length) { const n = tile.bulbs.length / 8, p = new Float32Array(n * 3), c = new Float32Array(n * 3), a = new Float32Array(n * 3), b = tile.bulbs; for (let i = 0; i < n; i++) { const k = i * 8; p.set(b.subarray(k, k + 3), i * 3); for (let j = 0; j < 3; j++) c[i * 3 + j] = b[k + 3 + j]! * 9; a.set([0.028, b[k + 7]!, 0.35], i * 3) } bulbs = new THREE.Points(bulbGeometry({ p, c, a }), this.bulbMat); bulbs.matrixAutoUpdate = false; bulbs.visible = false; this.root.add(bulbs) }
    this.root.add(mesh); this.near.set(id, { mesh, tile, bulbs, h: this.city.buildings[id]!.h }); this.dirty = true
  }
  private batch(lod: number, kind: number): Batch {
    const key = lod * 100 + kind; let b = this.batches.get(key); if (b) return b
    const def = this.kit[lod]!.get(kind)!, geo = new THREE.InstancedBufferGeometry(); attrs(geo, def.mesh); geo.instanceCount = 0
    const mesh = new THREE.Mesh(geo, TWO_SIDED.has(kind) ? this.unitMat2 : this.unitMat); mesh.frustumCulled = false; mesh.matrixAutoUpdate = false; mesh.layers.set(LAYER.NO_MIRROR); mesh.name = `unit${kind}.${lod}`; this.root.add(mesh)
    b = { mesh, geo, buf: null as never, cap: 0, n: 0 }; this.batches.set(key, b); return b
  }
  private grow(b: Batch, need: number) {
    const cap = Math.max(64, Math.ceil(need * 1.5)), buf = new THREE.InstancedInterleavedBuffer(new Float32Array(cap * UNIT_STRIDE), UNIT_STRIDE); buf.setUsage(THREE.DynamicDrawUsage)
    if (b.cap) buf.array.set((b.buf.array as Float32Array).subarray(0, b.n * UNIT_STRIDE)); b.buf = buf; b.cap = cap; b.geo.dispose() // three.js would otherwise go on drawing no more copies than the first buffer held
    b.geo.setAttribute('iPos', new THREE.InterleavedBufferAttribute(buf, 4, 0)); b.geo.setAttribute('iScl', new THREE.InterleavedBufferAttribute(buf, 4, 4)); b.geo.setAttribute('iData', new THREE.InterleavedBufferAttribute(buf, 4, 8)); b.geo.setAttribute('iTint', new THREE.InterleavedBufferAttribute(buf, 3, 12))
  }
  private dist(id: number, x: number, z: number): number {
    const b = this.city.buildings[id]!, p = b.p; let m = 1e9
    for (let i = 0, n = p.length; i < n; i += 2) { const ax = p[i]!, az = p[i + 1]!, ex = p[(i + 2) % n]! - ax, ez = p[(i + 3) % n]! - az, t = Math.max(0, Math.min(1, ((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez || 1))), dx = ax + ex * t - x, dz = az + ez * t - z; m = Math.min(m, dx * dx + dz * dz) }
    return Math.sqrt(m)
  }
  /** number of near buildings still missing within r metres */
  missing(r: number) { return this.wanted.filter((w) => w.d < r && !this.near.has(w.id)).length }
  update(cam: THREE.PerspectiveCamera) {
    if (!this.kit.length) return
    const p = cam.position, q = this.q, dir = cam.getWorldDirection(new THREE.Vector3())
    if (Math.hypot(p.x - this.lastP.x, p.z - this.lastP.z) > 4) {
      this.lastP.copy(p); this.wanted = []
      for (const b of this.city.buildings) { if (Math.hypot(b.cx - p.x, b.cz - p.z) - b.radius > q.near || !b.chains.length) continue; const d = this.dist(b.id, p.x, p.z); if (d < q.near) this.wanted.push({ id: b.id, d }) }
      this.wanted.sort((a, b) => a.d - b.d)
      const keep = new Set(this.wanted.map((w) => w.id))
      for (const [id, n] of this.near) if (!keep.has(id) && Math.hypot(this.city.buildings[id]!.cx - p.x, this.city.buildings[id]!.cz - p.z) - this.city.buildings[id]!.radius > q.near + 25) { this.root.remove(n.mesh); n.mesh.geometry.dispose(); if (n.bulbs) { this.root.remove(n.bulbs); n.bulbs.geometry.dispose() } this.near.delete(id) }
      this.dirty = true
    }
    if (this.pending.size < 4) { const ids: number[] = []; for (const w of this.wanted) { if (ids.length + this.pending.size >= 8) break; if (!this.near.has(w.id) && !this.pending.has(w.id)) ids.push(w.id) } if (ids.length) { ids.forEach((i) => this.pending.add(i)); this.worker.postMessage({ type: 'near', ids }) } }
    if (!this.dirty && dir.dot(this.lastD) > 0.9975 && p.distanceToSquared(this.lastC) < 2.2) return
    this.dirty = false; this.lastD.copy(dir); this.lastC.copy(p)
    // choose what can be seen, with a margin so small turns need no work
    const wide = cam.clone(); wide.fov = Math.min(150, cam.fov + 16); wide.aspect = cam.aspect * 1.12; wide.near = 0.1; wide.updateProjectionMatrix(); wide.updateMatrixWorld()
    const fr = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(wide.projectionMatrix, wide.matrixWorldInverse)), box = new THREE.Box3()
    for (const b of this.batches.values()) b.n = 0
    this.tiles.fill(0); let units = 0
    for (const n of this.near.values()) { n.mesh.visible = false; if (n.bulbs) n.bulbs.visible = false }
    for (const w of this.wanted) {
      const n = this.near.get(w.id); if (!n) continue
      this.tiles[w.id] = 1; const b = this.city.buildings[w.id]!
      box.min.set(b.cx - b.radius, 0, b.cz - b.radius); box.max.set(b.cx + b.radius, b.h + 5, b.cz + b.radius)
      if (!fr.intersectsBox(box)) continue
      n.mesh.visible = true; if (n.bulbs) n.bulbs.visible = true
      const lod = w.d < q.lod0 ? 0 : w.d < q.lod1 ? 1 : 2
      for (const u of n.tile.units) { if (!this.kit[lod]!.has(u.kind)) continue; const t = this.batch(lod, u.kind); if (t.n + u.count > t.cap) this.grow(t, t.n + u.count); (t.buf.array as Float32Array).set(u.data, t.n * UNIT_STRIDE); t.n += u.count; units += u.count }
    }
    this.tilesTex.needsUpdate = true; let tris = 0
    for (const b of this.batches.values()) { b.geo.instanceCount = b.n; b.mesh.visible = b.n > 0; if (b.n) { b.buf.clearUpdateRanges(); b.buf.addUpdateRange(0, b.n * UNIT_STRIDE); b.buf.needsUpdate = true; tris += (b.geo.index!.count / 3) * b.n } }
    this.stats = { near: this.near.size, units, tris }
  }
  /** the mirror sees the painted city everywhere: cheaper, and indistinguishable in a wet road */
  mirrorPass(on: boolean) { this.farMat.userData.all.value = on ? 1 : 0 }
}
