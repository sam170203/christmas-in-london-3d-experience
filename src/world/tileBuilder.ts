/** Turns facade plans into render data. Runs in the city worker (and in tests). No DOM. */
import { MeshBuilder, type MeshArrays } from './meshBuilder'
import { FRONT, M, PARTY, PAVE_Y, REAR, SIDE, U, planBuilding, runPoint, windowLit, type Plan, type Run, type Shop } from './layout'
import { hash3, mulberry } from './random'
import { SHOP_KINDS } from '../config/shops'
import type { Building } from './city'
import { ShapeUtils, Vector2 } from 'three'

export interface Chord { x: number; z: number; tx: number; tz: number; nx: number; nz: number; w: number }
/** 15 floats per unit: x,y,z,cos, sx,sy,sz,sin, data[4], tint[3] */
export interface UnitBatch { kind: number; count: number; data: Float32Array }
export const UNIT_STRIDE = 15
/** bulbs: x,y,z, r,g,b, size, phase */
export interface NearTile { statics: MeshArrays; units: UnitBatch[]; bulbs: Float32Array }

export function chords(r: Run): Chord[] {
  const out: Chord[] = []
  const push = (x0: number, z0: number, x1: number, z1: number) => { const dx = x1 - x0, dz = z1 - z0, w = Math.hypot(dx, dz) || 1e-4; out.push({ x: x0, z: z0, tx: dx / w, tz: dz / w, nx: -dz / w, nz: dx / w, w }) }
  if (!r.bays) { for (let k = 0; k < r.cum.length - 1; k++) push(r.pts[k * 2]!, r.pts[k * 2 + 1]!, r.pts[k * 2 + 2]!, r.pts[k * 2 + 3]!); return out }
  let p = runPoint(r, 0)
  for (let k = 1; k <= r.bays; k++) { const q = runPoint(r, Math.min(r.L, r.bw * k)); push(p.x, p.z, q.x, q.z); p = q }
  return out
}
type P2 = [number, number]
interface Path { p: P2[]; closed: boolean }
/** consecutive street-facing chords joined into paths for cornices, plinths and mansards */
function exposedPaths(plan: Plan, cs: Chord[][], ok: (t: number) => boolean): Path[] {
  const R = plan.runs, n = R.length
  if (!n) return []
  if (R.every((r) => ok(r.type))) return [{ p: cs.flatMap((c) => c.map((q) => [q.x, q.z] as P2)), closed: true }]
  const out: Path[] = []
  let start = R.findIndex((r, i) => ok(r.type) && !ok(R[(i - 1 + n) % n]!.type))
  if (start < 0) return out
  for (let k = 0; k < n; ) {
    const i = (start + k) % n
    if (!ok(R[i]!.type)) { k++; continue }
    const p: P2[] = []; let last: Chord | undefined
    while (k < n && ok(R[(start + k) % n]!.type)) { for (const q of cs[(start + k) % n]!) { p.push([q.x, q.z]); last = q } k++ }
    if (last) p.push([last.x + last.tx * last.w, last.z + last.tz * last.w])
    out.push({ p, closed: false })
  }
  return out
}
/** moulding around the building: profile = [up, out] from bottom to top */
function sweepH(b: MeshBuilder, path: Path, y: number, pr: P2[], m: number, ao = 1) {
  const p = path.p, n = p.length, segs = path.closed ? n : n - 1
  const nor = (i: number): P2 => { const a = p[((i % n) + n) % n]!, c = p[(i + 1) % n]!, dx = c[0] - a[0], dz = c[1] - a[1], l = Math.hypot(dx, dz) || 1; return [-dz / l, dx / l] }
  const mit = p.map((_, i): P2 => { const a = path.closed || i > 0 ? nor(i - 1) : nor(i), c = path.closed || i < n - 1 ? nor(i) : a, k = 1 + a[0] * c[0] + a[1] * c[1]; return k < 0.35 ? [(a[0] + c[0]) * 1.4, (a[1] + c[1]) * 1.4] : [(a[0] + c[0]) / k, (a[1] + c[1]) / k] })
  for (let i = 0; i < segs; i++) {
    const j = (i + 1) % n, A = p[i]!, B = p[j]!, N = nor(i), len = Math.hypot(B[0] - A[0], B[1] - A[1])
    if (len < 0.02) continue
    for (let k = 0; k < pr.length - 1; k++) {
      const [u0, o0] = pr[k]!, [u1, o1] = pr[k + 1]!, P = (C: P2, mm: P2, u: number, o: number): [number, number, number] => [C[0] + mm[0] * o, y + u, C[1] + mm[1] * o]
      let ny = -(o1 - o0), nh = u1 - u0; const l = Math.hypot(ny, nh) || 1; ny /= l; nh /= l
      const v = b.count, nn: [number, number, number] = [N[0] * nh, ny, N[1] * nh], a = ao * (ny < -0.5 ? 0.6 : 1)
      b.vert(P(A, mit[i]!, u0, o0), nn, [0, 0], m, a); b.vert(P(B, mit[j]!, u0, o0), nn, [len, 0], m, a); b.vert(P(B, mit[j]!, u1, o1), nn, [len, 1], m, a); b.vert(P(A, mit[i]!, u1, o1), nn, [0, 1], m, a)
      b.i.push(v, v + 1, v + 2, v, v + 2, v + 3)
    }
  }
  if (!path.closed) for (const e of [0, n - 1]) { // end caps
    const C = p[e]!, mm = mit[e]!, d: P2 = e ? [-nor(n - 2)[1], nor(n - 2)[0]] : [nor(0)[1], -nor(0)[0]]
    const base = b.count; for (const [u, o] of pr) b.vert([C[0] + mm[0] * o, y + u, C[1] + mm[1] * o], [d[0], 0, d[1]], [0, 0], m, 0.8)
    for (let k = 1; k < pr.length - 1; k++) b.i.push(base, base + k, base + k + 1, base, base + k + 1, base + k)
  }
}
const PR = {
  plinth: [[0, 0], [0, 0.07], [0.45, 0.07], [0.52, 0]] as P2[],
  band: [[0, 0], [0.02, 0.07], [0.08, 0.09], [0.12, 0.17], [0.3, 0.19], [0.34, 0.24], [0.4, 0.24], [0.46, 0]] as P2[],
  string: [[0, 0], [0.01, 0.06], [0.05, 0.09], [0.16, 0.1], [0.2, 0]] as P2[],
  cornice: [[0, 0], [0.02, 0.07], [0.16, 0.09], [0.2, 0.15], [0.44, 0.17], [0.46, 0.5], [0.6, 0.52], [0.66, 0.6], [0.76, 0.63], [0.8, 0.63], [0.86, 0]] as P2[],
  small: [[0, 0], [0.02, 0.05], [0.1, 0.07], [0.14, 0.17], [0.24, 0.19], [0.27, 0.23], [0.31, 0]] as P2[],
  coping: [[0, 0], [0.01, 0.06], [0.09, 0.07], [0.12, 0]] as P2[],
}

