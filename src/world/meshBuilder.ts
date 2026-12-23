import { ShapeUtils, Vector2 } from 'three'
type V3 = [number, number, number]
type P2 = [number, number]
export interface MeshArrays { position: Float32Array; normal: Int8Array; uv: Float32Array; surf: Float32Array; color: Uint8Array; index: Uint32Array }
const sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
const cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
const norm = (a: V3): V3 => { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l] }

/** Growable indexed mesh with a surface id and tint per vertex. */
export class MeshBuilder {
  p: number[] = []; n: number[] = []; t: number[] = []; s: number[] = []; c: number[] = []; i: number[] = []
  shade = 1
  tint: V3 = [1, 1, 1]
  get count() { return this.p.length / 3 }
  vert(p: V3, n: V3, uv: P2, m: number, ao = 1): number {
    this.p.push(p[0], p[1], p[2]); this.n.push(n[0], n[1], n[2]); this.t.push(uv[0], uv[1]); this.s.push(m)
    const k = this.shade * ao; this.c.push(this.tint[0] * k, this.tint[1] * k, this.tint[2] * k)
    return this.count - 1
  }
  /** a,b,c,d counter-clockwise seen from outside */
  quad(a: V3, b: V3, c: V3, d: V3, m: number, uv: [P2, P2, P2, P2] = [[0, 0], [1, 0], [1, 1], [0, 1]], ao: [number, number, number, number] = [1, 1, 1, 1]) {
    const n = norm(cross(sub(b, a), sub(d, a)))
    const k = this.vert(a, n, uv[0], m, ao[0]); this.vert(b, n, uv[1], m, ao[1]); this.vert(c, n, uv[2], m, ao[2]); this.vert(d, n, uv[3], m, ao[3])
    this.i.push(k, k + 1, k + 2, k, k + 2, k + 3)
  }
  tri(a: V3, b: V3, c: V3, m: number, ao = 1) {
    const n = norm(cross(sub(b, a), sub(c, a))), k = this.vert(a, n, [0, 0], m, ao); this.vert(b, n, [1, 0], m, ao); this.vert(c, n, [0.5, 1], m, ao); this.i.push(k, k + 1, k + 2)
  }
  /** x0..x1, y0..y1, z0..z1. faces: string of 'xXyYzZ' to keep (lower = negative side) */
  box(x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, m: number, faces = 'xXyYZ', ao = 1) {
    const q = (a: V3, b: V3, c: V3, d: V3, w: number, h: number) => this.quad(a, b, c, d, m, [[0, 0], [w, 0], [w, h], [0, h]], [ao, ao, ao, ao])
    const w = x1 - x0, h = y1 - y0, l = z1 - z0
    if (faces.includes('Z')) q([x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], w, h)
    if (faces.includes('z')) q([x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], w, h)
    if (faces.includes('X')) q([x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], l, h)
    if (faces.includes('x')) q([x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], l, h)
    if (faces.includes('Y')) q([x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], w, l)
    if (faces.includes('y')) q([x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], w, l)
  }
  /** box with a small chamfer on the front edges, catches light like real joinery and stone */
  cbox(x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, m: number, b = 0.012) {
    const f = z1 - b
    this.quad([x0 + b, y0 + b, z1], [x1 - b, y0 + b, z1], [x1 - b, y1 - b, z1], [x0 + b, y1 - b, z1], m)
    this.quad([x0, y0, f], [x1, y0, f], [x1 - b, y0 + b, z1], [x0 + b, y0 + b, z1], m)
    this.quad([x1, y0, f], [x1, y1, f], [x1 - b, y1 - b, z1], [x1 - b, y0 + b, z1], m)
    this.quad([x1, y1, f], [x0, y1, f], [x0 + b, y1 - b, z1], [x1 - b, y1 - b, z1], m)
    this.quad([x0, y1, f], [x0, y0, f], [x0 + b, y0 + b, z1], [x0 + b, y1 - b, z1], m)
    this.box(x0, x1, y0, y1, z0, f, m, 'xXyY')
  }
  /**
   * Sweep a moulding along a path lying in the XY plane. profile = [offset to the left of the path, z].
   * Mitred corners; `smooth` averages normals along the path (arches).
   */
  sweep(profile: P2[], path: P2[], m: number, o: { closed?: boolean; smooth?: boolean; ao?: number } = {}) {
    const n = path.length, segs = o.closed ? n : n - 1
    const dir = (i: number): P2 => { const a = path[i % n]!, b = path[(i + 1) % n]!, l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[0] - a[0]) / l, (b[1] - a[1]) / l] }
    const left = (d: P2): P2 => [-d[1], d[0]]
    const mit: P2[] = path.map((_, i) => {
      const d0 = o.closed || i > 0 ? dir((i - 1 + n) % n) : dir(i), d1 = o.closed || i < n - 1 ? dir(i) : d0, a = left(d0), b = left(d1), k = 1 + a[0] * b[0] + a[1] * b[1]
      return k < 0.2 ? b : [(a[0] + b[0]) / k, (a[1] + b[1]) / k]
    })
    const co = (profile[0]![0] + profile[profile.length - 1]![0]) / 2
    for (let i = 0; i < segs; i++) {
      const j = (i + 1) % n, A = path[i]!, B = path[j]!, L = left(dir(i)), len = Math.hypot(B[0] - A[0], B[1] - A[1])
      for (let k = 0; k < profile.length - 1; k++) {
        const p = profile[k]!, q = profile[k + 1]!
        let no = q[1] - p[1], nz = -(q[0] - p[0]); const nl = Math.hypot(no, nz) || 1; no /= nl; nz /= nl
        const mo = (p[0] + q[0]) / 2 - co, mz = (p[1] + q[1]) / 2 + 0.03
        if (no * mo + nz * mz < 0) { no = -no; nz = -nz }
        const nn = (v: P2): V3 => norm([v[0] * no, v[1] * no, nz])
        const na = o.smooth ? nn(mit[i]!) : nn(L), nb = o.smooth ? nn(mit[j]!) : nn(L)
        const P = (o2: P2, c: P2, mm: P2): V3 => [c[0] + mm[0] * o2[0], c[1] + mm[1] * o2[0], o2[1]]
        const a = P(p, A, mit[i]!), b = P(p, B, mit[j]!), c = P(q, B, mit[j]!), d = P(q, A, mit[i]!), ao = o.ao ?? 1
        const v = this.vert(a, na, [0, 0], m, ao); this.vert(b, nb, [len, 0], m, ao); this.vert(c, nb, [len, 1], m, ao); this.vert(d, na, [0, 1], m, ao)
        const g = cross(sub(b, a), sub(c, a))
        if (g[0] * na[0] + g[1] * na[1] + g[2] * na[2] >= 0) this.i.push(v, v + 1, v + 2, v, v + 2, v + 3)
        else this.i.push(v, v + 2, v + 1, v, v + 3, v + 2)
      }
    }
  }
  /** surface of revolution about a vertical axis; profile [radius, y] from bottom to top. arc in radians centred on +Z */
  lathe(profile: P2[], seg: number, cx: number, cz: number, m: number, o: { arc?: number; y?: number; sx?: number; smoothV?: boolean } = {}) {
    const arc = o.arc ?? Math.PI * 2, y0 = o.y ?? 0
    for (let k = 0; k < profile.length - 1; k++) {
      const p = profile[k]!, q = profile[k + 1]!; let nr = q[1] - p[1], ny = p[0] - q[0]; const l = Math.hypot(nr, ny) || 1; nr /= l; ny /= l
      const base = this.count
      for (let s = 0; s <= seg; s++) {
        const a = -arc / 2 + (arc * s) / seg, sx = Math.sin(a), cz2 = Math.cos(a), n: V3 = [sx * nr, ny, cz2 * nr]
        this.vert([cx + sx * p[0], y0 + p[1], cz + cz2 * p[0]], n, [s / seg, p[1]], m); this.vert([cx + sx * q[0], y0 + q[1], cz + cz2 * q[0]], n, [s / seg, q[1]], m)
      }
      for (let s = 0; s < seg; s++) { const v = base + s * 2; this.i.push(v, v + 2, v + 3, v, v + 3, v + 1) }
    }
  }
  /** flat polygon (with holes) facing +Z at depth z, optional side walls back to z0 */
  poly(outer: P2[], holes: P2[][], z: number, m: number, o: { z0?: number; sideM?: number; ao?: number; holeSides?: boolean } = {}) {
    const V = (r: P2[]) => r.map((q) => new Vector2(q[0], q[1]))
    const oo = V(outer), hh = holes.map(V)
    if (ShapeUtils.isClockWise(oo)) oo.reverse()
    hh.forEach((h) => { if (!ShapeUtils.isClockWise(h)) h.reverse() })
    const f = ShapeUtils.triangulateShape(oo, hh), all = [oo, ...hh].flat(), b = this.count, ao = o.ao ?? 1
    for (const q of all) this.vert([q.x, q.y, z], [0, 0, 1], [q.x, q.y], m, ao)
    for (const t of f) this.i.push(b + t[0]!, b + t[1]!, b + t[2]!)
    if (o.z0 !== undefined) {
      const rings = o.holeSides === false ? [oo] : [oo, ...hh]
      for (const r of rings) for (let i = 0; i < r.length; i++) {
        const a = r[i]!, c = r[(i + 1) % r.length]!
        this.quad([a.x, a.y, o.z0], [c.x, c.y, o.z0], [c.x, c.y, z], [a.x, a.y, z], o.sideM ?? m)
      }
    }
  }
  tube(path: V3[], r: number, seg: number, m: number) {
    const rings: number[] = []
    path.forEach((p, i) => {
      const a = path[Math.max(0, i - 1)]!, b = path[Math.min(path.length - 1, i + 1)]!, t = norm(sub(b, a)), up: V3 = Math.abs(t[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0], u = norm(cross(up, t)), v = cross(t, u)
      rings.push(this.count)
      for (let s = 0; s <= seg; s++) { const g = (s / seg) * Math.PI * 2, c = Math.cos(g), d = Math.sin(g), n: V3 = [u[0] * c + v[0] * d, u[1] * c + v[1] * d, u[2] * c + v[2] * d]; this.vert([p[0] + n[0] * r, p[1] + n[1] * r, p[2] + n[2] * r], n, [s / seg, i], m) }
    })
    for (let k = 0; k < rings.length - 1; k++) for (let s = 0; s < seg; s++) { const a = rings[k]! + s, b = rings[k + 1]! + s; this.i.push(a, a + 1, b + 1, a, b + 1, b) }
  }
  sphere(cx: number, cy: number, cz: number, r: number, m: number, seg = 8, rows = 5) {
    const pr: P2[] = []
    for (let k = 0; k <= rows; k++) { const a = -Math.PI / 2 + (Math.PI * k) / rows; pr.push([Math.cos(a) * r, Math.sin(a) * r]) }
    const b = this.count
    for (const [rr, y] of pr) for (let s = 0; s <= seg; s++) { const g = (s / seg) * Math.PI * 2; this.vert([cx + Math.sin(g) * rr, cy + y, cz + Math.cos(g) * rr], [Math.sin(g) * rr / r, y / r, Math.cos(g) * rr / r], [s / seg, y], m) }
    for (let k = 0; k < rows; k++) for (let s = 0; s < seg; s++) { const v = b + k * (seg + 1) + s; this.i.push(v, v + 1, v + seg + 2, v, v + seg + 2, v + seg + 1) }
  }
  /** tiny octahedron, good enough for a fairy-light bulb */
  bulb(x: number, y: number, z: number, r: number, m: number) {
    const v: V3[] = [[x + r, y, z], [x, y, z + r], [x - r, y, z], [x, y, z - r], [x, y + r, z], [x, y - r, z]], b = this.count
    v.forEach((p) => this.vert(p, norm([p[0] - x, p[1] - y, p[2] - z]), [0, 0], m))
    for (let k = 0; k < 4; k++) this.i.push(b + ((k + 1) % 4), b + k, b + 4, b + k, b + ((k + 1) % 4), b + 5)
  }
  build(): MeshArrays {
    const N = this.count, normal = new Int8Array(N * 4), color = new Uint8Array(N * 4)
    for (let k = 0; k < N; k++) {
      normal[k * 4] = Math.round(this.n[k * 3]! * 127); normal[k * 4 + 1] = Math.round(this.n[k * 3 + 1]! * 127); normal[k * 4 + 2] = Math.round(this.n[k * 3 + 2]! * 127)
      for (let j = 0; j < 3; j++) color[k * 4 + j] = Math.max(0, Math.min(255, Math.round(this.c[k * 3 + j]! * 200)))   // 200/255 leaves headroom for bright tints
      color[k * 4 + 3] = 255
    }
    return { position: new Float32Array(this.p), normal, uv: new Float32Array(this.t), surf: new Float32Array(this.s), color, index: new Uint32Array(this.i) }
  }
}
