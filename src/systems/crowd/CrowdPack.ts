/** Loads and unpacks the people pack (public/models/people, made by tools/people). Format: tools/people/README.md */
import * as THREE from 'three'

export type Slot = 'coat' | 'scarf' | 'trousers' | 'hair' | 'skin'
export const SLOTS: readonly Slot[] = ['coat', 'scarf', 'trousers', 'hair', 'skin']
interface Ref { offset: number; length: number; type: string }
interface LodJson { vertices: number; triangles: number; index: Ref; position: Ref; normal: Ref; uv: Ref; skinIndex: Ref; skinWeight: Ref; aux: Ref; tint: Ref }
interface MeshJson { min: number[]; max: number[]; lods: LodJson[] }
interface ClipRow { start: number; frames: number; speed: number; /** seated clips: shift of the six coat panels, hips frame */ skirt?: number[] }
interface PackJson {
  version: number; fps: number; bones: string[]; parents: number[]; seatHeight: number; bin: { file: string }
  layers: { name: string; roughness: number; metalness: number; emissive: number }[]
  textures: { main: { file: string; width: number; height: number }; color: { file: string; width: number; height: number }; detail: { file: string; size: number; layers: number } }
  clips: Record<string, { duration: number; loop: boolean; walk: boolean; props: Partial<Record<'L' | 'R', string[]>> }>
  archetypes: { id: string; rows: number; clips: Record<string, ClipRow>; joints: Ref; quats: Ref; hips: Ref; props: Ref }[]
  characters: (MeshJson & { id: string; label: string; archetype: string; height: number; tints: Partial<Record<Slot, [number, number, number]>>; recolour: Slot[] })[]
  props: (MeshJson & { id: string; hang: boolean })[]
}
export interface CharacterInfo {
  id: string; label: string; archetype: 'woman' | 'man' | 'child'; /** index into the archetype table */ arch: number; height: number
  /** default colours, linear rgb */ tints: Partial<Record<Slot, [number, number, number]>>
  /** slots that take a new colour well; the others carry a pattern (tartan, tweed) */ recolour: Slot[]
  lods: THREE.BufferGeometry[]
}
export interface PropInfo { id: string; /** hangs straight down from the hand in every clip that does not place it */ hang: boolean; lods: THREE.BufferGeometry[] }
/** where a clip lives in the bone texture, per archetype */
export interface ClipInfo { name: string; duration: number; frames: number; /** metres per second at scale 1 the feet are made for; 0 for standing clips */ speed: number; row: number; props: Partial<Record<'L' | 'R', string[]>> }
/** clips an archetype does not have, and what to play instead */
const FALLBACK: Record<string, string> = { walk_m: 'walk_f', walk_bags: 'walk_f', violin: 'idle_a', sax: 'idle_a', drive: 'sit', phone: 'idle_b', sell: 'talk_b' }

export class CrowdPack {
  characters: CharacterInfo[] = []; props: PropInfo[] = []; clipNames: string[] = []; fps = 30; seatHeight = 0.45
  /** clips[archetype][clip index] */
  clips: ClipInfo[][] = []
  layers: PackJson['layers'] = []
  textures!: { main: THREE.DataTexture; color: THREE.Texture; detail: THREE.DataArrayTexture; bones: THREE.DataTexture }
  boneCount = 0
  /** bind-pose joints per archetype, metres */
  joints: Float32Array[] = []
  private charById = new Map<string, number>(); private propById = new Map<string, number>(); private clipByName = new Map<string, number>()