class Units {
  m = new Map<number, number[]>()
  add(kind: number, c: Chord, s: number, y: number, z: number, sx: number, sy: number, sz: number, d: [number, number, number, number], t: [number, number, number] = [1, 1, 1]) {
    let e = this.m.get(kind); if (!e) this.m.set(kind, (e = []))
    // local X = tangent (cos,0,sin), Y = up, Z = outward normal (-sin,0,cos)
    e.push(c.x + c.tx * s + c.nx * z, y + PAVE_Y, c.z + c.tz * s + c.nz * z, c.tx, sx, sy, sz, c.tz, ...d, ...t)
  }
  build(): UnitBatch[] { return [...this.m].map(([kind, e]) => ({ kind, count: e.length / UNIT_STRIDE, data: new Float32Array(e) })) }
}
const DEF = { [U.SHOP_STONE]: [3.7, 5.7], [U.SHOP_ARCH]: [3.7, 5.7], [U.SHOP_TIMBER]: [2.7, 3.9], [U.SHOP_MODERN]: [3.6, 4.8] } as Record<number, [number, number]>
const NOM: Record<number, [number, number]> = { [U.W_TRI]: [1.42, 2.5], [U.W_SEG]: [1.42, 2.5], [U.W_ARCHI]: [1.32, 2.15], [U.W_SQUARE]: [1.2, 1.35], [U.W_ARCH]: [1.6, 2.75], [U.W_SASH]: [1.08, 1.85], [U.W_SASH_S]: [1.02, 1.3], [U.W_VICT]: [1.2, 2.05], [U.W_OXFORD]: [2.9, 2.75], [U.W_MODERN]: [2.7, 2.05], [U.W_WAREHOUSE]: [1.5, 2.15], [U.W_STUCCO]: [1.18, 2.35], [U.CURTAIN]: [3.2, 3.7], [U.G_WIN]: [1.2, 2.2] }

