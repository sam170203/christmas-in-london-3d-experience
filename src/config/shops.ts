/**
 * The shops. Order matters: a shop's place in the list is its lettering in public/textures/signs.webp.
 * `windows` = numbers of the window scenes (win_01, win_02 ... in public/textures/windows), `board` = colour behind the name.
 */
export interface ShopDef { name: string; windows: number[]; board: number }
export const SHOPS: ShopDef[] = [
  { name: "Pemberton & Vale", windows: [1, 26, 16], board: 0x0b1626 },
  { name: "Marlow & Finch", windows: [26, 1, 13], board: 0x17211c },
  { name: "Hawthorne Lane", windows: [28, 18], board: 0x1c1b1a },
  { name: "Isolde Wren", windows: [26, 19, 1], board: 0x2a1a20 },
  { name: "Kestrel Row", windows: [27], board: 0x101215 },
  { name: "Tamsin & Blythe", windows: [27, 28], board: 0x413e3a },
  { name: "Fenella Ashby", windows: [13, 26], board: 0x2c2a26 },
  { name: "Loom & Lantern", windows: [13], board: 0x3a2a22 },
  { name: "Hartley's Toys", windows: [2], board: 0x7a0f16 },
  { name: "The Tin Soldier", windows: [2], board: 0x12305e },
  { name: "Ashcombe & Rye", windows: [3], board: 0x2a130c },
  { name: "Delafield", windows: [3], board: 0x3a0f1c },
  { name: "Whitlock & Daughters", windows: [4], board: 0x14281e },
  { name: "Candlewick Books", windows: [4, 21], board: 0x1b2438 },
  { name: "Rosalind Thorne", windows: [5], board: 0x6d3f45 },
  { name: "Maison Everleigh", windows: [5], board: 0x1a1416 },
  { name: "Larkspur & Sons", windows: [6], board: 0x0a1230 },
  { name: "Orrin Vale", windows: [6], board: 0x101a2c },
  { name: "Thistlewood Hatters", windows: [7], board: 0x3b1418 },
  { name: "Briar & Glove", windows: [7], board: 0x1d2a22 },
  { name: "Quillfeather Tea Co.", windows: [8], board: 0x123a34 },
  { name: "Singleton & Brae", windows: [8], board: 0x22313a },
  { name: "Pennywhistle & Rind", windows: [9], board: 0x1c2f4a },
  { name: "The Larder Room", windows: [9], board: 0x33402e },
  { name: "Butterwick Patisserie", windows: [10, 24], board: 0x4b6a72 },
  { name: "Clementine Bakehouse", windows: [10, 24], board: 0x7a3a1c },
  { name: "Fern & Hellebore", windows: [11], board: 0x24392c },
  { name: "Posy Whitlow", windows: [11], board: 0x55434c },
  { name: "Everard Gaunt", windows: [12], board: 0x12201c },
  { name: "Tidewell & Crane", windows: [14], board: 0x3a2114 },
  { name: "Paddlefoot", windows: [14, 28], board: 0x1a1c20 },
  { name: "Hearth & Holly", windows: [15], board: 0x2f3d38 },
  { name: "Meridew Home", windows: [15], board: 0x3f3d3a },
  { name: "Pirouette", windows: [19], board: 0x7b5560 },
  { name: "Cadenza & Co.", windows: [20], board: 0x2a1510 },
  { name: "Inkling & Quire", windows: [21, 17], board: 0x1e2b45 },
  { name: "Bartholomew Cork", windows: [29], board: 0x3a0d18 },
  { name: "The Gilded Stag", windows: [22], board: 0x16251c },
  { name: "The Lamplighter", windows: [22], board: 0x2a1010 },
  { name: "The Robin & Crown", windows: [22], board: 0x0f1e30 },
  { name: "Juniper & Thyme", windows: [23], board: 0x202a26 },
  { name: "Osteria Bellwether", windows: [23], board: 0x3a1512 },
  { name: "The Copper Kettle", windows: [24, 25], board: 0x1f3a33 },
  { name: "Milk & Marmalade", windows: [25, 24], board: 0x8a4a1e },
  { name: "Winterbourne", windows: [16, 17, 18], board: 0x0e1f1a },
  { name: "Trevanion", windows: [16, 1, 6], board: 0x16161a },
  { name: "juno & otto", windows: [27], board: 0xc0392b },
  { name: "Dapple", windows: [28, 5], board: 0x3c3632 },
]
export type ShopTag = 'luxury' | 'highstreet' | 'food' | 'cafe' | 'restaurant' | 'pub' | 'toy' | 'book' | 'gift'
/** which shops belong to which trade, and the light their windows throw on the pavement (linear RGB) */
export interface ShopKind { shops: number[]; glow: [number, number, number] }
const W: [number, number, number] = [1, 0.74, 0.45]
export const SHOP_KINDS: Record<ShopTag, ShopKind> = {
  luxury: { shops: [0, 1, 3, 6, 10, 11, 14, 15, 16, 17, 18, 19, 28, 29, 33, 44, 45, 44, 45, 0], glow: W },
  toy: { shops: [8, 9], glow: W }, book: { shops: [12, 13, 35], glow: W }, gift: { shops: [7, 20, 21, 26, 27, 31, 32, 34, 35], glow: W },
  food: { shops: [10, 20, 21, 22, 23, 24, 25, 36], glow: W }, cafe: { shops: [24, 25, 42, 43], glow: W }, restaurant: { shops: [40, 41], glow: W }, pub: { shops: [37, 38, 39], glow: W },
  highstreet: { shops: [2, 4, 5, 30, 31, 46, 47], glow: [1, 0.86, 0.68] },
}
/** Probability mix of shops per street. */
export const STREET_MIX: Record<string, [ShopTag, number][]> = {
  'Regent Street': [['luxury', 0.66], ['gift', 0.12], ['toy', 0.08], ['cafe', 0.04], ['food', 0.07], ['highstreet', 0.03]],
  'Oxford Street': [['highstreet', 0.52], ['luxury', 0.24], ['gift', 0.1], ['cafe', 0.07], ['food', 0.07]],
  Piccadilly: [['luxury', 0.45], ['food', 0.15], ['book', 0.15], ['cafe', 0.15], ['restaurant', 0.1]],
  'Carnaby Street': [['highstreet', 0.5], ['luxury', 0.3], ['cafe', 0.1], ['pub', 0.1]],
  'Covent Garden': [['luxury', 0.23], ['gift', 0.12], ['cafe', 0.2], ['restaurant', 0.2], ['food', 0.15], ['toy', 0.05], ['pub', 0.05]],
  'Leicester Square': [['restaurant', 0.4], ['cafe', 0.2], ['food', 0.2], ['highstreet', 0.2]],
  'Charing Cross Road': [['book', 0.45], ['cafe', 0.2], ['restaurant', 0.2], ['pub', 0.15]],
  'Cecil Court': [['book', 1]],
  Strand: [['restaurant', 0.2], ['cafe', 0.2], ['highstreet', 0.25], ['luxury', 0.2], ['pub', 0.1], ['food', 0.05]],
  default: [['restaurant', 0.22], ['cafe', 0.2], ['luxury', 0.2], ['pub', 0.1], ['food', 0.12], ['book', 0.06], ['highstreet', 0.1]],
}
/** Paint colours for timber shopfronts and doors (sRGB hex), deep heritage shades. */
export const PAINTS = [0x14251f, 0x101c2c, 0x2a0f14, 0x0d0e10, 0x1d2a22, 0x23312f, 0x2b1a12, 0x37312a, 0x0f2a33, 0x4a1418, 0x1b1b22, 0xd8d2c2, 0x5b6b62, 0x16302a]
