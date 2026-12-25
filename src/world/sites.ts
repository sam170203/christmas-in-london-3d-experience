/**
 * Hand-placed life: markets, performers, screens. Pure data. The same plan places the scenery,
 * tells the crowd where to gather, tells the sound where to come from and is baked into the light.
 */
import { FRONT, type City } from './city'
import { TREES, type DecorLight } from './decor'
import { CollisionWorld, pointInRing } from './collide'
import { inMarket, MARKET, MARKET_CHOIR, MARKET_PROPS, MARKET_STALLS, marketYaw } from './market'
export type StallKind = 'stall_a' | 'stall_b' | 'stall_c' | 'stall_food' | 'stall_drink' | 'cart_chestnut'
/** yaw is a three.js rotation.y: the front (+Z) looks along (sin yaw, cos yaw) */
export interface Stall { x: number; z: number; yaw: number; kind: StallKind; name: string; offer: string; line: string; voice?: string; site: string }
export interface Prop { x: number; z: number; yaw: number; kind: 'table_high' | 'festoon_pole' | 'crate_tree' }
export interface Troupe { id: string; kind: 'choir' | 'violin' | 'sax' | 'brass'; x: number; z: number; /** compass heading they face, radians */ h: number; sound: string; radius: number; audience: number; text: string }
export interface SitePlan { stalls: Stall[]; props: Prop[]; festoons: [number, number, number, number, number, number][]; troupes: Troupe[]; screen: number[] }
interface Trade { kind: StallKind; name: string; offer: string; line: string; voice?: string }
const TRADES: Trade[] = [
  { kind: 'stall_drink', name: 'The Copper Kettle', offer: 'Ask for a mulled wine', line: 'Orange, clove, and a little too much cinnamon. The cup warms both hands.', voice: 'voice_mulled_wine' },
  { kind: 'stall_a', name: 'Glass & Tinsel', offer: 'Look at the baubles', line: 'Hand-blown, all slightly different. In every one there is a tiny curved London.', voice: 'voice_lights' },
  { kind: 'stall_food', name: 'Alpine Melt', offer: 'Ask for toasted cheese', line: 'It arrives in paper, far too hot, and is gone in four bites.', voice: 'voice_warm_up' },
  { kind: 'stall_c', name: 'Gingerbread & Daughters', offer: 'Buy a gingerbread star', line: 'Still warm in the middle. They have iced a small crooked window on it.', voice: 'voice_mince_pie' },
  { kind: 'stall_b', name: 'Tallow & Wick', offer: 'Smell the candles', line: 'Pine, beeswax, and one that claims to be "church at midnight". It is.', voice: 'voice_beautiful' },
  { kind: 'stall_drink', name: 'Cocoa No. 9', offer: 'Ask for a hot chocolate', line: 'Thick enough to stand a spoon in. You will want to share it.', voice: 'voice_hot_chocolate' },
  { kind: 'stall_b', name: 'Woolgather', offer: 'Try on a scarf', line: 'Lambswool, the red of a pillar box. It would suit you.', voice: 'voice_scarf' },
  { kind: 'stall_a', name: 'The Paper Robin', offer: 'Look at the cards', line: 'Linocut robins, snowed-in chimneys, one penguin in a bowler hat.', voice: 'voice_merry_christmas' },
  { kind: 'stall_food', name: 'Pye & Gravy', offer: 'Buy a small pie', line: 'Steam comes out of the hole in the lid like a very small chimney.', voice: 'voice_mince_pie' },
  { kind: 'stall_c', name: 'Sugar Mice', offer: 'Choose a sweet', line: 'Barley twists, sugar mice with string tails, and a jar marked "for later".', voice: 'voice_same_to_you' },
  { kind: 'stall_b', name: 'Tin Soldier Toys', offer: 'Wind up a toy', line: 'A tin bus trundles along the counter and stops exactly at the edge.', voice: 'voice_bus' },
  { kind: 'stall_a', name: 'North Star', offer: 'Look at the lanterns', line: 'Paper stars, folded flat. Every one of them has twelve points and somebody’s thumbprint.', voice: 'voice_window' },
]
const CHESTNUT: Trade = { kind: 'cart_chestnut', name: 'Hot chestnuts', offer: 'Buy hot chestnuts', line: 'They burn your fingers and taste of smoke. Best eaten walking.', voice: 'voice_chestnuts' }
const NG = { x: 444.019, z: 159.617, yaw: 0.26354 }
/** a point given in the National Gallery's own axes: the square is built on them */
const sq = (lx: number, lz: number): [number, number] => [NG.x + lx * Math.cos(NG.yaw) + lz * Math.sin(NG.yaw), NG.z - lx * Math.sin(NG.yaw) + lz * Math.cos(NG.yaw)]
let memo: { c: City; p: SitePlan } | null = null
export function planSites(city: City): SitePlan {
  if (memo?.c === city) return memo.p
  const w = new CollisionWorld(), taken: [number, number, number][] = TREES.map((t) => [t.x, t.z, t.r + 1.2]), stalls: Stall[] = [], props: Prop[] = [], festoons: SitePlan['festoons'] = []
  for (const b of city.buildings) w.addRing(b.p, 1, b.h); for (const r of city.river) w.addRing(r, 0.01); for (const r of city.kerbs) w.addRing(r, 0.01); for (const [x, z] of city.points.tree ?? []) w.addCircle(x, z, 0.4)
  const solid = [...city.buildings.map((b) => ({ p: b.p, k: 1 })), ...city.river.map((p) => ({ p, k: 0.01 }))], free = (x: number, z: number, r: number) => !w.resolve(x, z, r).hit && !solid.some((b) => Math.abs(b.p[0]! * b.k - x) < 900 && pointInRing(b.p, x, z, b.k)) && taken.every((t) => Math.hypot(t[0] - x, t[1] - z) > t[2] + r); let n = 0
  const put = (site: string, x: number, z: number, yaw: number, t?: Trade) => { const c = t?.kind === 'cart_chestnut'; if (!free(x, z, c ? 0.9 : 1.55)) return false; const q = t ?? TRADES[n++ % TRADES.length]!; stalls.push({ x, z, yaw, site, ...q }); taken.push([x, z, c ? 0.9 : 1.55]); if (!c && n % 3 === 0) { const s = Math.sin(yaw), k = Math.cos(yaw), px = x + s * 3 + k * 1.9, pz = z + k * 3 - s * 1.9; if (free(px, pz, 0.45)) { props.push({ x: px, z: pz, yaw, kind: 'table_high' }); taken.push([px, pz, 0.45]) } } return true }
  /** chalets on both sides of a lane, looking into it, with bulbs strung across */
  const lane = (site: string, ax: number, az: number, bx: number, bz: number, half: number, gap = 4.6, sides: number[] = [1, -1]) => { const L = Math.hypot(bx - ax, bz - az), ux = (bx - ax) / L, uz = (bz - az) / L; for (let s = gap / 2; s < L; s += gap) for (const k of sides) { const nx = -uz * k, nz = ux * k; put(site, ax + ux * s + nx * (half + 1.1), az + uz * s + nz * (half + 1.1), Math.atan2(-nx, -nz)) } for (let s = 1; s < L; s += 6.5) festoons.push([ax + ux * s - uz * half * (sides.includes(1) ? 1 : -0.2), 3.5, az + uz * s + ux * half * (sides.includes(1) ? 1 : -0.2), ax + ux * (s + 3) + uz * half * (sides.includes(-1) ? 1 : -0.2), 3.5, az + uz * (s + 3) - ux * half * (sides.includes(-1) ? 1 : -0.2)]) }
  // Leicester Square: lanes from the corners to the fountain in the middle
  lane('leicester', 279, -58, 306, -43, 2.7); lane('leicester', 342, -92, 325, -52, 2.7); lane('leicester', 332, -27, 352, -9, 2.7); lane('leicester', 315, -22, 303, 1, 2.7)
  // Trafalgar Square: one row under the terrace, looking down the square to the tree
  { const [ax, az] = sq(-40, 36), [bx, bz] = sq(-9, 36), [cx, cz] = sq(9, 36), [dx, dz] = sq(42, 36); lane('trafalgar', ax, az, bx, bz, -1.1, 4.1, [1]); lane('trafalgar', cx, cz, dx, dz, -1.1, 4.1, [1]) }
  // Covent Garden: a few on the piazza, the rest is the market building itself
  lane('covent', 833, -166, 862, -187, 0.6, 4.2, [-1]); lane('covent', 760, -186, 776, -196, 2.6, 4.2, [1])
  for (const s of MARKET_STALLS) { const [x, z] = inMarket(s.x, s.z); if (free(x, z, 0.9)) { stalls.push({ x, z, yaw: marketYaw(0, s.face), site: 'covent', ...TRADES[n++ % TRADES.length]! }); taken.push([x, z, 1.2]) } }
  for (const q of MARKET_PROPS) { const [x, z] = inMarket(q.x, q.z); if (free(x, z, 0.4)) { props.push({ x, z, yaw: MARKET.yaw, kind: q.kind }); taken.push([x, z, 0.5]) } }
  // South Bank: backs to the concert halls, faces to the river
  lane('southbank', 1172, 478, 1232, 398, 1.2, 6.0, [1]); lane('southbank', 1122, 536, 1100, 612, 1.4, 6.4, [-1]); lane('southbank', 1098, 640, 1086, 700, 1.4, 7.0, [-1])
  // Tower Bridge: by the river at Potters Fields
  lane('towerbridge', 1956, 284, 2016, 316, 3.0, 4.4, [1])
  for (const [site, x, z, yaw] of [['regent', -297, -150.5, -1.9], ['regent', -392, -286, 1.2], ['oxford', -452, -590, 3.1], ['oxford', -140, -633, 3.1], ['piccadilly', 30, 27, -0.6], ['trafalgar', 520, 196, -1.4], ['covent', 772, -232, 2.4], ['towerbridge', 2076, 338, 2.6], ['southbank', 1150, 474, -0.8]] as [string, number, number, number][]) for (const [ox, oz] of [[0, 0], [1.5, 0], [-1.5, 0], [0, 1.5], [0, -1.5], [2.5, 2.5], [-2.5, -2.5], [2.5, -2.5], [-2.5, 2.5], [4, 0], [-4, 0], [0, 4], [0, -4], [6, 0], [-6, 0], [0, 6], [0, -6], [8, 3], [-8, 3], [8, -3], [-8, -3]]) if (put(site, x + ox!, z + oz!, yaw, CHESTNUT)) break
  // both banks of the river: bulbs strung from lamp to lamp
  { const d = city.lamps.filter((l) => l[2] > 8); for (let i = 1; i < d.length; i++) { const a = d[i - 1]!, b = d[i]!; if (Math.hypot(a[0] - b[0], a[1] - b[1]) < 29) festoons.push([a[0], 3.42, a[1], b[0], 3.42, b[1]]) } }
  const [tx, tz] = sq(-4.4, 69.5), [mx, mz] = inMarket(MARKET_CHOIR.x, MARKET_CHOIR.z), troupes: Troupe[] = [
    { id: 'carols', kind: 'choir', x: tx, z: tz, h: Math.PI - NG.yaw, sound: 'carol_choir', radius: 62, audience: 22, text: 'Listen to the carols' },
    { id: 'violin', kind: 'violin', x: 797, z: -176, h: 0.85, sound: 'busker_violin', radius: 42, audience: 12, text: 'Listen for a while' },
    { id: 'market', kind: 'choir', x: mx, z: mz, h: Math.PI - marketYaw(-1, 0), sound: 'carol_choir', radius: 46, audience: 15, text: 'Listen to the carols' },
    { id: 'sax', kind: 'sax', x: 1129, z: 527, h: -1.0, sound: 'busker_sax', radius: 44, audience: 6, text: 'Listen for a while' },
    { id: 'leicester', kind: 'brass', x: 319.5, z: -46.8, h: 0, sound: 'handbells', radius: 36, audience: 8, text: 'Listen for a while' },
    { id: 'regent', kind: 'sax', x: -243, z: -29, h: 2.4, sound: 'busker_sax', radius: 38, audience: 5, text: 'Listen for a while' },
    { id: 'bridge', kind: 'violin', x: 2050, z: 326, h: -0.4, sound: 'busker_violin', radius: 40, audience: 4, text: 'Listen for a while' },
  ]
  for (const t of troupes) { const q = w.resolve(t.x, t.z, 1); t.x = q.x; t.z = q.z }
  memo = { c: city, p: { stalls, props, festoons, troupes, screen: screenPath(city) } }; return memo.p
}
/** The curved front the lights of Piccadilly are mounted on: x,z pairs along the wall, left to right as seen from Eros. */
export function screenPath(city: City): number[] {
  const e: number[][] = []
  for (const b of city.buildings) { if (Math.hypot(b.cx, b.cz + 40) > 90) continue; for (const [i0, cnt, type] of b.chains) { if (type !== FRONT) continue; const n = b.p.length / 2; for (let k = 0; k < cnt; k++) { const i = (i0 + k) % n, j = (i + 1) % n, ax = b.p[i * 2]!, az = b.p[i * 2 + 1]!, bx = b.p[j * 2]!, bz = b.p[j * 2 + 1]!, L = Math.hypot(bx - ax, bz - az), mx = (ax + bx) / 2, mz = (az + bz) / 2, d = Math.hypot(mx - 12, mz - 14); if (L > 0.05 && mz < -16 && mx > -45 && mx < 24 && d < 72 && (-(bz - az) * (12 - mx) + (bx - ax) * (14 - mz)) / (L * d) > 0.1) e.push([ax, az, bx, bz]) } } }
  let best: number[] = [], bl = 0
  for (const s of e) { if (e.some((q) => Math.hypot(q[2]! - s[0]!, q[3]! - s[1]!) < 0.3)) continue; const run = [s[0]!, s[1]!]; let c: number[] | undefined = s, len = 0; while (c) { run.push(c[2]!, c[3]!); len += Math.hypot(c[2]! - c[0]!, c[3]! - c[1]!); const q: number[] = c; c = e.find((o) => Math.hypot(o[0]! - q[2]!, o[1]! - q[3]!) < 0.3) } if (len > bl) { bl = len; best = run } }
  // only the part that faces the Circus
  const cut = (p: number[], a: number, b: number) => { const o: number[] = []; let s = 0; for (let i = 0; i + 3 < p.length; i += 2) { const l = Math.hypot(p[i + 2]! - p[i]!, p[i + 3]! - p[i + 1]!), at = (t: number) => o.push(p[i]! + (p[i + 2]! - p[i]!) * t, p[i + 1]! + (p[i + 3]! - p[i + 1]!) * t); if (s <= a && a < s + l) at((a - s) / l); else if (s > a && s < b) at(0); if (s < b && b <= s + l) at((b - s) / l); s += l } return o }
  return bl > 60 ? cut(best, 13, 66) : best
}
const AMBER: [number, number, number] = [1, 0.68, 0.36], BLUE: [number, number, number] = [0.72, 0.82, 1]
/** the carousel in Leicester Square */
export const CAROUSEL = { x: 290.5, z: -21.5, r: 4.3 }
export function siteLights(city: City): DecorLight[] {
  const p = planSites(city), out: DecorLight[] = []
  for (const s of p.stalls) { const c = s.kind === 'cart_chestnut', f = c ? 0.5 : 1.25; out.push({ x: s.x + Math.sin(s.yaw) * f, y: c ? 1.1 : 2.1, z: s.z + Math.cos(s.yaw) * f, i: c ? 6 : 13, c: AMBER }) }
  for (const [ax, y, az, bx, , bz] of p.festoons) out.push({ x: (ax + bx) / 2, y: y - 0.3, z: (az + bz) / 2, i: 5, c: AMBER })
  for (let i = 0; i < 8; i++) { const a = (i / 8) * Math.PI * 2; out.push({ x: CAROUSEL.x + Math.sin(a) * 2.3, y: 3.3, z: CAROUSEL.z + Math.cos(a) * 2.3, i: 11, c: AMBER }, { x: CAROUSEL.x + Math.sin(a) * 5.2, y: 3.2, z: CAROUSEL.z + Math.cos(a) * 5.2, i: 7, c: AMBER }) }
  // inside Covent Garden Market: globe lamps down both halls and the middle avenue (model space, turned like the building)
  for (const lz of [-15.7, 0, 15.7]) for (let lx = -29; lx < 29; lx += 5.8) { const c = Math.cos(0.62134), n = Math.sin(0.62134); out.push({ x: 830.4 + lx * c + lz * n, y: lz ? 4.6 : 3.8, z: -215.7 - lx * n + lz * c, i: lz ? 20 : 12, c: AMBER }) }
  for (const lz of [-33, 33]) for (let lx = -36; lx < 40; lx += 6) { const c = Math.cos(0.62134), n = Math.sin(0.62134); out.push({ x: 830.4 + lx * c + lz * n, y: 3.6, z: -215.7 - lx * n + lz * c, i: 9, c: AMBER }) }
  const s = p.screen; let L = 0; for (let i = 2; i < s.length; i += 2) L += Math.hypot(s[i]! - s[i - 2]!, s[i + 1]! - s[i - 1]!)
  let at = 0; for (let i = 2; i < s.length; i += 2) { const ax = s[i - 2]!, az = s[i - 1]!, ex = s[i]! - ax, ez = s[i + 1]! - az, l = Math.hypot(ex, ez), m = Math.max(1, Math.round(l / 5)); for (let k = 0; k < m; k++) { const t = (k + 0.5) / m; for (const y of [9, 16]) out.push({ x: ax + ex * t - (ez / l) * 2.2, y, z: az + ez * t + (ex / l) * 2.2, i: (150 * l) / m / Math.max(L, 1) * 3, c: (Math.floor((at + l * t) / 9) & 1) ? BLUE : [1, 0.86, 0.8] }) } at += l }
  return out
}