export function emitNear(plan: Plan, b: MeshBuilder, un: Units, bulbs: number[]) {
  const { b: bl, runs, rows, ground, top, parapet, tone } = plan, Y = PAVE_Y, H = top + parapet
  const cs = runs.map(chords), hue = plan.hue.map((v) => v * tone) as [number, number, number], rear: [number, number, number] = [0.62 * tone, 0.6 * tone, 0.58 * tone]
  const rnd = mulberry(bl.seed + 991), masonry = plan.style !== 'glass' && plan.style !== 'modern', rich = plan.style === 'regent' || plan.style === 'portland' || plan.style === 'dept'
  const wall = (c: Chord, s0: number, s1: number, y0: number, y1: number, m: number, a0 = 1, a1 = 1, z = 0) => {
    if (s1 - s0 < 0.003 || y1 - y0 < 0.003) return
    const p = (s: number, y: number): [number, number, number] => [c.x + c.tx * s + c.nx * z, y + Y, c.z + c.tz * s + c.nz * z]
    b.quad(p(s0, y0), p(s1, y0), p(s1, y1), p(s0, y1), m, [[s0, y0], [s1, y0], [s1, y1], [s0, y1]], [a0, a0, a1, a1])
  }
  /** wall cell with one opening */
  const holed = (c: Chord, x0: number, x1: number, y0: number, y1: number, ox: number, ow: number, oy: number, oh: number, m: number) => {
    const l = Math.max(x0, ox - ow / 2), r = Math.min(x1, ox + ow / 2); wall(c, x0, l, y0, y1, m); wall(c, r, x1, y0, y1, m); wall(c, l, r, y0, oy, m); wall(c, l, r, oy + oh, y1, m)
  }
  runs.forEach((run, ri) => {
    const C = cs[ri]!, isRear = run.type === REAR || run.type === PARTY
    b.tint = isRear && masonry ? rear : hue
    const wm = isRear && masonry ? M.STOCK : plan.wall
    if (run.type === PARTY) { if (H > run.partyH + 0.4) for (const c of C) wall(c, 0, c.w, Math.max(0, run.partyH - 0.5), H, wm); return }
    if (!run.bays) { for (const c of C) { wall(c, 0, c.w, 0, ground, isRear ? wm : plan.groundWall, 0.8, 1); wall(c, 0, c.w, ground, H, wm) } return }
    const shops = plan.shops.filter((s) => s.run === ri), shopAt = (k: number) => shops.find((s) => k >= s.bay && k < s.bay + s.n)
    C.forEach((c, k) => {
      const mid = c.w / 2, sh = shopAt(k), hv = hash3(bl.seed, ri * 64 + k, 77)
      // ---- ground floor
      if (sh) emitShop(plan, un, c, k, sh, ground, bulbs, hv)
      else if (run.type === FRONT && ground > 2.9 && c.w > 1.7) {
        const isDoor = k === Math.floor(run.bays / 2)
        if (plan.style === 'modern' || plan.style === 'glass') { const d = DEF[U.SHOP_MODERN]!; un.add(isDoor ? U.SHOP_MODERN_D : U.SHOP_MODERN, c, mid, 0, 0, c.w / d[0], ground / d[1], 1, [hv, 0.55, -1, tone], [0.05, 0.05, 0.055]) }
        else if (isDoor) { const w = Math.min(1.5, c.w - 0.1), h = Math.min(3.1, ground - 0.2); holed(c, 0, c.w, 0, ground, mid, w, 0, h, plan.groundWall); un.add(U.DOOR_GEORGIAN, c, mid, 0, 0, w / 1.5, h / 3.1, 1, [hv, 0.8, 0, tone], paintOf(hv)); if (rnd() < 0.7) un.add(U.WREATH, c, mid, 1.62 * (h / 3.1), -0.16, 0.6, 0.6, 0.8, [hv, 1, 0, 1]); un.add(U.LANTERN, c, mid + w / 2 + 0.15, 2.15, 0, 1, 1, 1, [hv, 1, 0, 1]) }
        else { const h = Math.min(2.2, ground - 1.7), w = 1.2; if (h > 1) { holed(c, 0, c.w, 0, ground, mid, w, 0.95, h, plan.groundWall); un.add(U.G_WIN, c, mid, 0.95, 0, 1, h / 2.2, 1, [hv, windowLit(bl, ri, k, 0, 0.5), 0, tone]) } else wall(c, 0, c.w, 0, ground, plan.groundWall) }
      } else {
        const has = c.w > 1.8 && hv < 0.6 && ground > 2.8
        if (has && hv < 0.12) { holed(c, 0, c.w, 0, ground, mid, 1.2, 0, 2.3, isRear ? wm : plan.groundWall); un.add(U.REAR_DOOR, c, mid, 0, 0, 1, 1, 1, [hv, 0, 0, tone], [0.03, 0.035, 0.04]) }
        else if (has && ground > 3) { const h = Math.min(1.85, ground - 1.6); holed(c, 0, c.w, 0, ground, mid, 1.08, 1.1, h, isRear ? wm : plan.groundWall); un.add(U.W_SASH, c, mid, 1.1, 0, 1, h / 1.85, 1, [hv, windowLit(bl, ri, k, 0, 0.3), 0, tone]) }
        else wall(c, 0, c.w, 0, ground, isRear ? wm : plan.groundWall, 0.8, 1)
      }
      // ---- upper floors
      rows.forEach((r, fi) => {
        let kind = r.kind, ow = r.ow, oh = r.oh, sill = r.sill
        if (isRear && masonry) { kind = U.W_SASH_S; ow = 1.02; oh = 1.3; sill = Math.min(1, r.h - 1.6); if (hash3(bl.seed, ri * 64 + k, fi + 31) < 0.25) kind = -1 }
        if (kind === U.CURTAIN) { const d = NOM[kind]!; un.add(kind, c, mid, r.y, 0, c.w / d[0], r.h / d[1], 1, [hv, windowLit(bl, ri, k, fi + 1, plan.litFrac), 0, tone]); return }
        if (kind < 0 || c.w < ow + 0.35 || oh < 0.8) { if (kind >= 0 && c.w > 1.45 && oh >= 0.8) { ow = c.w - 0.45; if (kind === U.W_TRI || kind === U.W_SEG || kind === U.W_ARCH) kind = U.W_ARCHI } else { wall(c, 0, c.w, r.y, r.y + r.h, wm); return } }
        const d = NOM[kind]!
        holed(c, 0, c.w, r.y, r.y + r.h, mid, ow, r.y + sill, oh, wm)
        un.add(kind, c, mid, r.y + sill, 0, ow / d[0], oh / d[1], 1, [hash3(bl.seed + 5, ri * 64 + k, fi), windowLit(bl, ri, k, fi + 1, plan.litFrac), 0, tone])
      })
      wall(c, 0, c.w, top, H, wm)
      if (isRear) return
      // ---- giant order
      if (plan.order && rows.length > 2) {
        const y0 = ground + 0.42, y1 = top - (rows.length > 3 ? rows[rows.length - 1]!.h : 0) - 0.02, h = y1 - y0
        if (h > 6 && c.w > 2.7) { const kd = plan.order === 2 && run.bays > 3 && k > 0 ? U.COLUMN : U.PILASTER; un.add(kd, c, 0, y0, 0, 1, h / 10, 1, [hv, 0, 0, tone]) ; if (k === run.bays - 1) un.add(U.PILASTER, c, c.w, y0, 0, 1, h / 10, 1, [hv, 0, 0, tone]) }
      }
      if (rich || plan.style === 'stucco') un.add(U.MODILLIONS, c, mid, top - 0.24 + 0.22, 0.1, c.w / 3.7, 1, 1, [hv, 0, 0, tone])
      if (plan.balustrade) un.add(U.BALUSTRADE, c, mid, H - 0.06, 0, c.w / 3.7, 0.95, 1, [hv, 0, 0, tone])
      if (plan.mansard && (k % 2 === (run.bays > 2 ? 1 : 0) || c.w > 3.4) && run.L > 4) un.add(U.DORMER, c, mid, H + 0.55, -0.72, 1, 1, 1, [hv, windowLit(bl, ri, k, 40, 0.4), 0, tone])
      if (plan.balustrade && k > 0 && k % 3 === 0 && hv < 0.5) un.add(U.URN, c, 0, H + 0.9, -0.02, 1, 1, 1, [hv, 0, 0, tone])
    })
    if (!isRear && masonry && !rich && run.L > 4) un.add(U.DRAIN, C[0]!, 0.18, 0.2, 0, 1, (top - 0.2) / 10, 1, [0, 0, 0, tone])
    if (!isRear && (plan.style === 'redbrick' || plan.style === 'stucco' || rich) && run.L > 5) {
      const last = C[C.length - 1]!; for (let y = ground + 0.5; y + 0.8 < top; y += 0.8) { un.add(U.QUOIN, C[0]!, 0.02, y, 0, 1, 1, 1, [0, 0, 0, tone]); un.add(U.QUOIN, { ...last, x: last.x + last.tx * last.w, z: last.z + last.tz * last.w }, -0.5, y, 0, 1, 1, 1, [0, 0, 0, tone]) }
    }
    // fairy lights along the cornice of dressed facades
    if (run.type === FRONT && run.L > 7 && shops.some((s) => s.dressed) && hash3(bl.seed, ri, 5) < 0.5) {
      for (const c of C) for (let s = 0.12; s < c.w; s += 0.3) { const drop = 0.25 + 0.55 * hash3(bl.seed, Math.round((c.x + s) * 10), 9); for (let j = 0; j < 4; j++) bulbs.push(c.x + c.tx * s + c.nx * 0.68, ground + 0.36 + Y - (j / 3) * drop, c.z + c.tz * s + c.nz * 0.3 + c.nz * 0.38, 1, 0.8, 0.52, 0.5, hash3(j, Math.round(s * 100), bl.seed)) }
    }
  })
  // ---- mouldings
  b.tint = hue
  const fs = exposedPaths(plan, cs, (t) => t === FRONT || t === SIDE)
  for (const p of fs) {
    if (rich) { sweepH(b, p, Y + ground - 0.02, PR.band, plan.trim); sweepH(b, p, Y + top - 0.02, PR.cornice, plan.trim); if (rows.length > 3) sweepH(b, p, Y + rows[rows.length - 1]!.y - 0.1, PR.small, plan.trim); if (rows.length > 1) sweepH(b, p, Y + rows[1]!.y - 0.05, PR.string, plan.trim); if (!plan.balustrade) sweepH(b, p, Y + H - 0.1, PR.coping, plan.trim) }
    else if (plan.style === 'stucco' || plan.style === 'redbrick') { b.tint = plan.style === 'redbrick' ? [0.92, 0.9, 0.86] : hue; sweepH(b, p, Y + ground - 0.05, PR.string, plan.trim); sweepH(b, p, Y + top - 0.02, plan.style === 'stucco' ? PR.cornice : PR.small, plan.trim); sweepH(b, p, Y + H - 0.1, PR.coping, plan.trim); if (plan.style === 'redbrick') for (const r of rows.slice(1)) sweepH(b, p, Y + r.y - 0.02, [[0, 0], [0, 0.03], [0.22, 0.03], [0.22, 0]], plan.trim); b.tint = hue }
    else if (plan.style === 'glass' || plan.style === 'modern') sweepH(b, p, Y + H - 0.12, PR.coping, M.LEAD)
    else { sweepH(b, p, Y + H - 0.1, PR.coping, M.PORTLAND); if (rows.length) sweepH(b, p, Y + ground - 0.02, PR.string, M.PORTLAND) }
  }
  // ---- roof
  const v2: Vector2[] = []; for (let i = 0; i < bl.p.length; i += 2) v2.push(new Vector2(bl.p[i]!, -bl.p[i + 1]!))
  b.tint = [0.8, 0.8, 0.8]
  const base = b.count; for (const q of v2) b.vert([q.x, H - 0.25 + Y, -q.y], [0, 1, 0], [0, 0], M.LEAD, 0.8)
  for (const t of ShapeUtils.triangulateShape(v2, [])) b.i.push(base + t[0]!, base + t[1]!, base + t[2]!)
  if (plan.mansard) { b.tint = [0.95, 0.95, 1]; for (const p of exposedPaths(plan, cs, (t) => t === FRONT || t === SIDE)) if (p.p.length > 1) sweepH(b, p, Y + H - 0.3, [[0, -0.5], [2.75, -1.35], [2.9, -1.3], [3.0, -1.5], [3.35, -3.2], [0, -3.2]], M.SLATE) }
  b.tint = [1, 1, 1]
  if (masonry) runs.forEach((run, ri) => { if (run.type === PARTY && run.L > 6 && hash3(bl.seed, ri, 3) < 0.7) { const c = cs[ri]![0]!; un.add(U.CHIMNEY, c, Math.min(c.w * 0.5, 3), H + (plan.mansard ? 2.4 : 0.6), -0.4, 1, 1, 1, [0.5, 0, 0, tone]) } })
}
const paintOf = (h: number): [number, number, number] => { const P: [number, number, number][] = [[0.012, 0.012, 0.014], [0.02, 0.05, 0.035], [0.02, 0.03, 0.08], [0.16, 0.012, 0.015], [0.03, 0.03, 0.035], [0.05, 0.075, 0.08], [0.35, 0.33, 0.28]]; return P[Math.floor(h * P.length) % P.length]! }

