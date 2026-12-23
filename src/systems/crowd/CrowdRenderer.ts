/** Draws many people: one instanced draw per character and level of detail, nothing allocated per frame. */
import * as THREE from 'three'
import { type CrowdPack, SLOTS, type Slot } from './CrowdPack'
import { crowdMaterials, type CrowdMaterials } from './crowdMaterial'

type RGB = readonly [number, number, number] | THREE.Color
/** Everything optional keeps its last value. Reuse one object per frame to stay allocation-free. */
export interface PersonState {
  x?: number; y?: number; z?: number; /** 0 faces +Z */ yaw?: number; scale?: number
  /** clip name or index from pack.clip(); times in seconds, wrapped for you */ clip?: string | number; time?: number
  clipB?: string | number; timeB?: number; /** 0 = only clip, 1 = only clipB */ blend?: number
  /** prop id or index, null / -1 for empty hands */ propL?: string | number | null; propR?: string | number | null
  /** linear rgb per slot */ tints?: Partial<Record<Slot, RGB>>
  visible?: boolean; /** fixed level; -1 = by distance (needs a camera in commit) */ lod?: number
}
export interface CrowdOptions {
  /** most people alive at once */ max?: number; castShadow?: boolean; receiveShadow?: boolean; /** highest level of detail that casts a shadow */ shadowLod?: number
  /** where the levels change, metres */ lodDistances?: [number, number]; /** nobody is drawn beyond this */ far?: number
  /** applied to the surface material after ours */ patch?: (m: THREE.MeshStandardMaterial) => void
  /** three.js layers. With `mirror` set, the main meshes live on `main` and lighter stand-ins (one level down) on `mirror` */ layers?: { main: number; mirror: number }; /** stand-ins beyond this are left out */ mirrorFar?: number
}
const STRIDE = 16, CAP0 = 8

/** growable instance buffer for one geometry */
class Batch {
  data = new Float32Array(CAP0 * STRIDE); count = 0; mesh: THREE.Mesh; private buf: THREE.InstancedInterleavedBuffer; private geo: THREE.InstancedBufferGeometry
  constructor(src: THREE.BufferGeometry, m: CrowdMaterials, name: string) {
    const g = (this.geo = new THREE.InstancedBufferGeometry()); g.index = src.index; for (const k in src.attributes) g.setAttribute(k, src.attributes[k]); this.buf = this.attach(); g.instanceCount = 0
    this.mesh = new THREE.Mesh(g, m.surface); this.mesh.customDepthMaterial = m.depth; this.mesh.customDistanceMaterial = m.distance; this.mesh.name = name; this.mesh.frustumCulled = false; this.mesh.matrixAutoUpdate = false; this.mesh.visible = false
  }
  private attach() { const b = new THREE.InstancedInterleavedBuffer(this.data, STRIDE, 1); b.setUsage(THREE.DynamicDrawUsage); ['cPos', 'cAnim', 'cTint', 'cMisc'].forEach((n, i) => this.geo.setAttribute(n, new THREE.InterleavedBufferAttribute(b, 4, i * 4))); return b }
  /** offset of a fresh slot */
  next() { if ((this.count + 1) * STRIDE > this.data.length) { const d = new Float32Array(this.data.length * 2); d.set(this.data); this.data = d; this.grown = true } return this.count++ * STRIDE }
  private grown = false
  flush() {
    if (this.grown) { this.grown = false; this.geo.dispose(); this.buf = this.attach() }
    this.geo.instanceCount = this.count; this.mesh.visible = this.count > 0
    if (this.count) { this.buf.clearUpdateRanges(); this.buf.addUpdateRange(0, this.count * STRIDE); this.buf.needsUpdate = true }
  }
  dispose() { this.geo.index = null; for (const k of Object.keys(this.geo.attributes)) if (!k.startsWith('cPos') && !k.startsWith('cAnim') && !k.startsWith('cTint') && !k.startsWith('cMisc')) this.geo.deleteAttribute(k); this.geo.dispose() }
}

export class CrowdRenderer {
  readonly group = new THREE.Group(); readonly materials: CrowdMaterials; readonly max: number
  lodDistances: [number, number]; far: number; mirrorFar: number
  /** filled by commit() */ readonly stats = { people: 0, draws: 0, triangles: 0 }
  private bodies: Batch[][]; private things: Batch[][]; private mBodies: Batch[][] = []; private mThings: Batch[][] = []; private all: { b: Batch; tris: number; mirror: boolean }[] = []
  private who: Int16Array; private s: Float32Array; private clip: Int16Array; private prop: Int16Array; private tint: Float32Array; private level: Int8Array; private on: Uint8Array; private lastLod: Int8Array; private free: number[] = []; private top = 0
  private frustum = new THREE.Frustum(); private pm = new THREE.Matrix4(); private ball = new THREE.Sphere(new THREE.Vector3(), 1.25); private colStep: number; private propR: number; private eye = new THREE.Vector3()

