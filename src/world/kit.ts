/**
 * The architectural kit: every repeated piece of a London facade, modelled in code.
 * Local frame: origin at the bottom centre of the opening/bay on the wall face, +X right, +Y up, +Z towards the street.
 */
import { MeshBuilder, type MeshArrays } from './meshBuilder'
import { M, TINT, U } from './layout'
import { mulberry } from './random'
type P2 = [number, number]
export interface UnitDef { w: number; h: number; mesh: MeshArrays; bulbs?: number[] }

const rect = (w: number, h: number, y = 0): P2[] => [[-w / 2, y], [-w / 2, y + h], [w / 2, y + h], [w / 2, y]] // up left side, over, down right: "left" of the path is outside
const arcPts = (r: number, cy: number, n: number, a0 = Math.PI, a1 = 0, cx = 0): P2[] => Array.from({ length: n + 1 }, (_, i) => { const a = a0 + ((a1 - a0) * i) / n; return [cx + Math.cos(a) * r, cy + Math.sin(a) * r] as P2 })
const PAINT = M.PAINT + TINT
/** 0 = close up, 1 = seen from more than ~40 m */
let LOD = 0

/** recess: reveals, sash box, glazing bars and one lit room behind the glass */
function sash(b: MeshBuilder, w: number, h: number, o: { cols: number; rows: number; depth?: number; frame?: number; meet?: boolean; wallM: number; glass?: number; headM?: number }) {
  const D = -(o.depth ?? 0.2), f = 0.07, fm = o.frame ?? M.PAINT, g = D - 0.035
  // reveals
  b.quad([-w / 2, 0, 0], [-w / 2, 0, D], [-w / 2, h, D], [-w / 2, h, 0], o.wallM, undefined, [0.95, 0.55, 0.55, 0.95])
  b.quad([w / 2, 0, D], [w / 2, 0, 0], [w / 2, h, 0], [w / 2, h, D], o.wallM, undefined, [0.55, 0.95, 0.95, 0.55])
  b.quad([-w / 2, h, D], [w / 2, h, D], [w / 2, h, 0], [-w / 2, h, 0], o.headM ?? o.wallM, undefined, [0.4, 0.4, 0.75, 0.75])
  // frame
  b.box(-w / 2, -w / 2 + f, 0, h, D - 0.06, D, fm, 'XZ'); b.box(w / 2 - f, w / 2, 0, h, D - 0.06, D, fm, 'xZ')
  b.box(-w / 2, w / 2, h - f, h, D - 0.06, D, fm, 'yZ'); b.box(-w / 2, w / 2, 0, f * 1.2, D - 0.06, D, fm, 'YZ')
  const gx0 = -w / 2 + f, gx1 = w / 2 - f, gy0 = f * 1.2, gy1 = h - f
  if (LOD) { o = { ...o, cols: Math.min(o.cols, 2), rows: Math.min(o.rows, 2) } }
  if (o.meet !== false) b.box(gx0, gx1, h * 0.5 - 0.025, h * 0.5 + 0.025, D - 0.05, D - 0.008, fm, 'yYZ')
  const t = 0.012
  for (let k = 1; k < o.cols; k++) { const x = gx0 + ((gx1 - gx0) * k) / o.cols; b.box(x - t, x + t, gy0, gy1, D - 0.04, D - 0.014, fm, 'xXZ') }
  for (let k = 1; k < o.rows; k++) { const y = gy0 + ((gy1 - gy0) * k) / o.rows; if (o.meet !== false && Math.abs(y - h / 2) < 0.06) continue; b.box(gx0, gx1, y - t, y + t, D - 0.04, D - 0.014, fm, 'yYZ') }
  b.quad([gx0, gy0, g], [gx1, gy0, g], [gx1, gy1, g], [gx0, gy1, g], o.glass ?? M.GLASS_ROOM)
}
const sill = (b: MeshBuilder, w: number, m: number, p = 0.12, h = 0.11) => { b.cbox(-w / 2, w / 2, -h, 0, -0.02, p, m, 0.018); b.box(-w / 2 + 0.03, w / 2 - 0.03, -h - 0.04, -h, 0, p * 0.55, m, 'xXyZ', 0.8) }
const ARCHITRAVE: P2[] = [[0, 0], [0, 0.05], [0.07, 0.055], [0.075, 0.075], [0.15, 0.08], [0.16, 0.115], [0.2, 0.115], [0.2, 0]]
function architrave(b: MeshBuilder, w: number, h: number, m: number, k = 1) { b.sweep(ARCHITRAVE.map(([o, z]) => [o * k, z] as P2), rect(w, h), m) }
function keystone(b: MeshBuilder, y0: number, y1: number, w: number, z: number, m: number) {
  const a = w * 0.36, c = w * 0.5
  b.quad([-a, y0, z], [a, y0, z], [c, y1, z + 0.03], [-c, y1, z + 0.03], m); b.quad([a, y0, z], [a, y0, 0], [c, y1, 0], [c, y1, z + 0.03], m); b.quad([-a, y0, 0], [-a, y0, z], [-c, y1, z + 0.03], [-c, y1, 0], m); b.quad([-a, y0, 0], [a, y0, 0], [a, y0, z], [-a, y0, z], m, undefined, [0.6, 0.6, 0.8, 0.8]); b.quad([-c, y1, z + 0.03], [c, y1, z + 0.03], [c, y1, 0], [-c, y1, 0], m)
}
function console_(b: MeshBuilder, x: number, y: number, m: number, w = 0.12, h = 0.34, d = 0.2) {
  // scrolled bracket: side profile extruded
  const pr: P2[] = []; for (let i = 0; i <= 8; i++) { const t = i / 8; pr.push([d * (0.35 + 0.65 * Math.pow(t, 1.4)) + 0.018 * Math.sin(t * Math.PI * 2), y + h * t]) }
  for (let i = 0; i < 8; i++) { const [z0, y0] = pr[i]!, [z1, y1] = pr[i + 1]!; b.quad([x - w / 2, y0, z0], [x + w / 2, y0, z0], [x + w / 2, y1, z1], [x - w / 2, y1, z1], m); b.quad([x + w / 2, y0, z0], [x + w / 2, y0, 0], [x + w / 2, y1, 0], [x + w / 2, y1, z1], m, undefined, [0.8, 0.6, 0.6, 0.8]); b.quad([x - w / 2, y0, 0], [x - w / 2, y0, z0], [x - w / 2, y1, z1], [x - w / 2, y1, 0], m, undefined, [0.6, 0.8, 0.8, 0.6]) }
  b.quad([x - w / 2, y, 0], [x + w / 2, y, 0], [x + w / 2, y, pr[0]![0]], [x - w / 2, y, pr[0]![0]], m, undefined, [0.5, 0.5, 0.7, 0.7])
}
const CORN: P2[] = [[0, 0], [0, 0.05], [0.03, 0.07], [0.05, 0.16], [0.1, 0.2], [0.14, 0.2], [0.16, 0.235], [0.19, 0.235], [0.19, 0]]
/** straight horizontal moulding facing the street: profile [height above y, projection] */
function ledge(b: MeshBuilder, x0: number, x1: number, y: number, m: number, pr: P2[], ret = true) {
  const P = ret ? ([[x0, y - 0], [x1, y]] as P2[]) : ([[x0, y], [x1, y]] as P2[])
  b.sweep(pr, P, m)
  if (ret) for (const sx of [0, 1]) { const x = sx ? x1 : x0; for (let k = 0; k < pr.length - 1; k++) { const a = pr[k]!, c = pr[k + 1]!; if (a[0] === c[0]) continue; const A: [number, number, number] = [x, y + a[0], 0], B: [number, number, number] = [x, y + a[0], a[1]], C: [number, number, number] = [x, y + c[0], c[1]], D: [number, number, number] = [x, y + c[0], 0]; if (sx) b.quad(B, A, D, C, m); else b.quad(A, B, C, D, m) } }
}
const smallHood: P2[] = [[0, 0], [0, 0.06], [0.03, 0.07], [0.04, 0.12], [0.07, 0.14], [0.1, 0.14], [0.12, 0]]

