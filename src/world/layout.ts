/**
 * Facade layout: decides, deterministically, what every building looks like.
 * Pure data in, pure data out. Used by the tile worker (near and far meshes) and by tools/city/lights.ts.
 */
import { FRONT, PARTY, REAR, SIDE, type Building, type StyleName } from './city'
import { clamp, hash3, mulberry, pick, type Rand } from './random'
import { PAINTS, SHOPS, SHOP_KINDS, STREET_MIX, type ShopTag } from '../config/shops'

export const PAVE_Y = 0.12

/** Surface ids understood by the city shader. 0-11 are texture layers. */
export const M = {
  PORTLAND: 0, STOCK: 1, RED: 2, STUCCO: 3, PAINT: 4, GRANITE: 5, SLATE: 6, LEAD: 7, CONCRETE: 8, WOOD: 9, TERRACOTTA: 10, FABRIC: 11,
  ASHLAR: 12, RUSTIC: 13, GLASS_ROOM: 20, GLASS_SHOP: 21, GLOW: 22, SIGN: 23, GLASS_CURTAIN: 24, GOLD: 25, BRONZE: 26, LEAF: 27, GLASS_DARK: 28,
} as const
/** Add to a surface id: colour multiplied by the instance's paint tint. */
export const TINT = 100

export const U = {
  W_TRI: 0, W_SEG: 1, W_ARCHI: 2, W_SQUARE: 3, W_ARCH: 4, W_SASH: 5, W_SASH_S: 6, W_VICT: 7, W_OXFORD: 8, W_MODERN: 9, W_WAREHOUSE: 10, W_STUCCO: 11,
  DORMER: 12, CURTAIN: 13,
  SHOP_STONE: 20, SHOP_ARCH: 21, SHOP_TIMBER: 22, SHOP_MODERN: 23, SHOP_STONE_D: 24, SHOP_ARCH_D: 25, SHOP_TIMBER_D: 26, SHOP_MODERN_D: 27,
  DOOR_GEORGIAN: 30, G_WIN: 31, REAR_DOOR: 32, RAILING: 33,
  COLUMN: 40, PILASTER: 41, BALUSTRADE: 42, CHIMNEY: 43, MODILLIONS: 44, URN: 45, AWNING: 46, HANGING: 47, LANTERN: 48, DRAIN: 49, SIGN: 50, QUOIN: 51,
  GARLAND: 60, WREATH: 61, MINI_TREE: 62, FLAG: 63,
} as const

export interface Run {
  type: number; street: number; partyH: number
  /** polyline x,z (n+1 points) and cumulative lengths */
  pts: number[]; cum: number[]; L: number
  bays: number; bw: number
}
export interface Shop {
  run: number; bay: number; n: number; tag: ShopTag; win: number; sign: number; paint: [number, number, number]; glow: [number, number, number]; intensity: number; door: number; dressed: boolean
}
export interface FloorRow { y: number; h: number; kind: number; ow: number; oh: number; sill: number }
export interface Plan {
  b: Building; style: StyleName; ground: number; fh: number; nf: number; top: number
  wall: number; groundWall: number; trim: number; tone: number; hue: [number, number, number]
  runs: Run[]; rows: FloorRow[]; shops: Shop[]
  mansard: boolean; order: 0 | 1 | 2; balustrade: boolean; parapet: number; shopKind: number; litFrac: number
}

const srgb = (h: number): [number, number, number] => [16, 8, 0].map((s) => Math.pow(((h >> s) & 255) / 255, 2.2)) as [number, number, number]