  constructor(readonly pack: CrowdPack, o: CrowdOptions = {}) {
    const n = (this.max = o.max ?? 300); this.lodDistances = o.lodDistances ?? [10, 32]; this.far = o.far ?? 140; this.mirrorFar = o.mirrorFar ?? 60; this.materials = crowdMaterials(pack, o.patch); this.group.name = 'crowd'; this.group.matrixAutoUpdate = false
    this.who = new Int16Array(n).fill(-1); this.s = new Float32Array(n * 8); this.clip = new Int16Array(n * 2); this.prop = new Int16Array(n * 2).fill(-1); this.tint = new Float32Array(n * 5); this.level = new Int8Array(n); this.on = new Uint8Array(n); this.lastLod = new Int8Array(n)
    this.colStep = pack.boneCount * 3; this.propR = 1
    const sl = o.shadowLod ?? 1, make = (src: { id: string; lods: THREE.BufferGeometry[] }, mirror: boolean) => src.lods.map((g, l) => {
      const b = new Batch(g, this.materials, `${mirror ? 'mirror ' : ''}${src.id} lod${l}`); b.mesh.castShadow = !mirror && (o.castShadow ?? true) && l <= sl; b.mesh.receiveShadow = o.receiveShadow ?? true
      if (o.layers) b.mesh.layers.set(mirror ? o.layers.mirror : o.layers.main); this.group.add(b.mesh); this.all.push({ b, tris: g.index!.count / 3, mirror }); return b
    })
    this.bodies = pack.characters.map((c) => make(c, false)); this.things = pack.props.map((c) => make(c, false))
    if (o.layers) { this.mBodies = pack.characters.map((c) => make(c, true)); this.mThings = pack.props.map((c) => make(c, true)) }
  }

  /** a new person; returns the index for set(). -1 when full */
  allocate(character: string | number): number {
    const i = this.free.length ? this.free.pop()! : this.top < this.max ? this.top++ : -1; if (i < 0) return -1
    this.recast(i, character); const k = i * 8; this.s.fill(0, k, k + 8); this.s[k + 4] = 1; this.clip[i * 2] = this.clip[i * 2 + 1] = 0; this.prop[i * 2] = this.prop[i * 2 + 1] = -1; this.level[i] = -1; this.on[i] = 1; this.lastLod[i] = 2; return i
  }
  /** turns an existing person into another character, with its default colours */
  recast(i: number, character: string | number) {
    const c = typeof character === 'number' ? character : this.pack.character(character); this.who[i] = c; const t = this.pack.characters[c].tints
    for (let s = 0; s < 5; s++) { const d = t[SLOTS[s]]; this.tint[i * 5 + s] = d ? packRGB(d[0], d[1], d[2]) : 16777215 }
  }
  release(i: number) { if (this.who[i] < 0) return; this.who[i] = -1; this.on[i] = 0; this.free.push(i) }
  /** everyone leaves */
  setCount(n: 0) { void n; this.who.fill(-1); this.on.fill(0); this.free.length = 0; this.top = 0 }

  set(i: number, p: PersonState) {
    const s = this.s, k = i * 8, P = this.pack
    if (p.x !== undefined) s[k] = p.x; if (p.y !== undefined) s[k + 1] = p.y; if (p.z !== undefined) s[k + 2] = p.z; if (p.yaw !== undefined) s[k + 3] = p.yaw; if (p.scale !== undefined) s[k + 4] = p.scale
    if (p.time !== undefined) s[k + 5] = p.time; if (p.timeB !== undefined) s[k + 6] = p.timeB; if (p.blend !== undefined) s[k + 7] = p.blend
    if (p.clip !== undefined) this.clip[i * 2] = typeof p.clip === 'number' ? p.clip : P.clip(p.clip); if (p.clipB !== undefined) this.clip[i * 2 + 1] = typeof p.clipB === 'number' ? p.clipB : P.clip(p.clipB)
    if (p.propL !== undefined) this.prop[i * 2] = p.propL === null ? -1 : typeof p.propL === 'number' ? p.propL : P.prop(p.propL); if (p.propR !== undefined) this.prop[i * 2 + 1] = p.propR === null ? -1 : typeof p.propR === 'number' ? p.propR : P.prop(p.propR)
    if (p.visible !== undefined) this.on[i] = p.visible ? 1 : 0; if (p.lod !== undefined) this.level[i] = p.lod
    if (p.tints) for (let q = 0; q < 5; q++) { const c = p.tints[SLOTS[q]]; if (c) this.tint[i * 5 + q] = c instanceof THREE.Color ? packRGB(c.r, c.g, c.b) : packRGB(c[0], c[1], c[2]) }
  }