function ped(b: MeshBuilder, w: number, y: number, seg: boolean, m: number) {
  const hw = w / 2 + 0.36
  b.box(-w / 2 - 0.2, w / 2 + 0.2, y, y + 0.2, 0, 0.07, m, 'xXyZ')
  ledge(b, -hw, hw, y + 0.2, m, CORN)
  const base = y + 0.39
  if (seg) {
    const rise = 0.34, R = (hw * hw + rise * rise) / (2 * rise), cy = base + rise - R, a = Math.asin(hw / R), pts = arcPts(R, cy, 12, Math.PI / 2 + a, Math.PI / 2 - a)
    b.poly([...pts, [hw, base - 0.01], [-hw, base - 0.01]], [], 0.05, m, { ao: 0.8 }); b.sweep([[-0.13, 0.05], [-0.12, 0.13], [-0.06, 0.17], [-0.04, 0.23], [0, 0.23], [0, 0]], pts, m, { smooth: true })
  } else {
    const rise = 0.5; b.poly([[-hw, base], [0, base + rise], [hw, base]], [], 0.05, m, { ao: 0.8 })
    b.sweep([[-0.13, 0.05], [-0.12, 0.13], [-0.06, 0.17], [-0.04, 0.23], [0, 0.23], [0, 0]], [[-hw - 0.02, base - 0.01], [0, base + rise], [hw + 0.02, base - 0.01]], m)
  }
  for (const s of [-1, 1]) console_(b, s * (w / 2 + 0.13), y - 0.16, m, 0.13, 0.36, 0.2)
}
function baluster(b: MeshBuilder, x: number, y: number, h: number, z: number, m: number, seg = 6) {
  const p: P2[] = [[0.07, 0], [0.07, 0.06], [0.035, 0.09], [0.075, 0.26], [0.07, 0.36], [0.035, 0.62], [0.03, 0.78], [0.05, 0.84], [0.065, 0.9], [0.065, 1]].map(([r, t]) => [r!, t! * h] as P2)
  b.lathe(LOD ? [p[0]!, p[2]!, p[3]!, p[6]!, p[9]!] : p, LOD ? 4 : seg, x, z, m, { y })
}
function balRun(b: MeshBuilder, w: number, h: number, m: number, o: { ped: number; n: number; z?: number; d?: number }) {
  const z = o.z ?? 0, d = o.d ?? 0.26
  b.box(-w / 2, w / 2, 0, h * 0.14, z - d / 2, z + d / 2, m, 'YZz'); b.sweep([[0, -0], [0, 0]], [[0, 0], [0.001, 0]], m)
  b.cbox(-w / 2, w / 2, h * 0.86, h, z - d / 2 - 0.03, z + d / 2 + 0.03, m, 0.02); b.box(-w / 2, w / 2, h * 0.86, h, z - d / 2 - 0.03, z, m, 'zyY')
  if (o.ped) for (const s of [-1, 1]) { const x = s * (w / 2 - o.ped / 2); b.cbox(x - o.ped / 2, x + o.ped / 2, 0, h * 0.86, z - d / 2 - 0.01, z + d / 2 + 0.01, m, 0.01) }
  const x0 = -w / 2 + o.ped, x1 = w / 2 - o.ped
  for (let k = 0; k < o.n; k++) baluster(b, x0 + ((x1 - x0) * (k + 0.5)) / o.n, h * 0.14, h * 0.72, z, m)
}
/** evergreen sprigs scattered around a curve, with warm bulbs and a few baubles */
function foliage(b: MeshBuilder, pts: { p: [number, number, number]; r: number }[], density: number, seed: number, bulbs = 0, baubles = 0, front = false) {
  const R = mulberry(seed)
  if (LOD) { density = Math.round(density * 0.3); bulbs = Math.round(bulbs * 0.45); baubles = Math.round(baubles * 0.4) }
  const fat = LOD ? 1.9 : 1
  const place = (rr: number) => { const i = Math.floor(R() * pts.length), q = pts[i]!; let a = R() * 6.283, e = Math.acos(2 * R() - 1); let n: [number, number, number] = [Math.sin(e) * Math.cos(a), Math.cos(e), Math.sin(e) * Math.sin(a)]; if (front && n[2] < -0.2) n[2] = -n[2]; return { q, n, x: q.p[0] + n[0] * q.r * rr, y: q.p[1] + n[1] * q.r * rr, z: q.p[2] + n[2] * q.r * rr } }
  for (let k = 0; k < density; k++) {
    const { n, x, y, z, q } = place(0.35 + 0.5 * R()), l = 0.1 + R() * 0.12 + q.r * 0.25, w = (0.022 + R() * 0.02) * fat, a = R() * 6.283
    const d: [number, number, number] = [n[0] + (R() - 0.5) * 0.9, n[1] + (R() - 0.5) * 0.9 - 0.15, n[2] + (R() - 0.5) * 0.7], L = Math.hypot(...d) || 1, s: [number, number, number] = [Math.cos(a), Math.sin(a) * 0.4, Math.sin(a)]
    b.shade = 0.6 + R() * 0.55
    const tip: [number, number, number] = [x + (d[0] / L) * l, y + (d[1] / L) * l, z + (d[2] / L) * l], m: [number, number, number] = [x + (d[0] / L) * l * 0.45, y + (d[1] / L) * l * 0.45, z + (d[2] / L) * l * 0.45]
    const c = b.count, nn: [number, number, number] = n
    b.vert([x, y, z], nn, [0, 0], M.LEAF, 0.55); b.vert([m[0] + s[0] * w, m[1] + s[1] * w, m[2] + s[2] * w], nn, [0, 0], M.LEAF, 0.85); b.vert(tip, nn, [0, 0], M.LEAF, 1.15); b.vert([m[0] - s[0] * w, m[1] - s[1] * w, m[2] - s[2] * w], nn, [0, 0], M.LEAF, 0.85)
    b.i.push(c, c + 1, c + 2, c, c + 2, c + 3)
  }
  b.shade = 1
  for (let k = 0; k < baubles; k++) { const { x, y, z, q } = place(0.95); b.tint = R() < 0.5 ? [0.9, 0.1, 0.08] : [1.2, 0.8, 0.3]; b.sphere(x, y, z, 0.03 + q.r * 0.12, M.GOLD, LOD ? 5 : 8, LOD ? 3 : 5) }
  b.tint = [1, 0.72, 0.38]
  for (let k = 0; k < bulbs; k++) { const { x, y, z } = place(1.05); b.bulb(x, y, z, 0.014 * fat, M.GLOW) }
  b.tint = [1, 1, 1]
}