function emitShop(plan: Plan, un: Units, c: Chord, k: number, sh: Shop, ground: number, bulbs: number[], hv: number) {
  const base = plan.shopKind, d = DEF[base]!, door = k - sh.bay === sh.door, mid = c.w / 2, sx = c.w / d[0], sy = ground / d[1]
  const wins = SHOP_KINDS[sh.tag].windows, win = k === sh.bay ? sh.win : wins[Math.floor(hv * wins.length) % wins.length]!
  un.add(base + (door ? 4 : 0), c, mid, 0, 0, sx, sy, 1, [hv, sh.intensity, win, plan.tone], sh.paint)
  const stone = base === U.SHOP_STONE || base === U.SHOP_ARCH
  if (k - sh.bay === Math.floor((sh.n - 1) / 2)) {
    const total = c.w * sh.n, w = Math.min(total * (stone ? 0.62 : 0.72), 4.6), s = sh.n % 2 ? mid : c.w
    if (base === U.SHOP_ARCH) { const w2 = Math.min(2.1, c.w * 0.62); un.add(U.SIGN, c, mid, 3.02 * sy, -0.28, w2 / 4, w2 / 4, 1, [hv, 1.0, sh.sign, 1]) }
    else { const y = stone ? 4.47 : base === U.SHOP_TIMBER ? 3.03 : 3.75, z = stone ? 0.055 : base === U.SHOP_TIMBER ? 0.17 : 0.08, hmax = stone ? 0.68 : base === U.SHOP_TIMBER ? 0.44 : 0.7, k2 = Math.min(w / 4, hmax / 0.75); un.add(U.SIGN, c, s, y * sy + (hmax - 0.75 * k2) / 2, z, k2, k2, 1, [hv, base === U.SHOP_MODERN ? 1.7 : 1, sh.sign, 1]) }
  }
  if (door && base === U.SHOP_TIMBER && hv < 0.75) un.add(U.HANGING, c, c.w - 0.12, 3.3 * sy, 0.05, 1, 1, 1, [hv, 1, sh.sign, 1], sh.paint)
  if (sh.dressed) {
    const gy = stone ? 5.62 * sy : base === U.SHOP_TIMBER ? 3.72 * sy : 4.66 * sy, gz = stone ? 0.02 : base === U.SHOP_TIMBER ? 0.22 : 0.04
    un.add(U.GARLAND, c, mid, gy, gz, c.w / 3.7, 1, 1, [hv, 1, 0, 1])
    if (stone && k > sh.bay) un.add(U.WREATH, c, 0, 3.55 * sy, 0.02, 1, 1, 1, [hv, 1, 0, 1])
    if (door) for (const s of [-1, 1]) un.add(U.MINI_TREE, c, mid + s * Math.min(1.45, c.w * 0.44), 0, 0.42, 0.85, 0.85 + 0.2 * hv, 0.85, [hv, 1, 0, 1], [0.02, 0.02, 0.022])
  } else if (base === U.SHOP_TIMBER && !door && hv < 0.3) un.add(U.AWNING, c, mid, 2.75 * sy, 0.1, c.w / 2.7, 1, 1, [hv, 0, 0, 1], sh.paint)
  if (stone && k === sh.bay) un.add(U.LANTERN, c, 0, 2.75 * sy, 0.05, 1.35, 1.35, 1.35, [hv, 1, 0, 1])
}