  static async load(base = '/models/people/', onProgress?: (f: number) => void): Promise<CrowdPack> {
    const dir = base.endsWith('/') ? base : base + '/', p = new CrowdPack()
    const get = async (f: string) => { const r = await fetch(dir + f); if (!r.ok) throw new Error(`people pack: ${f} ${r.status}`); return r }
    const J = (await (await get('people.json')).json()) as PackJson
    let done = 0; const tick = <T>(x: T) => { onProgress?.(++done / 5); return x }
    const [bin, main, color, detail] = await Promise.all([
      get(J.bin.file).then((r) => r.arrayBuffer()).then(gunzip).then(tick),
      get(J.textures.main.file).then((r) => r.blob()).then((b) => planes(b, J.textures.main.width, J.textures.main.height, 1)).then(tick),
      get(J.textures.color.file).then((r) => r.blob()).then((b) => createImageBitmap(b, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' })).then(tick),
      get(J.textures.detail.file).then((r) => r.blob()).then((b) => planes(b, J.textures.detail.size, J.textures.detail.size, J.textures.detail.layers)).then(tick),
    ])
    p.build(J, bin, main, color, detail); tick(0); return p
  }

  character(id: string) { const i = this.charById.get(id); if (i === undefined) throw new Error('people pack: no character ' + id); return i }
  prop(id: string) { const i = this.propById.get(id); if (i === undefined) throw new Error('people pack: no prop ' + id); return i }
  clip(name: string) { const i = this.clipByName.get(name); if (i === undefined) throw new Error('people pack: no clip ' + name); return i }
  /** duration and natural speed of a clip for one character */
  clipInfo(character: string | number, clip: string | number): ClipInfo { return this.clips[this.characters[typeof character === 'number' ? character : this.character(character)].arch][typeof clip === 'number' ? clip : this.clip(clip)] }

  dispose() { for (const c of [...this.characters, ...this.props]) for (const g of c.lods) g.dispose(); const t = this.textures; t.main.dispose(); t.color.dispose(); t.detail.dispose(); t.bones.dispose() }

  private build(J: PackJson, bin: ArrayBuffer, main: Uint8Array, color: ImageBitmap, detail: Uint8Array) {
    this.fps = J.fps; this.seatHeight = J.seatHeight; this.layers = J.layers; this.boneCount = J.bones.length; this.clipNames = Object.keys(J.clips)
    this.clipNames.forEach((n, i) => this.clipByName.set(n, i))
    const archId = J.archetypes.map((a) => a.id)
    this.characters = J.characters.map((c, i) => { this.charById.set(c.id, i); return { id: c.id, label: c.label, archetype: c.archetype as CharacterInfo['archetype'], arch: archId.indexOf(c.archetype), height: c.height, tints: c.tints, recolour: c.recolour, lods: c.lods.map((l) => geometry(l, c, bin)) } })
    this.props = J.props.map((c, i) => { this.propById.set(c.id, i); return { id: c.id, hang: c.hang, lods: c.lods.map((l) => geometry(l, c, bin)) } })
    const mt = J.textures.main, dt = J.textures.detail, layers = J.layers.length
    const m = new THREE.DataTexture(main, mt.width, mt.height, THREE.RGBAFormat, THREE.UnsignedByteType); tex(m, true); m.anisotropy = 4
    const c = new THREE.Texture(color as unknown as HTMLImageElement); c.flipY = false; c.premultiplyAlpha = false; c.colorSpace = THREE.SRGBColorSpace; tex(c, true); c.anisotropy = 4
    // layers without detail (eyes, screens, brass) are neutral
    const px = dt.size * dt.size * 4, all = new Uint8Array(px * layers).fill(128); all.set(detail)
    const d = new THREE.DataArrayTexture(all, dt.size, dt.size, layers); d.format = THREE.RGBAFormat; tex(d, true); d.wrapS = d.wrapT = THREE.RepeatWrapping; d.anisotropy = 4
    this.textures = { main: m, color: c, detail: d, bones: this.bones(J, bin) }
  }

  /** skin matrices (3 rows) for every frame of every clip, one block of columns per archetype. Rows are interpolated by the sampler, so each clip repeats its first frame at the end. */
  private bones(J: PackJson, bin: ArrayBuffer) {
    const nb = J.bones.length, names = this.clipNames, W = nb * 3 * J.archetypes.length, H = Math.max(...J.archetypes.map((a) => a.rows + Object.keys(a.clips).length)), out = new Uint16Array(W * H * 4), par = J.parents
    const sk0 = J.bones.indexOf('SkFL'), pl = J.bones.indexOf('PropL'), pr = J.bones.indexOf('PropR'), P = new Float32Array(nb * 3), R = new Float32Array(nb * 9), half = new HalfTable()
    J.archetypes.forEach((A, ai) => {
      const joints = view(bin, A.joints) as Float32Array, qs = view(bin, A.quats) as Int16Array, hips = view(bin, A.hips) as Float32Array, props = view(bin, A.props) as Float32Array, n = A.rows, q = new Int16Array(qs)
      this.joints.push(joints.slice())
      for (let ch = 0; ch < nb * 4; ch++) for (let t = 1, o = ch * n; t < n; t++) q[o + t] = (q[o + t] + q[o + t - 1]) << 16 >> 16        // undo the delta coding
      let row = 0; const table: Record<string, ClipInfo> = {}, base = ai * nb * 3
      for (const [name, c] of Object.entries(A.clips)) {
        table[name] = { name, duration: c.frames / J.fps, frames: c.frames, speed: c.speed, row, props: J.clips[name].props }
        for (let f = 0; f <= c.frames; f++, row++) {
          const s = c.start + (f % c.frames)
          for (let b = 0; b < nb; b++) {
            let x = q[b * 4 * n + s], y = q[(b * 4 + 1) * n + s], z = q[(b * 4 + 2) * n + s], w = q[(b * 4 + 3) * n + s]; const l = 1 / Math.hypot(x, y, z, w); x *= l; y *= l; z *= l; w *= l
            const i = b * 9, k = b * 3, p = par[b]
            R[i] = 1 - 2 * (y * y + z * z); R[i + 1] = 2 * (x * y - w * z); R[i + 2] = 2 * (x * z + w * y); R[i + 3] = 2 * (x * y + w * z); R[i + 4] = 1 - 2 * (x * x + z * z); R[i + 5] = 2 * (y * z - w * x); R[i + 6] = 2 * (x * z - w * y); R[i + 7] = 2 * (y * z + w * x); R[i + 8] = 1 - 2 * (x * x + y * y)
            let jx = joints[k], jy = joints[k + 1], jz = joints[k + 2]
            if (p < 0) { P[0] = hips[s]; P[1] = hips[n + s]; P[2] = hips[2 * n + s] }
            else if (b === pl || b === pr) { const o = b === pl ? 0 : 3; P[k] = props[o * n + s]; P[k + 1] = props[(o + 1) * n + s]; P[k + 2] = props[(o + 2) * n + s]; jx = jy = jz = 0 }        // props have their origin at the grip
            else { const g = p * 9, h = p * 3, sk = c.skirt && b >= sk0 && b < sk0 + 6 ? (b - sk0) * 3 : -1, ox = jx - joints[h] + (sk < 0 ? 0 : c.skirt![sk]), oy = jy - joints[h + 1] + (sk < 0 ? 0 : c.skirt![sk + 1]), oz = jz - joints[h + 2] + (sk < 0 ? 0 : c.skirt![sk + 2]); for (let r = 0; r < 3; r++) P[k + r] = P[h + r] + R[g + r * 3] * ox + R[g + r * 3 + 1] * oy + R[g + r * 3 + 2] * oz }
            for (let r = 0; r < 3; r++) { const a = R[i + r * 3], e = R[i + r * 3 + 1], c2 = R[i + r * 3 + 2], o = (row * W + base + k + r) * 4; out[o] = half.of(a); out[o + 1] = half.of(e); out[o + 2] = half.of(c2); out[o + 3] = half.of(P[k + r] - a * jx - e * jy - c2 * jz) }
          }
        }
      }
      this.clips.push(names.map((nm) => { let k = nm; while (!table[k]) k = FALLBACK[k] ?? 'idle_a'; return table[k] }))
    })
    const t = new THREE.DataTexture(out, W, H, THREE.RGBAFormat, THREE.HalfFloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; t.needsUpdate = true; return t
  }
}

function tex(t: THREE.Texture, mips: boolean) { t.generateMipmaps = mips; t.minFilter = mips ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.magFilter = THREE.LinearFilter; t.needsUpdate = true }
const TYPES = { uint8: Uint8Array, int8: Int8Array, uint16: Uint16Array, int16: Int16Array, uint32: Uint32Array, float32: Float32Array } as const
function view(b: ArrayBuffer, r: Ref) { return new TYPES[r.type as keyof typeof TYPES](b, r.offset, r.length) }

function geometry(l: LodJson, m: MeshJson, b: ArrayBuffer) {
  const g = new THREE.BufferGeometry(), q = view(b, l.position) as Uint16Array, p = new Float32Array(q.length)
  for (let i = 0; i < q.length; i++) { const a = i % 3; p[i] = m.min[a] + (q[i] / 65535) * (m.max[a] - m.min[a]) }
  // int8 / uint8 attributes are padded to four components on the GPU
  const n3 = view(b, l.normal) as Int8Array, n = new Int8Array((n3.length / 3) * 4); for (let i = 0, j = 0; i < n3.length; i += 3, j += 4) { n[j] = n3[i]; n[j + 1] = n3[i + 1]; n[j + 2] = n3[i + 2] }
  g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(n, 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(view(b, l.uv).slice(), 2, true))
  g.setAttribute('cIndex', new THREE.BufferAttribute(view(b, l.skinIndex).slice(), 4)); g.setAttribute('cWeight', new THREE.BufferAttribute(view(b, l.skinWeight).slice(), 4, true)); g.setAttribute('cAux', new THREE.BufferAttribute(view(b, l.aux).slice(), 4)); g.setAttribute('cCol', new THREE.BufferAttribute(view(b, l.tint).slice(), 4, true))
  g.setIndex(new THREE.BufferAttribute(view(b, l.index).slice() as Uint16Array, 1)); return g
}

/** the file is gzip inside; if the server already unpacked it, use it as it is */
async function gunzip(b: ArrayBuffer) {
  const h = new Uint8Array(b, 0, 2); if (h[0] !== 0x1f || h[1] !== 0x8b) return b
  return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
}

/** a grey image holding the four channels one below the other (and `n` tiles side by side) -> interleaved RGBA, tile after tile */
async function planes(blob: Blob, w: number, h: number, n: number) {
  const bmp = await createImageBitmap(blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), W = w * n, out = new Uint8Array(W * h * 4), step = Math.min(h, 512)
  const cv = typeof OffscreenCanvas !== 'undefined' ? new OffscreenCanvas(W, step) : Object.assign(document.createElement('canvas'), { width: W, height: step }), cx = cv.getContext('2d', { willReadFrequently: true }) as CanvasRenderingContext2D
  for (let c = 0; c < 4; c++) {
    for (let y0 = 0; y0 < h; y0 += step) {
      const k = Math.min(step, h - y0); cx.drawImage(bmp, 0, c * h + y0, W, k, 0, 0, W, k); const d = cx.getImageData(0, 0, W, k).data
      if (n === 1) for (let i = 0, o = y0 * W * 4 + c, e = W * k * 4; i < e; i += 4, o += 4) out[o] = d[i]
      else for (let y = 0; y < k; y++) for (let t = 0; t < n; t++) for (let x = 0, i = (y * W + t * w) * 4, o = ((t * h + y0 + y) * w) * 4 + c; x < w; x++, i += 4, o += 4) out[o] = d[i]
    }
    await new Promise((r) => setTimeout(r))
  }
  bmp.close(); return out
}

class HalfTable {
  private f = new Float32Array(1); private u = new Uint32Array(this.f.buffer)
  of(v: number) {
    this.f[0] = v; const x = this.u[0], s = (x >>> 16) & 0x8000, e = ((x >>> 23) & 0xff) - 112, m = x & 0x7fffff
    if (e <= 0) { if (e < -10) return s; const k = (m | 0x800000) >> (1 - e); return s | ((k + 0x1000) >> 13) }
    if (e >= 31) return s | 0x7bff
    return (s | (e << 10) | (m >> 13)) + ((m >> 12) & 1)
  }
}