function shopStone(b: MeshBuilder, arch: boolean, door: boolean) {
  const W = 3.7, H = 5.7, m = M.RUSTIC, op = arch ? 2.7 : 2.9, top = arch ? 3.1 : 4.3, D = -0.42
  const outer: P2[] = [[-W / 2, 0], [W / 2, 0], [W / 2, H], [-W / 2, H]]
  const head = arch ? arcPts(op / 2, top, 16) : ([[-op / 2, top], [op / 2, top]] as P2[])
  const hole: P2[] = [[-op / 2, 0], ...head, [op / 2, 0]]
  b.poly([...outer.slice(0, 1), [-op / 2, 0], ...head, [op / 2, 0], ...outer.slice(1)], [], 0, m)
  for (let i = 0; i < hole.length - 1; i++) { const a = hole[i]!, c = hole[i + 1]!; b.quad([c[0], c[1], D], [c[0], c[1], 0], [a[0], a[1], 0], [a[0], a[1], D], M.PORTLAND, undefined, [0.5, 1, 1, 0.5]) }
  b.sweep([[0, 0], [0, 0.05], [0.1, 0.06], [0.12, 0.09], [0.24, 0.1], [0.26, 0.14], [0.3, 0.14], [0.3, 0]], hole, M.PORTLAND, { smooth: false })
  if (arch) keystone(b, top + op / 2 - 0.06, top + op / 2 + 0.62, 0.42, 0.17, M.PORTLAND)
  else { b.box(-op / 2, op / 2, 4.42, 5.2, 0, 0.03, M.GRANITE, 'xXyYZ', 0.6); keystone(b, 4.3, 4.44, 0.01, 0.01, M.PORTLAND) }
  for (const s of [-1, 1]) { const x0 = s < 0 ? -W / 2 : op / 2 + 0.3, x1 = s < 0 ? -op / 2 - 0.3 : W / 2; b.box(x0, x1, 0, 0.55, 0, 0.06, M.GRANITE, 'xXYZ'); b.box(x0 + 0.02, x1 - 0.02, 0.55, 0.6, 0, 0.035, M.GRANITE, 'xXYZ') }
  shopGlass(b, op, top, D, door, arch ? op / 2 : 0, M.BRONZE)
}
/** glazing screen filling an opening of width w up to h (plus an optional arched head) */
function shopGlass(b: MeshBuilder, w: number, h: number, D: number, door: boolean, archR: number, fm: number) {
  const f = 0.07, st = 0.42, tr = archR ? h : 3.32, x0 = -w / 2, x1 = w / 2
  b.box(x0, x0 + f, 0, h, D, D + 0.09, fm, 'XZ'); b.box(x1 - f, x1, 0, h, D, D + 0.09, fm, 'xZ')
  b.box(x0, x1, tr - 0.05, tr + 0.05, D, D + 0.11, fm, 'yYZ')
  if (!archR) b.box(x0, x1, h - f, h, D, D + 0.09, fm, 'yZ')
  // transom lights / fanlight
  if (archR) { for (const a of [0.25, 0.5, 0.75]) { const c = Math.cos(a * Math.PI), s = Math.sin(a * Math.PI), t = 0.018; b.quad([c * 0.35 + s * t, h + s * 0.35 - c * t, D + 0.06], [c * archR + s * t, h + s * archR - c * t, D + 0.06], [c * archR - s * t, h + s * archR + c * t, D + 0.06], [c * 0.35 - s * t, h + s * 0.35 + c * t, D + 0.06], fm) } b.sweep([[-0.02, D + 0.04], [-0.02, D + 0.065], [0.02, D + 0.065], [0.02, D + 0.04]], arcPts(0.35, h, 10), fm); b.quad([-archR, h + 0.04, D + 0.02], [archR, h + 0.04, D + 0.02], [archR, h + archR, D + 0.02], [-archR, h + archR, D + 0.02], M.GLASS_ROOM, [[0, 0.1], [1, 0.1], [1, 0.9], [0, 0.9]]) }
  else { for (const k of [1, 2]) { const x = x0 + (w * k) / 3; b.box(x - 0.02, x + 0.02, tr, h, D, D + 0.07, fm, 'xXZ') } b.quad([x0 + f, tr + 0.04, D + 0.02], [x1 - f, tr + 0.04, D + 0.02], [x1 - f, h - f, D + 0.02], [x0 + f, h - f, D + 0.02], M.GLASS_ROOM, [[0, 0.1], [1, 0.1], [1, 0.55], [0, 0.55]]) }
  if (!door) {
    b.cbox(x0, x1, 0, st, D - 0.02, D + 0.16, M.GRANITE, 0.02); b.box(x0 + f, x1 - f, st, st + 0.06, D, D + 0.1, fm, 'YZ')
    b.quad([x0 + f, st + 0.05, D + 0.02], [x1 - f, st + 0.05, D + 0.02], [x1 - f, tr - 0.05, D + 0.02], [x0 + f, tr - 0.05, D + 0.02], M.GLASS_SHOP)
  } else {
    const dw = 1.0, dz = D - 0.75, sx = 0.98
    // splayed lobby with glass returns and a pair of doors
    b.box(x0 + f, -sx, 0, st, D - 0.02, D + 0.1, M.GRANITE, 'xXYZ'); b.box(sx, x1 - f, 0, st, D - 0.02, D + 0.1, M.GRANITE, 'xXYZ')
    b.quad([x0 + f, st, D + 0.02], [-sx, st, D + 0.02], [-sx, tr - 0.05, D + 0.02], [x0 + f, tr - 0.05, D + 0.02], M.GLASS_SHOP, [[0, 0], [0.13, 0], [0.13, 1], [0, 1]]); b.quad([sx, st, D + 0.02], [x1 - f, st, D + 0.02], [x1 - f, tr - 0.05, D + 0.02], [sx, tr - 0.05, D + 0.02], M.GLASS_SHOP, [[0.87, 0], [1, 0], [1, 1], [0.87, 1]])
    b.quad([-sx, 0, D + 0.02], [-dw + 0.05, 0, dz], [-dw + 0.05, tr, dz], [-sx, tr, D + 0.02], fm, undefined, [0.9, 0.5, 0.5, 0.9]); b.quad([dw - 0.05, 0, dz], [sx, 0, D + 0.02], [sx, tr, D + 0.02], [dw - 0.05, tr, dz], fm, undefined, [0.5, 0.9, 0.9, 0.5])
    b.quad([-dw, tr - 0.05, dz], [dw, tr - 0.05, dz], [sx, tr - 0.05, D + 0.02], [-sx, tr - 0.05, D + 0.02], M.PAINT, undefined, [0.6, 0.6, 0.9, 0.9])
    b.tint = [1, 0.8, 0.55]; b.box(-0.09, 0.09, tr - 0.07, tr - 0.052, dz + 0.3, dz + 0.48, M.GLOW, 'yxXZz'); b.tint = [1, 1, 1]
    b.box(-dw + 0.05, dw - 0.05, 2.62, 2.7, dz, dz + 0.06, fm, 'yYZ'); b.quad([-dw + 0.08, 2.7, dz + 0.01], [dw - 0.08, 2.7, dz + 0.01], [dw - 0.08, tr - 0.05, dz + 0.01], [-dw + 0.08, tr - 0.05, dz + 0.01], M.GLASS_ROOM, [[0, 0.2], [1, 0.2], [1, 0.4], [0, 0.4]])
    for (const s of [-1, 1]) {
      const a = s < 0 ? -dw + 0.05 : 0.01, c = s < 0 ? -0.01 : dw - 0.05
      b.box(a, a + 0.1, 0.02, 2.62, dz, dz + 0.045, fm, 'xXZ'); b.box(c - 0.1, c, 0.02, 2.62, dz, dz + 0.045, fm, 'xXZ'); b.box(a, c, 0.02, 0.3, dz, dz + 0.045, fm, 'YZ'); b.box(a, c, 2.5, 2.62, dz, dz + 0.045, fm, 'yZ')
      b.quad([a + 0.1, 0.3, dz + 0.02], [c - 0.1, 0.3, dz + 0.02], [c - 0.1, 2.5, dz + 0.02], [a + 0.1, 2.5, dz + 0.02], M.GLASS_ROOM, [[s < 0 ? 0 : 0.5, 0], [s < 0 ? 0.5 : 1, 0], [s < 0 ? 0.5 : 1, 0.8], [s < 0 ? 0 : 0.5, 0.8]])
      const hx = s < 0 ? c - 0.05 : a + 0.05; b.tube([[hx, 0.95, dz + 0.1], [hx, 1.45, dz + 0.1]], 0.014, 6, M.GOLD); for (const y of [0.97, 1.43]) b.box(hx - 0.01, hx + 0.01, y - 0.01, y + 0.01, dz + 0.04, dz + 0.1, M.GOLD, 'xXyY')
    }
    b.quad([-sx, 0.012, D + 0.05], [sx, 0.012, D + 0.05], [dw, 0.012, dz], [-dw, 0.012, dz], M.GRANITE, undefined, [1, 1, 0.7, 0.7])
  }
}
function shopTimber(b: MeshBuilder, door: boolean) {
  const W = 2.7, H = 3.9, D = -0.12, fas0 = 2.98, fas1 = 3.52, pw = 0.24
  for (const s of [-1, 1]) {
    const x0 = s < 0 ? -W / 2 : W / 2 - pw, x1 = x0 + pw, cx = (x0 + x1) / 2
    b.cbox(x0, x1, 0, fas0, D, 0.09, PAINT, 0.01); b.cbox(x0 - 0.015, x1 + 0.015, 0, 0.38, D, 0.125, PAINT, 0.012); b.cbox(x0 - 0.012, x1 + 0.012, fas0 - 0.16, fas0 - 0.06, D, 0.12, PAINT, 0.012)
    b.sweep([[0, 0.092], [-0.012, 0.075], [-0.02, 0.092]], [[x0 + 0.05, 0.5], [x0 + 0.05, fas0 - 0.26], [x1 - 0.05, fas0 - 0.26], [x1 - 0.05, 0.5]], PAINT, { closed: true })
    console_(b, cx, fas0 - 0.04, PAINT, pw * 0.86, fas1 - fas0 + 0.1, 0.24)
  }
  const x0 = -W / 2 + pw, x1 = W / 2 - pw
  b.quad([-W / 2, fas0 - 0.1, 0.03], [W / 2, fas0 - 0.1, 0.03], [W / 2, fas1 + 0.24, 0.03], [-W / 2, fas1 + 0.24, 0.03], PAINT)
  b.quad([x0, fas0, 0.08], [x1, fas0, 0.08], [x1, fas1, 0.16], [x0, fas1, 0.16], PAINT); b.sweep([[0, 0.05], [0, 0.11], [0.04, 0.11], [0.05, 0.08]], [[x0, fas0 - 0.05], [x1, fas0 - 0.05]], PAINT)
  ledge(b, -W / 2 - 0.02, W / 2 + 0.02, fas1 + 0.04, PAINT, [[0, 0.1], [0, 0.17], [0.04, 0.2], [0.07, 0.28], [0.1, 0.3], [0.14, 0.31], [0.17, 0.31], [0.24, 0]]); b.box(-W / 2, W / 2, fas1 + 0.2, H, -0.02, 0.0, M.LEAD, 'Z')
  b.quad([x0, fas0 - 0.05, D], [x1, fas0 - 0.05, D], [x1, fas0 - 0.05, 0.06], [x0, fas0 - 0.05, 0.06], PAINT, undefined, [0.6, 0.6, 0.6, 0.6]) 
  const st = 0.62, tr = 2.3, gt = fas0 - 0.06
  const win = (a: number, c: number, n: number, u0: number, u1: number) => {
    b.box(a, c, 0, st, D - 0.02, 0.02, PAINT, 'xXYZ')
    const pn = Math.max(1, Math.round((c - a) / 0.75)); for (let k = 0; k < pn; k++) { const p0 = a + ((c - a) * k) / pn + 0.06, p1 = a + ((c - a) * (k + 1)) / pn - 0.06; b.sweep([[0, 0.022], [-0.018, 0.005], [-0.045, 0.022]], [[p0, 0.13], [p0, st - 0.1], [p1, st - 0.1], [p1, 0.13]], PAINT, { closed: true }) }
    b.cbox(a - 0.01, c + 0.01, st, st + 0.05, D, 0.07, PAINT, 0.01)
    b.quad([a, st + 0.05, D + 0.015], [c, st + 0.05, D + 0.015], [c, gt, D + 0.015], [a, gt, D + 0.015], M.GLASS_SHOP, [[u0, 0], [u1, 0], [u1, 1], [u0, 1]])
    for (let k = 0; k <= n; k++) { const x = a + ((c - a) * k) / n, t = k === 0 || k === n ? 0.035 : 0.018; b.box(x - t, x + t, st, gt, D, D + 0.05, PAINT, 'xXZ') }
    b.box(a, c, tr - 0.022, tr + 0.022, D, D + 0.055, PAINT, 'yYZ'); b.box(a, c, gt - 0.05, gt, D, D + 0.05, PAINT, 'yZ')
    for (let k = 0; k < n * 2; k++) { const x = a + ((c - a) * (k + 0.5)) / (n * 2); if (k % 1 === 0) b.box(x - 0.009, x + 0.009, tr, gt, D, D + 0.035, PAINT, 'xXZ') }
  }
  if (!door) win(x0, x1, 3, 0, 1)
  else {
    const dx0 = -0.5, dx1 = 0.5, dz = D - 0.55
    win(x0, dx0 - 0.03, 1, 0, 0.25); win(dx1 + 0.03, x1, 1, 0.75, 1)
    b.quad([dx0, 0, D + 0.02], [dx0, 0, dz], [dx0, gt, dz], [dx0, gt, D + 0.02], PAINT, undefined, [1, 0.5, 0.5, 1]); b.quad([dx1, 0, dz], [dx1, 0, D + 0.02], [dx1, gt, D + 0.02], [dx1, gt, dz], PAINT, undefined, [0.5, 1, 1, 0.5]); b.quad([dx0, gt, dz], [dx1, gt, dz], [dx1, gt, D + 0.02], [dx0, gt, D + 0.02], PAINT, undefined, [0.4, 0.4, 0.7, 0.7])
    b.box(dx0, dx1, 0.02, 0.85, dz, dz + 0.045, PAINT, 'YZ'); b.sweep([[0, dz + 0.046], [-0.018, dz + 0.03], [-0.045, dz + 0.046]], [[dx0 + 0.12, 0.16], [dx0 + 0.12, 0.74], [dx1 - 0.12, 0.74], [dx1 - 0.12, 0.16]], PAINT, { closed: true })
    b.box(dx0, dx0 + 0.11, 0.85, 2.12, dz, dz + 0.045, PAINT, 'xXZ'); b.box(dx1 - 0.11, dx1, 0.85, 2.12, dz, dz + 0.045, PAINT, 'xXZ'); b.box(dx0, dx1, 2.02, 2.16, dz, dz + 0.05, PAINT, 'yYZ')
    b.quad([dx0 + 0.11, 0.85, dz + 0.02], [dx1 - 0.11, 0.85, dz + 0.02], [dx1 - 0.11, 2.02, dz + 0.02], [dx0 + 0.11, 2.02, dz + 0.02], M.GLASS_ROOM, [[0.2, 0.2], [0.8, 0.2], [0.8, 0.8], [0.2, 0.8]]); b.quad([dx0, 2.16, dz + 0.02], [dx1, 2.16, dz + 0.02], [dx1, gt, dz + 0.02], [dx0, gt, dz + 0.02], M.GLASS_ROOM, [[0.2, 0.7], [0.8, 0.7], [0.8, 0.95], [0.2, 0.95]])
    b.sphere(dx1 - 0.055, 1.0, dz + 0.075, 0.03, M.GOLD, 8, 6); b.tint = [1, 0.8, 0.55]; b.bulb(0, gt - 0.1, dz + 0.28, 0.05, M.GLOW); b.tint = [1, 1, 1]; b.box(dx0, dx1, 0, 0.02, dz, 0.06, M.GRANITE, 'YZ')
  }
}
function shopModern(b: MeshBuilder, door: boolean) {
  const W = 3.6, H = 4.8, D = -0.18, g0 = 0.12, g1 = 3.55
  for (const s of [-1, 1]) b.box(s < 0 ? -W / 2 : W / 2 - 0.12, s < 0 ? -W / 2 + 0.12 : W / 2, 0, H, D, 0.02, M.CONCRETE, 'xXZ')
  b.box(-W / 2, W / 2, 3.62, 4.62, D, 0.06, PAINT, 'xXyYZ'); b.box(-W / 2, W / 2, 4.62, H, D, 0.0, M.CONCRETE, 'yYZ')
  b.tint = [1, 0.86, 0.7]; b.box(-W / 2 + 0.14, W / 2 - 0.14, 3.585, 3.605, D + 0.02, D + 0.1, M.GLOW, 'yZ'); b.tint = [1, 1, 1]
  b.box(-W / 2 + 0.12, W / 2 - 0.12, 0, g0, D, D + 0.08, M.BRONZE, 'YZ')
  const x0 = -W / 2 + 0.12, x1 = W / 2 - 0.12
  b.quad([x0, g0, D + 0.02], [x1, g0, D + 0.02], [x1, g1, D + 0.02], [x0, g1, D + 0.02], M.GLASS_SHOP); b.box(x0, x1, g1, 3.62, D, D + 0.07, M.BRONZE, 'yZ')
  if (door) { for (const x of [-0.95, 0, 0.95]) b.box(x - 0.022, x + 0.022, g0, 2.5, D, D + 0.06, M.BRONZE, 'xXZ'); b.box(-0.97, 0.97, 2.46, 2.54, D, D + 0.065, M.BRONZE, 'yYZ'); for (const s of [-1, 1]) b.tube([[s * 0.09, 0.8, D + 0.11], [s * 0.09, 1.7, D + 0.11]], 0.016, 6, M.LEAD) }
  else for (const x of [-0.6, 0.6]) b.box(x - 0.012, x + 0.012, g0, g1, D, D + 0.05, M.BRONZE, 'xXZ')
}