const COMMERCIAL = new Set(['Regent Street', 'Oxford Street', 'Piccadilly', 'Coventry Street', 'Carnaby Street', 'Leicester Square', 'Covent Garden', 'Long Acre', 'Neal Street', 'James Street', 'Cranbourn Street', 'Shaftesbury Avenue', 'Charing Cross Road', 'Strand', 'Haymarket', 'Kingly Street', 'Old Compton Street', 'Wardour Street', 'Brewer Street', 'Irving Street', 'Cecil Court', 'Southampton Street', 'Henrietta Street', 'King Street', 'Garrick Street', 'Floral Street', 'Bow Street', 'Monmouth Street', 'Seven Dials', 'Earlham Street', 'Glasshouse Street', 'Beak Street', 'Argyll Street', 'Gerrard Street', 'Lisle Street', 'Rupert Street', 'New Row', "St Martin's Lane", 'Wellington Street', 'Russell Street', 'Villiers Street', 'Swiss Court', 'Swallow Street', 'Heddon Street', 'Ganton Street', 'Foubert\'s Place', 'Great Marlborough Street', 'Jermyn Street', 'Shad Thames'])

interface StyleDef { ground: number; floor: number; bay: number; wall: number; gwall: number; trim: number; rows: (f: number, n: number, r: number) => [kind: number, ow: number, oh: number, sill: number] }
const S: Record<StyleName, StyleDef> = {
  regent: { ground: 5.7, floor: 3.75, bay: 3.7, wall: M.ASHLAR, gwall: M.RUSTIC, trim: M.PORTLAND, rows: (f, n, r) => (f === 1 ? (r < 0.4 ? [U.W_TRI, 1.42, 2.5, 0.75] : r < 0.7 ? [U.W_SEG, 1.42, 2.5, 0.75] : [U.W_ARCH, 1.6, 2.75, 0.55]) : f === n ? [U.W_SQUARE, 1.2, 1.35, 0.95] : [U.W_ARCHI, 1.32, 2.15, 0.85]) },
  portland: { ground: 5.0, floor: 3.55, bay: 3.35, wall: M.ASHLAR, gwall: M.RUSTIC, trim: M.PORTLAND, rows: (f, n, r) => (f === 1 && r < 0.45 ? [U.W_SEG, 1.32, 2.3, 0.7] : f === 1 && r < 0.7 ? [U.W_ARCH, 1.45, 2.5, 0.55] : f === n ? [U.W_SQUARE, 1.15, 1.35, 0.95] : [U.W_ARCHI, 1.25, 2.05, 0.8]) },
  brick: { ground: 3.9, floor: 3.15, bay: 2.55, wall: M.STOCK, gwall: M.STOCK, trim: M.PORTLAND, rows: (f, n) => (f >= n && n > 2 ? [U.W_SASH_S, 1.02, 1.3, 0.85] : [U.W_SASH, 1.08, f === 1 ? 2.05 : 1.8, 0.75]) },
  redbrick: { ground: 4.4, floor: 3.35, bay: 2.85, wall: M.RED, gwall: M.RED, trim: M.PORTLAND, rows: (f, n, r) => (f >= n && r < 0.5 ? [U.W_SQUARE, 1.15, 1.35, 0.9] : [U.W_VICT, 1.2, 2.05, 0.75]) },
  stucco: { ground: 4.1, floor: 3.3, bay: 2.8, wall: M.STUCCO, gwall: M.STUCCO, trim: M.STUCCO, rows: (f, n) => (f === 1 ? [U.W_STUCCO, 1.18, 2.35, 0.45] : f >= n ? [U.W_SASH_S, 1.05, 1.35, 0.85] : [U.W_ARCHI, 1.15, 1.9, 0.75]) },
  modern: { ground: 4.8, floor: 3.55, bay: 3.6, wall: M.CONCRETE, gwall: M.CONCRETE, trim: M.CONCRETE, rows: () => [U.W_MODERN, 2.7, 2.05, 0.85] },
  glass: { ground: 5.0, floor: 3.7, bay: 3.2, wall: M.CONCRETE, gwall: M.CONCRETE, trim: M.LEAD, rows: () => [U.CURTAIN, 3.2, 3.7, 0] },
  warehouse: { ground: 4.0, floor: 3.4, bay: 3.0, wall: M.STOCK, gwall: M.STOCK, trim: M.STOCK, rows: () => [U.W_WAREHOUSE, 1.5, 2.15, 0.75] },
  dept: { ground: 5.8, floor: 3.9, bay: 4.3, wall: M.ASHLAR, gwall: M.RUSTIC, trim: M.PORTLAND, rows: (f, n) => (f === n ? [U.W_SQUARE, 1.3, 1.35, 1.1] : [U.W_OXFORD, 2.9, 2.75, 0.65]) },
}