  lodFor(distance: number) { return distance < this.lodDistances[0] ? 0 : distance < this.lodDistances[1] ? 1 : 2 }

  /** Call once per frame after the set()s. With a camera: picks levels, and drops people out of view (`margin` metres keep shadows of those just outside). */
  commit(camera?: THREE.Camera, margin = 2.5) {
    const all = this.all, s = this.s; for (let i = 0; i < all.length; i++) all[i].b.count = 0
    if (camera) { this.pm.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); this.frustum.setFromProjectionMatrix(this.pm); this.eye.setFromMatrixPosition(camera.matrixWorld) }
    let people = 0; const mirror = this.mBodies.length > 0
    for (let i = 0; i < this.top; i++) {
      if (!this.on[i]) continue; const k = i * 8, c = this.who[i]; let l = this.level[i], d = 0
      if (camera) {
        d = Math.hypot(s[k] - this.eye.x, s[k + 1] + 1 - this.eye.y, s[k + 2] - this.eye.z); if (d > this.far) continue
        this.ball.center.set(s[k], s[k + 1] + 0.9 * s[k + 4], s[k + 2]); this.ball.radius = 1.25 + margin; if (!this.frustum.intersectsSphere(this.ball)) continue
        if (l < 0) { l = this.lodFor(d); const p = this.lastLod[i]; if (l < p && this.lodFor(d * 1.06) >= p) l = p; this.lastLod[i] = l }        // a little stickiness, so nobody flickers at the border
      } else if (l < 0) l = 0
      people++; this.write(this.bodies[c], l, i, c, 0); if (mirror && d < this.mirrorFar) this.write(this.mBodies[c], l + 1, i, c, 0)
      for (let h = 0; h < 2; h++) { const q = this.prop[i * 2 + h]; if (q < 0) continue; this.write(this.things[q], l, i, c, h * this.propR, true); if (mirror && d < this.mirrorFar) this.write(this.mThings[q], l + 1, i, c, h * this.propR, true) }
    }
    let draws = 0, tris = 0; for (let i = 0; i < all.length; i++) { const a = all[i]; a.b.flush(); if (a.b.count && !a.mirror) { draws++; tris += a.tris * a.b.count } }
    this.stats.people = people; this.stats.draws = draws; this.stats.triangles = tris
  }

  private write(set: Batch[], lod: number, i: number, c: number, shift: number, thing = false) {
    if (lod >= set.length) { if (thing) return; lod = set.length - 1 }
    const b = set[lod], o = b.next(), d = b.data, s = this.s, k = i * 8, t = i * 5, P = this.pack, arch = P.characters[c].arch, A = P.clips[arch][this.clip[i * 2]], B = P.clips[arch][this.clip[i * 2 + 1]], f = P.fps
    d[o] = s[k]; d[o + 1] = s[k + 1]; d[o + 2] = s[k + 2]; d[o + 3] = s[k + 3]; d[o + 4] = A.row + wrap(s[k + 5] * f, A.frames); d[o + 5] = B.row + wrap(s[k + 6] * f, B.frames); d[o + 6] = s[k + 7]; d[o + 7] = s[k + 4]
    d[o + 8] = this.tint[t]; d[o + 9] = this.tint[t + 1]; d[o + 10] = this.tint[t + 2]; d[o + 11] = this.tint[t + 3]; d[o + 12] = this.tint[t + 4]; d[o + 13] = arch * this.colStep; d[o + 14] = shift; d[o + 15] = 0
  }

  dispose() { for (const a of this.all) { a.b.mesh.removeFromParent(); a.b.dispose() } this.materials.dispose(); this.group.removeFromParent() }
}
const wrap = (t: number, n: number) => t - Math.floor(t / n) * n
const q8 = (v: number) => Math.round(Math.sqrt(Math.min(1, Math.max(0, v))) * 255)
const packRGB = (r: number, g: number, b: number) => q8(r) * 65536 + q8(g) * 256 + q8(b)