/** Kinds with leaves or cloth: drawn double sided. */
export const TWO_SIDED = new Set<number>([U.GARLAND, U.WREATH, U.MINI_TREE])

/** Build every unit once. `lod` 0 = close, 1 = simplified. */
export function buildKit(lod = 0): Map<number, UnitDef> {
  LOD = lod
  const K = new Map<number, UnitDef>()
  const add = (id: number, w: number, h: number, f: (b: MeshBuilder) => void) => { const b = new MeshBuilder(); f(b); K.set(id, { w, h, mesh: b.build() }) }
  const P = M.PORTLAND
  const regentWin = (seg: boolean) => (b: MeshBuilder) => { const w = 1.42, h = 2.5; sash(b, w, h, { cols: 2, rows: 4, wallM: P, depth: 0.28 }); architrave(b, w, h, P); ped(b, w, h + 0.2, seg, P); b.box(-w / 2 - 0.3, w / 2 + 0.3, -0.75, -0.62, 0, 0.12, P, 'xXYZ'); b.sweep([[0, 0], [0, 0.1], [0.03, 0.14], [0.09, 0.17], [0.13, 0.17], [0.13, 0]], [[-w / 2 - 0.32, -0.13], [w / 2 + 0.32, -0.13]], P); for (const s of [-1, 1]) b.cbox(s * (w / 2 + 0.16) - 0.12, s * (w / 2 + 0.16) + 0.12, -0.62, -0.13, 0, 0.12, P); for (let k = 0; k < 5; k++) baluster(b, -w / 2 + 0.17 + k * 0.27, -0.62, 0.49, 0.06, P, 5) }
  add(U.W_TRI, 1.42, 2.5, regentWin(false)); add(U.W_SEG, 1.42, 2.5, regentWin(true))
  add(U.W_ARCHI, 1.32, 2.15, (b) => { const w = 1.32, h = 2.15; sash(b, w, h, { cols: 2, rows: 4, wallM: P, depth: 0.26 }); architrave(b, w, h, P, 0.9); keystone(b, h - 0.02, h + 0.3, 0.3, 0.14, P); sill(b, w + 0.44, P, 0.16, 0.12); for (const s of [-1, 1]) console_(b, s * (w / 2 + 0.08), -0.36, P, 0.11, 0.22, 0.13) })
  add(U.W_SQUARE, 1.2, 1.35, (b) => { const w = 1.2, h = 1.35; sash(b, w, h, { cols: 2, rows: 2, wallM: P, depth: 0.24 }); architrave(b, w, h, P, 0.7); sill(b, w + 0.3, P, 0.13, 0.1) })
  add(U.W_ARCH, 1.6, 2.75, (b) => {
    const w = 1.6, h = 2.75, r = w / 2, sp = h - r, pts = arcPts(r, sp, 14)
    b.poly([[-w / 2, sp], [-w / 2, h], [w / 2, h], [w / 2, sp], ...pts.slice(1, -1).reverse()], [], 0.002, P); sash(b, w, h, { cols: 2, rows: 4, wallM: P, depth: 0.3, meet: false })
    for (let i = 0; i < pts.length - 1; i++) { const a = pts[i]!, c = pts[i + 1]!; b.quad([c[0], c[1], -0.3], [c[0], c[1], 0], [a[0], a[1], 0], [a[0], a[1], -0.3], P, undefined, [0.45, 0.9, 0.9, 0.45]) }
    b.sweep([[0, 0], [0, 0.05], [0.1, 0.055], [0.11, 0.08], [0.2, 0.09], [0.22, 0.12], [0.26, 0.12], [0.26, 0]], [[-r, 0], ...pts, [r, 0]], P); keystone(b, h - 0.04, h + 0.4, 0.34, 0.16, P); for (const s of [-1, 1]) b.cbox(s * (r + 0.13) - 0.16, s * (r + 0.13) + 0.16, sp - 0.1, sp + 0.04, 0, 0.15, P); sill(b, w + 0.5, P, 0.16, 0.13)
  })
  const brickWin = (w: number, h: number, rows: number) => (b: MeshBuilder) => {
    sash(b, w, h, { cols: 3, rows, wallM: M.STUCCO, depth: 0.12, headM: M.TERRACOTTA }); sill(b, w + 0.16, P, 0.07, 0.085)
    // gauged flat arch: slightly splayed voussoirs
    const n = 11, y0 = h, y1 = h + 0.3; for (let k = 0; k < n; k++) { const a = -1 + (2 * k) / n, c = a + 2 / n, e = 0.004, X = (t: number, y: number) => t * (w / 2 + (y > h ? 0.13 : 0)); b.shade = 0.86 + 0.22 * ((k * 7) % 5) / 5; b.quad([X(a, y0) + e, y0, 0.006], [X(c, y0) - e, y0, 0.006], [X(c, y1) - e, y1, 0.006], [X(a, y1) + e, y1, 0.006], M.TERRACOTTA) } b.shade = 1
  }
  add(U.W_SASH, 1.08, 1.85, brickWin(1.08, 1.85, 4)); add(U.W_SASH_S, 1.02, 1.3, brickWin(1.02, 1.3, 2))
  add(U.W_VICT, 1.2, 2.05, (b) => {
    const w = 1.2, h = 2.05, rise = 0.22, hw = w / 2, R = (hw * hw + rise * rise) / (2 * rise), cy = h - R, a = Math.asin(hw / R), pts = arcPts(R, cy, 10, Math.PI / 2 + a, Math.PI / 2 - a)
    sash(b, w, h, { cols: 2, rows: 2, wallM: P, depth: 0.2 }); b.poly([[-hw, h - rise], [-hw, h], [hw, h], [hw, h - rise], ...pts.slice(1, -1).reverse()], [], 0.004, P)
    b.sweep([[0, 0.004], [0, 0.05], [0.18, 0.055], [0.2, 0.09], [0.25, 0.09], [0.25, 0]], pts, P, { smooth: true }); keystone(b, h - 0.03, h + 0.34, 0.26, 0.12, P); sill(b, w + 0.4, P, 0.13, 0.13)
    for (const s of [-1, 1]) for (let k = 0; k < 5; k++) { const ww = k % 2 ? 0.16 : 0.27, y = k * 0.366; b.cbox(s > 0 ? hw : -hw - ww, s > 0 ? hw + ww : -hw, y, y + 0.355, 0, 0.035, P, 0.008) }
  })
  add(U.W_STUCCO, 1.18, 2.35, (b) => {
    const w = 1.18, h = 2.35, m = M.STUCCO; sash(b, w, h, { cols: 2, rows: 4, wallM: m, depth: 0.18 }); architrave(b, w, h, m, 0.75); for (const s of [-1, 1]) console_(b, s * (w / 2 + 0.17), h + 0.02, m, 0.12, 0.26, 0.2); ledge(b, -w / 2 - 0.34, w / 2 + 0.34, h + 0.28, m, CORN)
    // cast-iron balconette
    b.box(-w / 2 - 0.32, w / 2 + 0.32, -0.14, -0.06, 0, 0.42, m, 'xXyYZ'); const X = w / 2 + 0.28, z = 0.38; for (const y of [0.0, 0.62]) { b.box(-X, X, y - 0.012, y + 0.012, z - 0.012, z + 0.012, M.LEAD, 'xXyYZz'); for (const s of [-1, 1]) b.box(s * X - 0.012, s * X + 0.012, y - 0.012, y + 0.012, 0, z, M.LEAD, 'xXyY') }
    b.tint = [0.12, 0.12, 0.13]; for (let k = 0; k <= 14; k++) { const x = -X + (2 * X * k) / 14; b.box(x - 0.008, x + 0.008, -0.06, 0.62, z - 0.008, z + 0.008, M.LEAD, 'xXZ') } for (let k = 0; k < 7; k++) { const cx = -X + (2 * X * (k + 0.5)) / 7; b.sweep([[-0.007, z], [-0.007, z + 0.01], [0.007, z + 0.01], [0.007, z]], arcPts(0.085, 0.3, 10, Math.PI, -Math.PI, cx), M.LEAD) } b.tint = [1, 1, 1]
  })
  add(U.W_OXFORD, 2.9, 2.75, (b) => {
    const w = 2.9, h = 2.75, m = M.BRONZE; const D = -0.3; b.quad([-w / 2, 0, 0], [-w / 2, 0, D], [-w / 2, h, D], [-w / 2, h, 0], P, undefined, [1, 0.5, 0.5, 1]); b.quad([w / 2, 0, D], [w / 2, 0, 0], [w / 2, h, 0], [w / 2, h, D], P, undefined, [0.5, 1, 1, 0.5]); b.quad([-w / 2, h, D], [w / 2, h, D], [w / 2, h, 0], [-w / 2, h, 0], P, undefined, [0.4, 0.4, 0.8, 0.8])
    architrave(b, w, h, P, 0.8); for (const x of [-w / 2 + 0.05, -w / 6, w / 6, w / 2 - 0.05]) b.cbox(x - 0.05, x + 0.05, 0, h, D, D + 0.12, m, 0.01); for (const y of [0.06, 0.62, 2.1, h - 0.05]) b.box(-w / 2, w / 2, y - 0.04, y + 0.04, D, D + 0.09, m, 'yYZ')
    b.box(-w / 2, w / 2, 0.1, 0.58, D, D + 0.03, m, 'Z'); for (let k = 0; k < 3; k++) { const c = -w / 3 + (k * w) / 3; b.sweep([[0, D + 0.03], [0, D + 0.05], [0.03, D + 0.05], [0.03, D + 0.03]], [[c - 0.36, 0.17], [c - 0.36, 0.51], [c + 0.36, 0.51], [c + 0.36, 0.17]], m, { closed: true }) }
    b.quad([-w / 2, 0.62, D + 0.02], [w / 2, 0.62, D + 0.02], [w / 2, h, D + 0.02], [-w / 2, h, D + 0.02], M.GLASS_ROOM, [[0, 0], [2, 0], [2, 1], [0, 1]]); sill(b, w + 0.4, P, 0.16, 0.12)
  })
  add(U.W_MODERN, 2.7, 2.05, (b) => { const w = 2.7, h = 2.05, D = -0.14; b.tint = [0.35, 0.35, 0.37]; sashless(b, w, h, D); b.tint = [1, 1, 1]; b.box(-w / 2 - 0.02, w / 2 + 0.02, -0.06, 0, 0, 0.05, M.LEAD, 'xXyYZ') })
  function sashless(b: MeshBuilder, w: number, h: number, D: number) {
    const m = M.LEAD; b.quad([-w / 2, 0, 0], [-w / 2, 0, D], [-w / 2, h, D], [-w / 2, h, 0], m); b.quad([w / 2, 0, D], [w / 2, 0, 0], [w / 2, h, 0], [w / 2, h, D], m); b.quad([-w / 2, h, D], [w / 2, h, D], [w / 2, h, 0], [-w / 2, h, 0], m, undefined, [0.5, 0.5, 0.8, 0.8])
    for (const x of [-w / 2 + 0.03, -w / 6, w / 6, w / 2 - 0.03]) b.box(x - 0.03, x + 0.03, 0, h, D, D + 0.05, m, 'xXZ'); for (const y of [0.03, h * 0.28, h - 0.03]) b.box(-w / 2, w / 2, y - 0.03, y + 0.03, D, D + 0.045, m, 'yYZ')
    b.quad([-w / 2, 0, D + 0.01], [w / 2, 0, D + 0.01], [w / 2, h, D + 0.01], [-w / 2, h, D + 0.01], M.GLASS_ROOM, [[0, 0], [2, 0], [2, 1], [0, 1]])
  }
  add(U.W_WAREHOUSE, 1.5, 2.15, (b) => {
    const w = 1.5, h = 2.15, rise = 0.24, hw = w / 2, R = (hw * hw + rise * rise) / (2 * rise), cy = h - R, a = Math.asin(hw / R), pts = arcPts(R, cy, 10, Math.PI / 2 + a, Math.PI / 2 - a); b.tint = [0.16, 0.2, 0.22]; sash(b, w, h, { cols: 5, rows: 6, wallM: M.STOCK, depth: 0.24, meet: false }); b.tint = [1, 1, 1]
    b.poly([[-hw, h - rise], [-hw, h], [hw, h], [hw, h - rise], ...pts.slice(1, -1).reverse()], [], 0.004, M.STOCK); b.sweep([[0, 0.004], [0, 0.03], [0.24, 0.03], [0.24, 0]], pts, M.RED, { smooth: true }); sill(b, w + 0.2, P, 0.09, 0.12)
  })
  add(U.DORMER, 1.3, 1.6, (b) => {
    const w = 1.12, h = 1.45, W = 1.5, d = -1.7; b.tint = [0.95, 0.95, 0.94]; sash(b, w, h, { cols: 3, rows: 4, wallM: M.PAINT, depth: 0.08 }); b.box(-W / 2, -w / 2, -0.1, h + 0.12, d, 0.02, M.PAINT, 'Z'); b.box(w / 2, W / 2, -0.1, h + 0.12, d, 0.02, M.PAINT, 'Z'); b.box(-w / 2, w / 2, h, h + 0.12, d, 0.02, M.PAINT, 'Z'); b.box(-w / 2, w / 2, -0.1, 0, d, 0.05, M.PAINT, 'YZ')
    b.tint = [1, 1, 1]; b.box(-W / 2, W / 2, -0.1, h + 0.12, d, 0.02, M.LEAD, 'xX'); const y = h + 0.12, r = 0.42; b.poly([[-W / 2 - 0.1, y], [0, y + r], [W / 2 + 0.1, y]], [], 0.05, M.PAINT, { ao: 0.85 }); b.sweep([[-0.08, 0.05], [-0.06, 0.12], [0, 0.15], [0.03, 0.15], [0.03, 0]], [[-W / 2 - 0.12, y - 0.01], [0, y + r], [W / 2 + 0.12, y - 0.01]], M.PAINT); ledge(b, -W / 2 - 0.12, W / 2 + 0.12, y - 0.08, M.PAINT, [[0, 0.02], [0.02, 0.08], [0.06, 0.12], [0.09, 0.12], [0.09, 0]])
    b.quad([0, y + r + 0.03, 0.15], [W / 2 + 0.14, y + 0.01, 0.15], [W / 2 + 0.14, y + 0.01, d], [0, y + r + 0.03, d], M.LEAD); b.quad([-W / 2 - 0.14, y + 0.01, 0.15], [0, y + r + 0.03, 0.15], [0, y + r + 0.03, d], [-W / 2 - 0.14, y + 0.01, d], M.LEAD)
  })
  add(U.CURTAIN, 3.2, 3.7, (b) => {
    const w = 3.2, h = 3.7; b.quad([-w / 2, 0.75, 0], [w / 2, 0.75, 0], [w / 2, h, 0], [-w / 2, h, 0], M.GLASS_CURTAIN, [[0, 0.2], [2, 0.2], [2, 1], [0, 1]]); b.quad([-w / 2, 0, 0], [w / 2, 0, 0], [w / 2, 0.75, 0], [-w / 2, 0.75, 0], M.GLASS_DARK)
    b.tint = [0.45, 0.46, 0.5]; for (const x of [-w / 2, 0]) b.box(x - 0.03, x + 0.03, 0, h, 0, 0.14, M.LEAD, 'xXZ'); for (const y of [0, 0.75]) b.box(-w / 2, w / 2, y - 0.03, y + 0.03, 0, 0.07, M.LEAD, 'yYZ')
  })
  add(U.SHOP_STONE, 3.7, 5.7, (b) => shopStone(b, false, false)); add(U.SHOP_STONE_D, 3.7, 5.7, (b) => shopStone(b, false, true)); add(U.SHOP_ARCH, 3.7, 5.7, (b) => shopStone(b, true, false)); add(U.SHOP_ARCH_D, 3.7, 5.7, (b) => shopStone(b, true, true))
  add(U.SHOP_TIMBER, 2.7, 3.9, (b) => shopTimber(b, false)); add(U.SHOP_TIMBER_D, 2.7, 3.9, (b) => shopTimber(b, true)); add(U.SHOP_MODERN, 3.6, 4.8, (b) => shopModern(b, false)); add(U.SHOP_MODERN_D, 3.6, 4.8, (b) => shopModern(b, true))
  add(U.DOOR_GEORGIAN, 1.5, 3.1, (b) => {
    const w = 1.06, h = 2.25, D = -0.22; const pts = arcPts(w / 2, h + 0.06, 10); b.quad([-w / 2, 0, 0], [-w / 2, 0, D], [-w / 2, h + 0.06, D], [-w / 2, h + 0.06, 0], M.STUCCO, undefined, [1, 0.5, 0.5, 1]); b.quad([w / 2, 0, D], [w / 2, 0, 0], [w / 2, h + 0.06, 0], [w / 2, h + 0.06, D], M.STUCCO, undefined, [0.5, 1, 1, 0.5]); for (let i = 0; i < pts.length - 1; i++) { const a = pts[i]!, c = pts[i + 1]!; b.quad([c[0], c[1], D], [c[0], c[1], 0], [a[0], a[1], 0], [a[0], a[1], D], M.STUCCO, undefined, [0.5, 0.9, 0.9, 0.5]) }
    b.poly([[-0.75, 0], [-w / 2, 0], ...pts, [w / 2, 0], [0.75, 0], [0.75, 3.1], [-0.75, 3.1]], [], 0.004, M.STUCCO); b.sweep([[0, 0], [0, 0.05], [0.09, 0.06], [0.11, 0.1], [0.16, 0.1], [0.16, 0]], [[-w / 2, 0], ...pts, [w / 2, 0]], M.STUCCO)
    b.box(-w / 2, w / 2, 0.02, h, D - 0.05, D, PAINT, 'Z'); for (const [x, y, pw, ph] of [[-0.24, 0.22, 0.34, 0.62], [0.24, 0.22, 0.34, 0.62], [-0.24, 0.98, 0.34, 0.72], [0.24, 0.98, 0.34, 0.72], [-0.24, 1.8, 0.34, 0.3], [0.24, 1.8, 0.34, 0.3]] as const) b.sweep([[0, D + 0.002], [-0.02, D - 0.014], [-0.05, D + 0.008]], [[x - pw / 2, y], [x - pw / 2, y + ph], [x + pw / 2, y + ph], [x + pw / 2, y]], PAINT, { closed: true })
    b.box(-w / 2, w / 2, h, h + 0.08, D - 0.02, D + 0.04, M.PAINT, 'yYZ'); b.poly([...pts], [], D - 0.01, M.GLASS_ROOM); for (const a of [0.2, 0.4, 0.6, 0.8]) { const c = Math.cos(a * Math.PI), s = Math.sin(a * Math.PI), t = 0.01, r = w / 2; b.quad([s * t, h + 0.06 - c * t, D + 0.01], [c * r + s * t, h + 0.06 + s * r - c * t, D + 0.01], [c * r - s * t, h + 0.06 + s * r + c * t, D + 0.01], [-s * t, h + 0.06 + c * t, D + 0.01], M.PAINT) }
    b.sphere(0, 1.12, D + 0.04, 0.035, M.GOLD, 8, 6); b.sweep([[-0.008, D + 0.03], [-0.008, D + 0.05], [0.012, D + 0.05], [0.012, D + 0.03]], arcPts(0.055, 1.55, 10, Math.PI, -Math.PI), M.GOLD); b.box(-0.13, 0.13, 0.86, 0.9, D, D + 0.012, M.GOLD, 'yYZ'); b.box(-0.85, 0.85, 0, 0.16, 0, 0.36, P, 'xXYZ'); b.box(-0.85, 0.85, 0, 0.02, D, 0, P, 'Y')
  })
  add(U.G_WIN, 1.2, 2.2, (b) => { sash(b, 1.2, 2.2, { cols: 3, rows: 4, wallM: P, depth: 0.16 }); architrave(b, 1.2, 2.2, P, 0.6); sill(b, 1.5, P, 0.1, 0.1) })
  add(U.REAR_DOOR, 1.2, 2.3, (b) => { b.quad([-0.6, 0, 0], [-0.6, 0, -0.1], [-0.6, 2.3, -0.1], [-0.6, 2.3, 0], M.CONCRETE); b.quad([0.6, 0, -0.1], [0.6, 0, 0], [0.6, 2.3, 0], [0.6, 2.3, -0.1], M.CONCRETE); b.quad([-0.6, 2.3, -0.1], [0.6, 2.3, -0.1], [0.6, 2.3, 0], [-0.6, 2.3, 0], M.CONCRETE); b.quad([-0.6, 0, -0.1], [0.6, 0, -0.1], [0.6, 2.3, -0.1], [-0.6, 2.3, -0.1], PAINT); b.box(-0.004, 0.004, 0, 2.3, -0.1, -0.095, M.GLASS_DARK, 'Z') })
  add(U.RAILING, 2.5, 1.1, (b) => { b.tint = [0.1, 0.1, 0.11]; b.box(-1.25, 1.25, 0.98, 1.02, -0.02, 0.02, M.LEAD, 'xXyYZz'); b.box(-1.25, 1.25, 0.12, 0.15, -0.012, 0.012, M.LEAD, 'yYZz'); for (let k = 0; k < 20; k++) { const x = -1.19 + k * 0.125; b.box(x - 0.01, x + 0.01, 0, 1.08, -0.01, 0.01, M.LEAD, 'xXZz'); b.lathe([[0.011, 1.06], [0.026, 1.1], [0, 1.19]], 4, x, 0, M.LEAD) } b.tint = [1, 1, 1] })
  const capital = (b: MeshBuilder, r: number, y: number, seg: number, z: number) => {
    b.lathe([[r * 0.92, 0], [r * 1.02, 0.03], [r * 0.9, 0.06], [r * 0.95, 0.1], [r * 1.05, 0.34], [r * 1.25, 0.52], [r * 1.36, 0.6]], seg, 0, z, P, { y, arc: Math.PI * 1.1 })
    for (let t = 0; t < 2; t++) for (let k = 0; k < 7; k++) { const a = -1.5 + (k + (t ? 0.5 : 0)) * 0.5, s = Math.sin(a), c = Math.cos(a), y0 = y + 0.08 + t * 0.17, R0 = r * 1.0, R1 = r * (1.14 + t * 0.08), R2 = r * (1.4 + t * 0.06), w = 0.075; const p = (R: number, yy: number, o: number): [number, number, number] => [s * R + c * o, yy, z + c * R - s * o]; b.quad(p(R0, y0, -w), p(R0, y0, w), p(R1, y0 + 0.2, w * 0.85), p(R1, y0 + 0.2, -w * 0.85), P, undefined, [0.6, 0.6, 1, 1]); b.quad(p(R1, y0 + 0.2, -w * 0.85), p(R1, y0 + 0.2, w * 0.85), p(R2, y0 + 0.24, w * 0.4), p(R2, y0 + 0.24, -w * 0.4), P); b.quad(p(R1, y0 + 0.2, w * 0.85), p(R1, y0 + 0.2, -w * 0.85), p(R2, y0 + 0.24, -w * 0.4), p(R2, y0 + 0.24, w * 0.4), P, undefined, [0.5, 0.5, 0.6, 0.6]) }
    b.cbox(-r * 1.45, r * 1.45, y + 0.6, y + 0.72, 0, z + r * 1.45, P, 0.02)
  }
  add(U.COLUMN, 0.95, 10, (b) => {
    const r = 0.36, z = 0.2, seg = 20; b.cbox(-0.5, 0.5, 0, 0.3, 0, z + 0.5, P, 0.02); b.lathe([[0.47, 0], [0.49, 0.06], [0.47, 0.13], [0.41, 0.15], [0.4, 0.19], [0.44, 0.23], [0.43, 0.28], [0.37, 0.31]], seg, 0, z, P, { y: 0.3, arc: Math.PI * 1.15 })
    const y0 = 0.61, y1 = 9.28, n = LOD ? 7 : 24, pr: P2[] = [0, 0.33, 0.66, 1].map((t) => [r * (1 - 0.15 * Math.pow(t, 1.7)), y0 + (y1 - y0) * t] as P2)
    for (let k = 0; k < pr.length - 1; k++) for (let i = 0; i < n * 2; i++) { const A = (j: number) => -Math.PI * 0.575 + (Math.PI * 1.15 * j) / (n * 2), a = A(i), c = A(i + 1), ra = !LOD && i % 2 ? 0.93 : 1, rc = LOD || i % 2 ? 1 : 0.93; const [R0, Y0] = pr[k]!, [R1, Y1] = pr[k + 1]!; b.quad([Math.sin(a) * R0 * ra, Y0, z + Math.cos(a) * R0 * ra], [Math.sin(c) * R0 * rc, Y0, z + Math.cos(c) * R0 * rc], [Math.sin(c) * R1 * rc, Y1, z + Math.cos(c) * R1 * rc], [Math.sin(a) * R1 * ra, Y1, z + Math.cos(a) * R1 * ra], P) }
    capital(b, r * 0.85, y1, 12, z)
  })
  add(U.PILASTER, 0.8, 10, (b) => {
    const w = 0.34, z = 0.13; b.cbox(-w - 0.07, w + 0.07, 0, 0.3, 0, z + 0.08, P, 0.015); b.cbox(-w - 0.04, w + 0.04, 0.3, 0.42, 0, z + 0.05, P, 0.03); b.box(-w, w, 0.42, 9.3, 0, z, P, 'xX'); for (let k = 0; k < 7; k++) { const p = (2 * w) / 7, x = -w + k * p; b.quad([x, 0.5, z], [x + p * 0.3, 0.5, z], [x + p * 0.3, 9.25, z], [x, 9.25, z], P); b.quad([x + p * 0.3, 0.5, z], [x + p * 0.65, 0.5, z - 0.03], [x + p * 0.65, 9.25, z - 0.03], [x + p * 0.3, 9.25, z], P, undefined, [0.8, 0.6, 0.6, 0.8]); b.quad([x + p * 0.65, 0.5, z - 0.03], [x + p, 0.5, z], [x + p, 9.25, z], [x + p * 0.65, 9.25, z - 0.03], P, undefined, [0.6, 0.8, 0.8, 0.6]) }
    b.box(-w, w, 9.25, 9.95, 0, z, P, 'xXZ'); for (const s of [-1, 1]) { b.sweep([[-0.05, z], [-0.05, z + 0.07], [0.02, z + 0.07], [0.02, z]], arcPts(0.11, 9.62, 12, Math.PI, -Math.PI, s * (w - 0.03)), P, { smooth: true }); b.sphere(s * (w - 0.03), 9.62, z + 0.03, 0.045, P, 6, 4) } b.box(-w * 0.7, w * 0.7, 9.6, 9.72, z, z + 0.06, P, 'yYZ'); b.cbox(-w - 0.09, w + 0.09, 9.8, 9.98, 0, z + 0.11, P, 0.02)
  })
  add(U.BALUSTRADE, 3.7, 1.0, (b) => balRun(b, 3.7, 1.0, P, { ped: 0.26, n: 11, z: -0.02 }))
  add(U.CHIMNEY, 1.7, 2.6, (b) => { b.box(-0.85, 0.85, -3, 2.0, -0.3, 0.3, M.STOCK, 'xXzZ'); b.box(-0.92, 0.92, 2.0, 2.16, -0.37, 0.37, M.STOCK, 'xXyYzZ'); b.box(-0.88, 0.88, 2.16, 2.26, -0.33, 0.33, P, 'xXYzZ'); for (let k = 0; k < 4; k++) b.lathe([[0.13, 0], [0.12, 0.1], [0.1, 0.55], [0.13, 0.6], [0.13, 0.68], [0.09, 0.68]], 8, -0.6 + k * 0.4, 0, M.TERRACOTTA, { y: 2.26 }) })
  add(U.MODILLIONS, 3.7, 0.24, (b) => { const n = 9; for (let k = 0; k < n; k++) { const x = -1.85 + (3.7 * (k + 0.5)) / n; b.box(x - 0.085, x + 0.085, 0.04, 0.22, 0, 0.36, P, 'xXyZ', 0.92); b.box(x - 0.07, x + 0.07, 0, 0.04, 0, 0.22, P, 'xXyZ', 0.8) } })
  add(U.URN, 0.6, 1.2, (b) => { b.lathe([[0.2, 0], [0.2, 0.08], [0.08, 0.14], [0.07, 0.26], [0.2, 0.36], [0.3, 0.58], [0.3, 0.72], [0.2, 0.82], [0.24, 0.88], [0.24, 0.92], [0.1, 1.0], [0.05, 1.1], [0.07, 1.16], [0, 1.24]], 12, 0, 0, P) })
  add(U.AWNING, 2.7, 1, (b) => { const y0 = 0, y1 = 0.75, d = 1.05, n = 9; for (let k = 0; k < n; k++) { const x0 = -1.3 + (2.6 * k) / n, x1 = x0 + 2.6 / n, m = k % 2 ? M.FABRIC : M.FABRIC + TINT; b.quad([x0, y0, d], [x1, y0, d], [x1, y1, 0.05], [x0, y1, 0.05], m); b.quad([x1, y0 - 0.01, d], [x0, y0 - 0.01, d], [x0, y1 - 0.01, 0.05], [x1, y1 - 0.01, 0.05], m, undefined, [0.6, 0.6, 0.6, 0.6]); b.quad([x0, y0 - 0.2, d + 0.005], [x1, y0 - 0.2, d + 0.005], [x1, y0, d], [x0, y0, d], m) } for (const s of [-1, 1]) b.tube([[s * 1.28, 0.05, 0.05], [s * 1.28, y0, d]], 0.014, 5, M.LEAD) })
  add(U.HANGING, 0.9, 0.9, (b) => { b.tint = [0.1, 0.1, 0.1]; b.tube([[0, 0.72, 0], [0, 0.72, 0.95]], 0.016, 5, M.LEAD); b.tube(Array.from({ length: 9 }, (_, i) => { const a = (i / 8) * Math.PI * 0.5; return [0, 0.25 + Math.sin(a) * 0.45, 0.02 + (1 - Math.cos(a)) * 0.55] as [number, number, number] }), 0.011, 4, M.LEAD); b.tint = [1, 1, 1]; b.box(-0.025, 0.025, 0.02, 0.64, 0.25, 0.88, PAINT, 'xXyYzZ'); for (const s of [-1, 1]) { b.tint = [1, 0.8, 0.4]; b.quad(s > 0 ? [0.028, 0.08, 0.82] : [-0.028, 0.08, 0.31], s > 0 ? [0.028, 0.08, 0.31] : [-0.028, 0.08, 0.82], s > 0 ? [0.028, 0.58, 0.31] : [-0.028, 0.58, 0.82], s > 0 ? [0.028, 0.58, 0.82] : [-0.028, 0.58, 0.31], M.SIGN) } b.tint = [1, 1, 1] })
  add(U.LANTERN, 0.3, 0.6, (b) => { b.tint = [0.08, 0.08, 0.08]; b.tube([[0, 0.52, 0], [0, 0.62, 0.12], [0, 0.56, 0.26]], 0.012, 5, M.LEAD); b.lathe([[0.1, 0], [0.13, 0.02]], 6, 0, 0.26, M.LEAD); b.lathe([[0.15, 0.36], [0.03, 0.52], [0, 0.56]], 6, 0, 0.26, M.LEAD); b.lathe([[0, 0.54], [0.03, 0.5], [0.145, 0.361]], 6, 0, 0.26, M.LEAD); for (let k = 0; k < 6; k++) { const a = (k / 6) * 6.283; b.tube([[Math.sin(a) * 0.11, 0.02, 0.26 + Math.cos(a) * 0.11], [Math.sin(a) * 0.14, 0.36, 0.26 + Math.cos(a) * 0.14]], 0.007, 3, M.LEAD) } b.tint = [1, 0.74, 0.42]; b.lathe([[0.02, 0.06], [0.05, 0.12], [0.05, 0.2], [0.015, 0.28], [0, 0.3]], 6, 0, 0.26, M.GLOW); b.tint = [1, 1, 1] })
  add(U.DRAIN, 0.2, 10, (b) => { b.tint = [0.09, 0.09, 0.1]; b.lathe([[0.045, 0], [0.045, 10]], 6, 0, 0.07, M.LEAD); for (const y of [1, 3, 5, 7, 9]) b.lathe([[0.058, 0], [0.058, 0.1]], 6, 0, 0.07, M.LEAD, { y }); b.box(-0.14, 0.14, 9.75, 10, 0, 0.2, M.LEAD, 'xXyZ'); b.tint = [1, 1, 1] })
  add(U.SIGN, 4, 0.75, (b) => { b.tint = [1, 0.86, 0.6]; b.quad([-2, 0, 0], [2, 0, 0], [2, 0.75, 0], [-2, 0.75, 0], M.SIGN); b.tint = [1, 1, 1] })
  add(U.QUOIN, 0.5, 0.8, (b) => { b.cbox(0, 0.48, 0.01, 0.39, 0, 0.03, P, 0.012); b.cbox(0, 0.3, 0.41, 0.79, 0, 0.03, P, 0.012) })
  add(U.GARLAND, 3.7, 0.6, (b) => { const pts = Array.from({ length: 40 }, (_, i) => { const t = i / 39, x = -1.85 + 3.7 * t, u = t * 2 - Math.floor(t * 2 - 1e-6), y = -0.34 * (1 - Math.pow(2 * u - 1, 2)); return { p: [x, y, 0.16] as [number, number, number], r: 0.13 } }); foliage(b, pts, 330, 11, 46, 12, true) })
  add(U.WREATH, 0.9, 0.9, (b) => { const pts = Array.from({ length: 28 }, (_, i) => { const a = (i / 28) * 6.283; return { p: [Math.cos(a) * 0.34, Math.sin(a) * 0.34, 0.1] as [number, number, number], r: 0.11 } }); foliage(b, pts, 230, 12, 26, 9, true); b.tint = [0.75, 0.06, 0.07]; for (const s of [-1, 1]) { b.quad([0, -0.36, 0.24], [s * 0.2, -0.26, 0.26], [s * 0.2, -0.44, 0.26], [0, -0.38, 0.24], M.FABRIC); b.quad([0, -0.38, 0.24], [s * 0.2, -0.44, 0.26], [s * 0.2, -0.26, 0.26], [0, -0.36, 0.24], M.FABRIC); b.quad([0, -0.37, 0.24], [s * 0.05, -0.38, 0.24], [s * 0.14, -0.72, 0.22], [s * 0.06, -0.72, 0.22], M.FABRIC); b.quad([s * 0.05, -0.38, 0.24], [0, -0.37, 0.24], [s * 0.06, -0.72, 0.22], [s * 0.14, -0.72, 0.22], M.FABRIC) } b.sphere(0, -0.37, 0.25, 0.035, M.FABRIC, 6, 4); b.tint = [1, 1, 1] })
  add(U.MINI_TREE, 0.9, 2.2, (b) => { b.box(-0.22, 0.22, 0, 0.42, -0.22, 0.22, PAINT, 'xXYzZ'); b.tube([[0, 0.4, 0], [0, 0.7, 0]], 0.03, 5, M.WOOD); const pts = Array.from({ length: 60 }, (_, i) => { const t = Math.pow(i / 59, 0.8), y = 0.62 + t * 1.5; return { p: [0, y, 0] as [number, number, number], r: 0.4 * (1 - t) + 0.03 } }); foliage(b, pts, 620, 13, 70, 0); b.tint = [1, 0.8, 0.45]; b.bulb(0, 2.24, 0, 0.045, M.GLOW); b.tint = [1, 1, 1] })
  add(U.FLAG, 1.6, 2.4, (b) => { b.tint = [0.9, 0.9, 0.9]; b.tube([[0, 0, 0], [0, 1.5, 2.2]], 0.03, 6, M.PAINT); b.tint = [1.2, 0.8, 0.3]; b.sphere(0, 1.53, 2.25, 0.06, M.GOLD, 8, 6); b.tint = [1, 1, 1] })
  return K
}
