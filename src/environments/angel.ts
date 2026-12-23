/** An angel drawn in light: feather by feather, strand by strand. Returns points (random order, so any prefix is a valid LOD) and a gauze mesh. */
import { mulberry } from '@/world/random'
type V = [number, number, number]
const add = (a: V, b: V, k = 1): V => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k]
const mix = (a: V, b: V, t: number): V => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]
const bez = (a: V, b: V, c: V, t: number): V => mix(mix(a, b, t), mix(b, c, t), t)
export function buildAngel(seed = 3) {
  const r = mulberry(seed), P: { p: V; c: V; s: number; tw: number }[] = [], gp: number[] = [], gc: number[] = [], gi: number[] = []
  const WARM: V = [1, 0.8, 0.52], WHITE: V = [1, 0.93, 0.82], ICE: V = [0.8, 0.9, 1.1], GOLD: V = [1, 0.66, 0.28]
  const dot = (p: V, c: V, k = 1, s = 0.026, tw = 0.35) => P.push({ p, c: [c[0] * k, c[1] * k, c[2] * k], s: s * (0.8 + r() * 0.5), tw: r() < 0.12 ? 0.95 : tw })
  const line = (f: (t: number) => V, len: number, gap: number, c: V, k = 1, s = 0.026) => { const n = Math.max(2, Math.round(len / gap)); for (let i = 0; i <= n; i++) dot(f(i / n), c, k * (0.75 + r() * 0.5), s) }
  /** a feather: quill curve a-b-c with width w; two edges, a quill and a veil of gauze */
  const feather = (a: V, b: V, c: V, w: number, len: number, col: V, gauze: number, gap: number) => {
    const side = (t: number, e: number): V => { const p = bez(a, b, c, t), q = bez(a, b, c, Math.min(1, t + 0.02)), dx = q[0] - p[0], dy = q[1] - p[1], l = Math.hypot(dx, dy) || 1, k = w * Math.sin(Math.PI * Math.pow(t * 0.92 + 0.08, 0.75)) * e; return [p[0] - (dy / l) * k, p[1] + (dx / l) * k, p[2]] }
    line((t) => side(t, 1), len, gap, col); line((t) => side(t, -1), len, gap, col); line((t) => bez(a, b, c, t), len, gap * 1.6, WHITE, 0.8)
    const n = 7, k = gp.length / 3; for (let i = 0; i <= n; i++) { const t = i / n; for (const e of [1, -1]) { gp.push(...side(t, e)); const g = gauze * (1 - t * 0.55); gc.push(col[0] * g, col[1] * g, col[2] * g) } if (i < n) { const q = k + i * 2; gi.push(q, q + 1, q + 3, q, q + 3, q + 2) } }
  }
  for (const s of [-1, 1]) {
    const bone = (t: number): V => { const a: V = [s * 0.42, 1.2, -0.15], w: V = [s * 3.9, 3.7, -0.9], e: V = [s * 9.4, 2.75, -0.1]; return t < 0.42 ? bez(a, [s * 2.0, 3.3, -0.7], w, t / 0.42) : bez(w, [s * 6.4, 4.1, -0.8], e, (t - 0.42) / 0.58) }
    for (const o of [0, 0.09, 0.18]) line((t) => add(bone(t), [0, o, 0.03]), 10.6, 0.055, WHITE, 1.25, 0.03)
    // primaries fan out, secondaries hang, coverts overlap in front
    for (let i = 0; i < 15; i++) { const f = i / 14, a = bone(0.46 + 0.54 * f), an = -1.36 + f * 1.12, L = 3.3 + 1.7 * Math.sin(f * 2.6) - f * 0.9, d: V = [s * Math.cos(an), Math.sin(an), 0]; const c = add(a, d, L), b = add(mix(a, c, 0.5), [s * 0.36, 0.22, 0.25]); feather(a, b, c, 0.27, L, i % 3 ? WARM : WHITE, 0.17, 0.075) }
    for (let i = 0; i < 13; i++) { const f = i / 12, a = bone(0.05 + 0.44 * f), an = -1.78 + f * 0.42, L = 1.9 + 1.7 * Math.sin(0.35 + f * 1.5), d: V = [s * Math.cos(an), Math.sin(an), 0.05]; const c = add(a, d, L); feather(a, add(mix(a, c, 0.5), [s * 0.2, 0.1, 0.2]), c, 0.25, L, i % 3 ? WARM : ICE, 0.15, 0.08) }
    for (let k = 0; k < 2; k++) for (let i = 0; i < 20; i++) { const f = i / 19, a = add(bone(0.06 + 0.9 * f), [0, -0.02 - k * 0.55, 0.12 + 0.05 * k]), an = -1.6 + f * 0.95, L = (1.05 - k * 0.15) * (0.75 + 0.5 * Math.sin(f * 3)), c = add(a, [s * Math.cos(an), Math.sin(an), 0.05], L); feather(a, add(mix(a, c, 0.5), [s * 0.1, 0.05, 0.1]), c, 0.17, L, k ? WARM : WHITE, 0.2, 0.085) }
    // arms opened in welcome, with falling sleeves
    const sh: V = [s * 0.34, 1.32, 0.05], el: V = [s * 1.0, 0.72, 0.5], ha: V = [s * 1.75, 1.12, 0.95]
    for (const o of [-0.06, 0.06]) line((t) => add(bez(sh, el, ha, t), [0, o, 0]), 1.9, 0.045, WHITE, 1.2)
    for (let i = 0; i < 9; i++) { const f = 0.35 + (0.6 * i) / 8, a = bez(sh, el, ha, f), L = 0.35 + 1.1 * f * f; line((t) => [a[0] + s * 0.12 * t, a[1] - L * t, a[2] - 0.1 * t * t], L, 0.07, WARM, 0.9) }
  }
  // head, hair, halo
  for (let i = 0; i < 90; i++) { const y = 1 - (2 * (i + 0.5)) / 90, a = i * 2.39996, q = Math.sqrt(1 - y * y); dot([Math.cos(a) * q * 0.24, 2.06 + y * 0.31, 0.12 + Math.sin(a) * q * 0.25], WHITE, 1.1, 0.024) }
  for (const s of [-1, 1]) for (let i = 0; i < 4; i++) line((t) => [s * (0.16 + 0.1 * i * 0.5 + 0.22 * t * t), 2.3 - 0.95 * t, -0.02 - i * 0.05], 1, 0.05, GOLD, 0.9)
  line((t) => [Math.cos(t * 6.283) * 0.52, 2.62 + Math.sin(t * 6.283) * 0.12, Math.sin(t * 6.283) * 0.5], 3.2, 0.035, GOLD, 1.7, 0.03)
  // gown: long folds sweeping back like something flying slowly
  const body = (u: number, v: number): V => { const a = u * Math.PI * 2, w = v < 0.16 ? 0.36 + v * 0.3 : v < 0.3 ? 0.41 - (v - 0.16) * 1.0 : 0.27 + Math.pow((v - 0.3) / 0.7, 1.25) * 1.75, fold = 1 + (0.05 + 0.17 * v) * Math.sin(a * 9 + v * 3); return [Math.cos(a) * w * fold * 1.05, 1.5 - v * 6.1, Math.sin(a) * w * fold * 0.62 - 1.6 * v * v] }
  for (let i = 0; i < 54; i++) { const u = i / 54; line((t) => body(u, Math.pow(t, 0.9)), 6.4, 0.105 + 0.03 * r(), i % 4 === 0 ? WHITE : i % 4 === 2 ? ICE : WARM, 0.95) }
  for (const v of [0.02, 0.15, 0.29, 0.31]) line((t) => body(t, v), 2, 0.045, GOLD, 1.3); line((t) => body(t, 0.995), 11, 0.06, WHITE, 1.3, 0.032)
  for (let i = 0; i < 36; i++) for (let j = 0; j < 9; j++) { const k = gp.length / 3; for (const [a, b] of [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]] as const) { gp.push(...body(a / 36, b / 9)); const g = 0.2 - 0.012 * b; gc.push(g, g * 0.84, g * 0.62) } gi.push(k, k + 1, k + 2, k, k + 2, k + 3) }
  for (let i = P.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [P[i], P[j]] = [P[j]!, P[i]!] }
  return { points: { p: P.flatMap((q) => q.p), c: P.flatMap((q) => q.c), a: P.flatMap((q) => [q.s, r(), q.tw]) }, gauze: { position: new Float32Array(gp), color: new Float32Array(gc), index: new Uint32Array(gi) } }
}
