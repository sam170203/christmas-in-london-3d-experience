import * as THREE from 'three'
import type { Item } from '@/world/scatter'
import { LAYER } from '@/render/pipeline'

interface Part { geo: THREE.BufferGeometry; mat: THREE.Material; local: THREE.Matrix4; mesh?: THREE.InstancedMesh }
export interface Proto { lods: Part[][]; dist: number[]; radius: number; mirror?: boolean }
/** Collect the drawable parts of a model node, relative to that node. */
export function partsOf(node: THREE.Object3D): Part[] {
  node.updateWorldMatrix(true, true); const inv = node.matrixWorld.clone().invert(), out: Part[] = []
  node.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) out.push({ geo: m.geometry, mat: m.material as THREE.Material, local: inv.clone().multiply(m.matrixWorld) }) })
  return out
}
/** Instanced props kept alive in a circle around the visitor, with distance LODs. */
export class ScatterSet {
  readonly root = new THREE.Group()
  private cells = new Map<string, Item[]>(); private last = new THREE.Vector3(1e9, 0, 0); private lastD = new THREE.Vector3(); private maxD = 0; private readonly S = 40; dirty = true
  constructor(items: Item[], private protos: Map<string, Proto>, private density = 1) {
    this.root.name = 'scatter'
    for (const it of items) { if (!protos.has(it.kind)) continue; const k = `${Math.floor(it.x / this.S)}_${Math.floor(it.z / this.S)}`, l = this.cells.get(k); if (l) l.push(it); else this.cells.set(k, [it]) }
    for (const p of protos.values()) this.maxD = Math.max(this.maxD, p.dist[p.dist.length - 1]!)
  }
  update(cam: THREE.PerspectiveCamera) {
    const p = cam.position, d = cam.getWorldDirection(new THREE.Vector3())
    if (!this.dirty && Math.hypot(p.x - this.last.x, p.z - this.last.z) < 3 && d.dot(this.lastD) > 0.996) return
    this.dirty = false; this.last.copy(p); this.lastD.copy(d)
    const wide = cam.clone(); wide.fov = Math.min(150, cam.fov + 16); wide.aspect = cam.aspect * 1.12; wide.updateProjectionMatrix(); wide.updateMatrixWorld()
    const fr = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(wide.projectionMatrix, wide.matrixWorldInverse)), sph = new THREE.Sphere(), lists = new Map<Part[], THREE.Matrix4[]>()
    const i0 = Math.floor((p.x - this.maxD) / this.S), i1 = Math.floor((p.x + this.maxD) / this.S), j0 = Math.floor((p.z - this.maxD) / this.S), j1 = Math.floor((p.z + this.maxD) / this.S), up = new THREE.Vector3(0, 1, 0), q = new THREE.Quaternion(), v = new THREE.Vector3(), s3 = new THREE.Vector3()
    for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) for (const it of this.cells.get(`${i}_${j}`) ?? []) {
      const pr = this.protos.get(it.kind)!, dd = Math.hypot(it.x - p.x, it.z - p.z), far = pr.dist[pr.dist.length - 1]! * this.density
      if (dd > far) continue; sph.center.set(it.x, it.y + pr.radius, it.z); sph.radius = pr.radius * 1.4 * it.s; if (!fr.intersectsSphere(sph)) continue
      let l = 0; while (l < pr.dist.length - 1 && dd > pr.dist[l]!) l++
      const parts = pr.lods[Math.min(l, pr.lods.length - 1)]!; let list = lists.get(parts); if (!list) lists.set(parts, (list = []))
      list.push(new THREE.Matrix4().compose(v.set(it.x, it.y, it.z), q.setFromAxisAngle(up, it.yaw), s3.setScalar(it.s)))
    }
    const M = new THREE.Matrix4()
    for (const pr of this.protos.values()) for (const parts of pr.lods) { const l = lists.get(parts), n = l?.length ?? 0
      for (const t of parts) {
        if (!n) { if (t.mesh) t.mesh.count = 0; if (t.mesh) t.mesh.visible = false; continue }
        if (!t.mesh || t.mesh.instanceMatrix.count < n) { if (t.mesh) { this.root.remove(t.mesh); t.mesh.dispose() } t.mesh = new THREE.InstancedMesh(t.geo, t.mat, Math.max(8, Math.ceil(n * 1.6))); t.mesh.frustumCulled = false; t.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage); if (!pr.mirror) t.mesh.layers.set(LAYER.NO_MIRROR); if (t.mat.transparent) t.mesh.renderOrder = 5; this.root.add(t.mesh) }
        for (let i = 0; i < n; i++) t.mesh.setMatrixAt(i, M.multiplyMatrices(l![i]!, t.local)); t.mesh.count = n; t.mesh.visible = true; t.mesh.instanceMatrix.needsUpdate = true
      } }
  }
}