export function runPoint(r: Run, s: number): { x: number; z: number; tx: number; tz: number } {
  let i = 0
  while (i < r.cum.length - 2 && s > r.cum[i + 1]!) i++
  const a = r.cum[i]!, l = r.cum[i + 1]! - a || 1, t = (s - a) / l
  const x0 = r.pts[i * 2]!, z0 = r.pts[i * 2 + 1]!, x1 = r.pts[i * 2 + 2]!, z1 = r.pts[i * 2 + 3]!
  return { x: x0 + (x1 - x0) * t, z: z0 + (z1 - z0) * t, tx: (x1 - x0) / l, tz: (z1 - z0) / l }
}

function chooseShop(street: string, rnd: Rand): ShopTag {
  const mix = STREET_MIX[street] ?? STREET_MIX.default!
  let r = rnd()
  for (const [t, p] of mix) if ((r -= p) <= 0) return t
  return mix[0]![0]
}

export function planBuilding(b: Building, streets: string[]): Plan {
  const rnd = mulberry(b.seed * 7919 + b.id)
  const d = S[b.style]
  const r0 = rnd(), r1 = rnd(), r2 = rnd()
  let ground = d.ground * (0.94 + rnd() * 0.12)
  const parapet = b.style === 'glass' || b.style === 'modern' ? 0.6 : 1.0
  const body = b.h - parapet
  if (body < ground + 2.6) ground = clamp(body * 0.55, 2.9, ground)
  let nf = Math.max(0, Math.round((body - ground) / d.floor))
  const fh = nf ? clamp((body - ground) / nf, 2.7, 5) : 0
  if (body < 5.5) nf = 0
  const top = ground + nf * fh
  const hueR = rnd()
  const masonry = b.style === 'brick' || b.style === 'warehouse' ? [0.62 + 0.3 * hueR, 0.6 + 0.25 * hueR, 0.58 + 0.2 * r2] : b.style === 'redbrick' ? [0.8 + 0.2 * hueR, 0.72 + 0.2 * r2, 0.7 + 0.15 * r2]
    : b.style === 'stucco' ? pick(rnd(), [[1, 1, 1], [0.98, 0.94, 0.84], [0.94, 0.93, 0.9], [0.9, 0.86, 0.8], [0.82, 0.86, 0.86]]) : [0.86 + 0.14 * hueR, 0.85 + 0.14 * hueR, 0.82 + 0.14 * hueR]
  const plan: Plan = {
    b, style: b.style, ground, fh, nf, top, wall: d.wall, groundWall: d.gwall, trim: d.trim, tone: 0.82 + 0.26 * r0, hue: masonry as [number, number, number],
    runs: [], rows: [], shops: [], parapet,
    mansard: nf > 1 && b.radius > 7 && (b.style === 'regent' ? r1 < 0.8 : b.style === 'portland' ? r1 < 0.6 : b.style === 'dept' ? r1 < 0.4 : b.style === 'brick' || b.style === 'stucco' || b.style === 'redbrick' ? r1 < 0.45 : false),
    order: b.style === 'regent' ? (r2 < 0.3 ? 2 : r2 < 0.65 ? 1 : 0) : b.style === 'dept' ? (r2 < 0.5 ? 2 : 1) : b.style === 'portland' ? (r2 < 0.25 ? 1 : 0) : 0,
    balustrade: (b.style === 'regent' && r0 < 0.75) || (b.style === 'portland' && r0 < 0.45) || (b.style === 'dept' && r0 < 0.7),
    shopKind: b.style === 'modern' || b.style === 'glass' ? U.SHOP_MODERN : b.style === 'regent' || b.style === 'portland' || b.style === 'dept' ? (r1 < 0.42 && b.style !== 'dept' ? U.SHOP_ARCH : U.SHOP_STONE) : U.SHOP_TIMBER,
    litFrac: b.style === 'modern' || b.style === 'glass' ? 0.42 : 0.34,
  }
  const rowR = rnd()
  for (let f = 1; f <= nf; f++) {
    let [kind, ow, oh, sill] = d.rows(f, nf, rowR)
    const y = ground + (f - 1) * fh
    if (kind === U.CURTAIN) oh = fh
    else { const room = fh - sill - 0.45; if (oh > room) oh = Math.max(0.9, room); if (oh < 0.9) sill = Math.max(0.3, fh - oh - 0.45) }
    plan.rows.push({ y, h: fh, kind, ow, oh, sill })
  }
  const n = b.p.length / 2
  for (const [i0, cnt, type, street, ph] of b.chains) {
    const pts: number[] = [], cum = [0]
    for (let k = 0; k <= cnt; k++) {
      const i = (i0 + k) % n
      pts.push(b.p[i * 2]!, b.p[i * 2 + 1]!)
      if (k) cum.push(cum[k - 1]! + Math.hypot(pts[k * 2]! - pts[k * 2 - 2]!, pts[k * 2 + 1]! - pts[k * 2 - 1]!))
    }
    const L = cum[cnt]!
    const bays = type === PARTY || L < 1.7 ? 0 : Math.max(1, Math.round(L / d.bay))
    plan.runs.push({ type, street, partyH: ph, pts, cum, L, bays, bw: bays ? L / bays : L })
  }
  plan.runs.forEach((run, ri) => {
    if (run.type !== FRONT || !run.bays || run.bw < 1.9) return
    const st = run.street >= 0 ? streets[run.street]! : ''
    const share = COMMERCIAL.has(st) ? 1 : b.style === 'modern' || b.style === 'glass' ? 0.45 : 0.62
    let k = 0, last = -1
    while (k < run.bays) {
      const want = Math.max(1, Math.round((5.5 + rnd() * 6) / run.bw)), left = run.bays - k
      let c = left <= want + 1 && left * run.bw < 13 ? left : Math.min(want, left)
      if (rnd() < share && ground > 2.8) {
        // never the same shop twice in a row, and no longer front than it has windows to fill
        const tag = chooseShop(st, rnd), kd = SHOP_KINDS[tag]; let sign = pick(rnd(), kd.shops); if (sign === last) sign = kd.shops[(kd.shops.indexOf(sign) + 1) % kd.shops.length]!; last = sign
        const shop = SHOPS[sign]!; c = Math.min(c, shop.windows.length + 1); const paint = plan.shopKind === U.SHOP_TIMBER && rnd() < 0.5 ? pick(rnd(), PAINTS) : shop.board
        plan.shops.push({ run: ri, bay: k, n: c, tag, win: pick(rnd(), shop.windows), sign, paint: srgb(paint), glow: kd.glow, intensity: 0.75 + rnd() * 0.5, door: c > 2 ? Math.floor(c / 2) : rnd() < 0.5 ? 0 : c - 1, dressed: rnd() < (st === 'Regent Street' || st === 'Covent Garden' || st === 'Carnaby Street' ? 0.8 : 0.42) })
      }
      k += c
    }
  })
  return plan
}
/** Is this upper window lit, and how strongly? Same arithmetic runs in the far-facade shader. */
export function windowLit(b: Building, run: number, bay: number, floor: number, frac: number): number {
  const h = hash3(b.seed + run * 131, bay, floor)
  return h < frac ? 0.35 + 0.65 * (h / frac) : 0
}
export { FRONT, SIDE, REAR, PARTY }