export function buildNearTile(bs: Building[], streets: string[]): NearTile {
  const b = new MeshBuilder(), un = new Units(), bulbs: number[] = []
  for (const x of bs) emitNear(planBuilding(x, streets), b, un, bulbs)
  return { statics: b.build(), units: un.build(), bulbs: new Float32Array(bulbs) }
}

// --------------------------------------------------------------------------------------- far city
export const FAR_TEXELS = 4
export interface FarChunk { position: Float32Array; uv: Float32Array; run: Float32Array; normal: Int8Array; index: Uint32Array }
export interface FarCity { chunks: FarChunk[]; params: Float32Array; width: number; height: number }
const STY = ['regent', 'portland', 'brick', 'redbrick', 'stucco', 'modern', 'glass', 'warehouse', 'dept']
/** The whole city as plain walls plus a parameter texture; the shader paints matching windows. */
export function buildFar(bs: Building[], streets: string[], tileOf: (b: Building) => number, chunkSize = 260): FarCity {
  const ch = new Map<string, { p: number[]; u: number[]; r: number[]; n: number[]; i: number[] }>(), P: number[] = []
  for (const b of bs) {
    const key = `${Math.floor(b.cx / chunkSize)}_${Math.floor(b.cz / chunkSize)}`; let c = ch.get(key); if (!c) ch.set(key, (c = { p: [], u: [], r: [], n: [], i: [] }))
    const outer = !b.chains.length, bb: Building = outer ? { ...b, chains: Array.from({ length: b.p.length / 2 }, (_, i) => [i, 1, SIDE, -1, 0]) } : b
    const plan = planBuilding(bb, streets), H = plan.top + plan.parapet, tile = tileOf(b), row = plan.rows[Math.min(1, plan.rows.length - 1)] ?? { ow: 1, oh: 1.5, sill: 0.8 }
    const param = (seed: number, type: number, bw: number, shops: number) => { const id = P.length / (4 * FAR_TEXELS); P.push(seed, STY.indexOf(plan.style), plan.ground, plan.fh || 3.5, plan.nf, bw, plan.top, tile, plan.hue[0] * plan.tone, plan.hue[1] * plan.tone, plan.hue[2] * plan.tone, type, row.ow, row.oh, row.sill, shops); return id }
    const quad = (x0: number, z0: number, x1: number, z1: number, y0: number, y1: number, s0: number, s1: number, id: number, n: P2 | null, in0 = 0, in1 = 0) => {
      const k = c!.p.length / 3, dx = x1 - x0, dz = z1 - z0, l = Math.hypot(dx, dz) || 1, nx = -dz / l, nz = dx / l
      c!.p.push(x0 + nx * in0, y0 + PAVE_Y, z0 + nz * in0, x1 + nx * in0, y0 + PAVE_Y, z1 + nz * in0, x1 + nx * in1, y1 + PAVE_Y, z1 + nz * in1, x0 + nx * in1, y1 + PAVE_Y, z0 + nz * in1); c!.u.push(s0, y0, s1, y0, s1, y1, s0, y1)
      for (let q = 0; q < 4; q++) { c!.r.push(id); c!.n.push(Math.round((n ? 0 : nx) * 127), n ? 127 : 0, Math.round((n ? 0 : nz) * 127), 0) }
      c!.i.push(k, k + 1, k + 2, k, k + 2, k + 3)
    }
    plan.runs.forEach((r, ri) => {
      if (r.type === PARTY && H <= r.partyH + 0.4) return
      const id = param(b.seed + ri * 131, r.type, r.bw || 3, r.type === FRONT && plan.shops.some((s) => s.run === ri) ? 1 : 0)
      for (let k = 0; k < r.cum.length - 1; k++) quad(r.pts[k * 2]!, r.pts[k * 2 + 1]!, r.pts[k * 2 + 2]!, r.pts[k * 2 + 3]!, r.type === PARTY ? Math.max(0, r.partyH - 0.5) : 0, H, r.cum[k]!, r.cum[k + 1]!, id, null)
      if (plan.mansard && r.type !== PARTY && !outer) { const rid = param(b.seed, 5, r.bw || 3, 0); for (let k = 0; k < r.cum.length - 1; k++) quad(r.pts[k * 2]!, r.pts[k * 2 + 1]!, r.pts[k * 2 + 2]!, r.pts[k * 2 + 3]!, H - 0.3, H + 2.7, r.cum[k]!, r.cum[k + 1]!, rid, null, -0.5, -1.35) }
    })
    const rid = param(b.seed, 4, 3, 0), v2: Vector2[] = []; for (let i = 0; i < b.p.length; i += 2) v2.push(new Vector2(b.p[i]!, -b.p[i + 1]!))
    const base = c.p.length / 3, ry = H + (plan.mansard && !outer ? 2.6 : 0) + PAVE_Y; for (const q of v2) { c.p.push(q.x, ry, -q.y); c.u.push(q.x, -q.y); c.r.push(rid); c.n.push(0, 127, 0, 0) }
    for (const t of ShapeUtils.triangulateShape(v2, [])) c.i.push(base + t[0]!, base + t[1]!, base + t[2]!)
  }
  const width = 1024, runs = P.length / (4 * FAR_TEXELS), height = Math.ceil((runs * FAR_TEXELS) / width), params = new Float32Array(width * height * 4); params.set(P)
  return { chunks: [...ch.values()].map((c) => ({ position: new Float32Array(c.p), uv: new Float32Array(c.u), run: new Float32Array(c.r), normal: new Int8Array(c.n), index: new Uint32Array(c.i) })), params, width, height }
}
