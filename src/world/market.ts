/** Inside Covent Garden Market: where its halls run, what stands in them, and what each shop sells. Pure data, in the building's own axes. */
import type { City } from './city'
export const MARKET = { x: 830.4, z: -215.7, yaw: 0.62134 }
const C = Math.cos(MARKET.yaw), S = Math.sin(MARKET.yaw)
/** the building's axes (x along the halls, z across them) to the city's */
export const inMarket = (x: number, z: number): [number, number] => [MARKET.x + x * C + z * S, MARKET.z - x * S + z * C]
/** yaw of something that looks along (x, z) in the building's axes */
export const marketYaw = (x: number, z: number) => Math.atan2(x, z) + MARKET.yaw
/** is this under one of its roofs? */
export function underMarketRoof(x: number, z: number) { const dx = x - MARKET.x, dz = z - MARKET.z, lx = dx * C - dz * S, lz = dx * S + dz * C; return lx > -39 && lx < 35 && Math.abs(lz) < 31 }
/** the old fruit hall is a double row of stalls, back to back; the other hall is left open for the singers */
export const MARKET_STALLS: { x: number; z: number; face: 1 | -1 }[] = [-26.5, -22.3, -18.1, -13.9, -2.4, 1.8, 6, 10.2, 14.4, 18.6, 22.8].flatMap((x) => ([1, -1] as const).map((face) => ({ x, z: -15.65 + face * 1.25, face })))
export const MARKET_CHOIR = { x: 3, z: 15.65 }
export const MARKET_PROPS: { x: number; z: number; kind: 'table_high' | 'crate_tree' }[] = [
  ...[[-28, 13.4], [-24.5, 17.6], [-20.6, 13.2], [14, 13.3], [17.6, 17.8], [21.4, 13.5], [25, 17.4]].map(([x, z]) => ({ x: x!, z: z!, kind: 'table_high' as const })),
  ...[[4.6, 11.6], [4.6, 19.7], [-31.5, 12.2], [-31.5, 19.2], [-29.4, -15.65], [25.8, -15.65], [-10.6, -15.65], [-5.6, -15.65]].map(([x, z]) => ({ x: x!, z: z!, kind: 'crate_tree' as const })),
]
/** the ways through: an aisle along each row of shops, the avenue in the middle, the cross passage, both ends */
export function marketWalks(): City['walks'] {
  const line = (w: number, ...p: [number, number][]) => { const o: number[] = []; for (let i = 0; i + 1 < p.length; i++) { const [ax, az] = p[i]!, [bx, bz] = p[i + 1]!, n = Math.max(1, Math.round(Math.hypot(bx - ax, bz - az) / 7)); for (let k = i ? 1 : 0; k <= n; k++) o.push(...inMarket(ax + ((bx - ax) * k) / n, az + ((bz - az) * k) / n)) } return { p: o, t: 0, w } }
  // between the columns at either end
  const X0 = -33, X1 = 31.8, A = 10.7, B = 19.9, out: City['walks'] = []
  for (const s of [1, -1]) { for (const z of [A, B]) out.push(line(2.2, [X0, s * z], [-8, s * z], [X1, s * z])); out.push(line(2, [X0, s * A], [-38.5, s * A], [-50, s * 11]), line(2.4, [-38.5, 0], [-38.5, s * A]), line(2.4, [X0, s * A], [X0, s * B]), line(2, [X1, s * A], [X1 + 0.6, s > 0 ? A : -11.6], [46, s > 0 ? A : -11.6])); out.push(line(2, [X1, 0], [X1, s * A], [X1, s * B])); out.push(line(1.6, [-8, 0], [-8, s * A], [-8, s * B], [-8, s * 35.5])) }
  out.push(line(1.6, [-50, 0], [-38.5, 0], [-8, 0], [X1, 0], [46, -0.6])); return out
}
/** window scenes that suit each shop, first choice first */
export const MARKET_WINDOWS: Record<string, number[]> = {
  'Alder & Finch': [26, 1], 'The Candle Room': [15, 25], "Merrow's Tea": [8], 'Pennyfeather Toys': [2], 'Hartwell & Daughter': [6, 1], 'The Paper Star': [21, 18], 'Bramble & Rye': [10], 'Old Piazza Chocolates': [3], 'Wren Knitwear': [13], "Tolliver's Books": [4], 'Marigold Soap Co.': [5], 'The Gilded Pear': [9, 10], 'Fenn & Lark': [16, 1],
  'Copperfield Lane': [17, 25], 'The Spice Drawer': [9, 8], 'Quill & Ink': [21, 4], 'Juniper House': [15, 25], 'Little Bow Bakery': [24, 10], 'Thistle & Thyme': [11], 'Cobbold Clocks': [14, 25], 'The Glove Maker': [7, 13], 'Ivy & Orris': [11, 5], "Larkin's Fudge": [3], 'The Tin Soldier': [2],
}
