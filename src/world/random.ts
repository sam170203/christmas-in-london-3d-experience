/** Small deterministic random helpers shared by layout, tools and shaders (see HASH_GLSL). */
export type Rand = () => number
export function mulberry(seed: number): Rand {
  let a = (seed | 0) + 0x6d2b79f5
  return () => {
    a = (a + 0x6d2b79f5) | 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}
/** Integer hash with an exact GLSL twin, so near and far facades light the same windows. */
export function hash3(a: number, b: number, c: number): number {
  let h = (Math.imul(a, 0x9e3779b1) ^ Math.imul(b, 0x85ebca77) ^ Math.imul(c, 0xc2b2ae3d)) >>> 0
  h ^= h >>> 15; h = Math.imul(h, 0x2c1b3c6d) >>> 0; h ^= h >>> 12; h = Math.imul(h, 0x297a2d39) >>> 0; h ^= h >>> 15
  return (h >>> 0) / 4294967296
}
export const HASH_GLSL = /* glsl */ `
float hash3(int a,int b,int c){
  uint h=uint(a)*0x9e3779b1u ^ uint(b)*0x85ebca77u ^ uint(c)*0xc2b2ae3du;
  h^=h>>15; h*=0x2c1b3c6du; h^=h>>12; h*=0x297a2d39u; h^=h>>15;
  return float(h)/4294967296.0;
}`
export const pick = <T,>(r: number, a: readonly T[]): T => a[Math.min(a.length - 1, Math.floor(r * a.length))]!
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t
export const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x)
