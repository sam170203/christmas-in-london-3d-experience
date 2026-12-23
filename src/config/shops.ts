/**
 * What the shops are. `windows` = diorama ids (public/textures/windows), `signs` = sign atlas ids,
 * `glow` = linear RGB light the window throws on the pavement.
 */
export type ShopTag = 'luxury' | 'highstreet' | 'food' | 'cafe' | 'restaurant' | 'pub' | 'toy' | 'book'
export interface ShopKind { tag: ShopTag; windows: number[]; signs: number[]; glow: [number, number, number] }
const range = (a: number, b: number) => Array.from({ length: b - a }, (_, i) => a + i)
const W: [number, number, number] = [1, 0.72, 0.42]
export const SHOP_KINDS: Record<ShopTag, ShopKind> = {
  luxury: { tag: 'luxury', windows: range(0, 14), signs: range(0, 18), glow: W },
  toy: { tag: 'toy', windows: [1], signs: [18, 19, 20], glow: W },
  book: { tag: 'book', windows: [3], signs: [21, 22, 23], glow: W },
  food: { tag: 'food', windows: [2, 7, 8, 9], signs: range(24, 30), glow: W },
  cafe: { tag: 'cafe', windows: [23, 24], signs: range(30, 36), glow: W },
  restaurant: { tag: 'restaurant', windows: [22], signs: range(36, 40), glow: W },
  pub: { tag: 'pub', windows: [21], signs: range(40, 43), glow: W },
  highstreet: { tag: 'highstreet', windows: [25, 26, 27], signs: range(43, 48), glow: [1, 0.86, 0.68] },
}
/** Probability mix of shops per street. */
export const STREET_MIX: Record<string, [ShopTag, number][]> = {
  'Regent Street': [['luxury', 0.78], ['toy', 0.06], ['cafe', 0.05], ['food', 0.06], ['highstreet', 0.05]],
  'Oxford Street': [['highstreet', 0.68], ['luxury', 0.2], ['cafe', 0.07], ['food', 0.05]],
  Piccadilly: [['luxury', 0.45], ['food', 0.15], ['book', 0.15], ['cafe', 0.15], ['restaurant', 0.1]],
  'Carnaby Street': [['highstreet', 0.5], ['luxury', 0.3], ['cafe', 0.1], ['pub', 0.1]],
  'Covent Garden': [['luxury', 0.35], ['cafe', 0.2], ['restaurant', 0.2], ['food', 0.15], ['toy', 0.05], ['pub', 0.05]],
  'Leicester Square': [['restaurant', 0.4], ['cafe', 0.2], ['food', 0.2], ['highstreet', 0.2]],
  'Charing Cross Road': [['book', 0.45], ['cafe', 0.2], ['restaurant', 0.2], ['pub', 0.15]],
  'Cecil Court': [['book', 1]],
  Strand: [['restaurant', 0.2], ['cafe', 0.2], ['highstreet', 0.25], ['luxury', 0.2], ['pub', 0.1], ['food', 0.05]],
  default: [['restaurant', 0.22], ['cafe', 0.2], ['luxury', 0.2], ['pub', 0.1], ['food', 0.12], ['book', 0.06], ['highstreet', 0.1]],
}
/** Paint colours for timber shopfronts and doors (sRGB hex), deep heritage shades. */
export const PAINTS = [0x14251f, 0x101c2c, 0x2a0f14, 0x0d0e10, 0x1d2a22, 0x23312f, 0x2b1a12, 0x37312a, 0x0f2a33, 0x4a1418, 0x1b1b22, 0xd8d2c2, 0x5b6b62, 0x16302a]
export const FASCIAS = [0x0b0b0c, 0x111820, 0x0e1a16, 0x1c1210, 0x16161a, 0x202020]
