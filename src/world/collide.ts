/** 2D collision for people, cameras and vehicles: line walls in a grid plus round obstacles. */
export interface Hit { d: number; nx: number; nz: number }
export class CollisionWorld {
  private seg: number[] = []; private grid = new Map<number, number[]>(); private circ: number[] = []; private cgrid = new Map<number, number[]>()
  constructor(private S = 8) {}
  private key(i: number, j: number) { return (i + 2048) * 8192 + j + 2048 }
  /** wall from a to b, solid from both sides, up to height h */
  addSegment(ax: number, az: number, bx: number, bz: number, h = 99) {
    const k = this.seg.length; this.seg.push(ax, az, bx, bz, h); const L = Math.hypot(bx - ax, bz - az), n = Math.max(1, Math.ceil(L / (this.S * 0.5))); let last = NaN
    for (let q = 0; q <= n; q++) { const c = this.key(Math.floor((ax + ((bx - ax) * q) / n) / this.S), Math.floor((az + ((bz - az) * q) / n) / this.S)); if (c !== last) { const l = this.grid.get(c); if (l) { if (l[l.length - 1] !== k) l.push(k) } else this.grid.set(c, [k]) } last = c }
  }
  addRing(p: ArrayLike<number>, scale = 1, h = 99) { const n = p.length; for (let i = 0; i < n; i += 2) this.addSegment(p[i]! * scale, p[i + 1]! * scale, p[(i + 2) % n]! * scale, p[(i + 3) % n]! * scale, h) }
  addCircle(x: number, z: number, r: number, h = 3) { const k = this.circ.length; this.circ.push(x, z, r, h); const c = this.key(Math.floor(x / this.S), Math.floor(z / this.S)), l = this.cgrid.get(c); if (l) l.push(k); else this.cgrid.set(c, [k]) }
  /** push a disc out of everything it touches; returns the corrected position and the last contact normal */
  resolve(x: number, z: number, r: number, y = 0): { x: number; z: number; hit: Hit | null } {
    let hit: Hit | null = null; const S = this.S
    for (let it = 0; it < 4; it++) {
      let any = false; const i0 = Math.floor((x - r) / S), i1 = Math.floor((x + r) / S), j0 = Math.floor((z - r) / S), j1 = Math.floor((z + r) / S)
      for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) for (const k of this.grid.get(this.key(i, j)) ?? []) {
        if (this.seg[k + 4]! < y) continue
        const ax = this.seg[k]!, az = this.seg[k + 1]!, ex = this.seg[k + 2]! - ax, ez = this.seg[k + 3]! - az, t = Math.max(0, Math.min(1, ((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez || 1))), dx = x - ax - ex * t, dz = z - az - ez * t, d = Math.hypot(dx, dz)
        if (d >= r || d < 1e-6) continue; const nx = dx / d, nz = dz / d; x += nx * (r - d + 1e-4); z += nz * (r - d + 1e-4); hit = { d: r - d, nx, nz }; any = true
      }
      for (let i = i0 - 1; i <= i1 + 1; i++) for (let j = j0 - 1; j <= j1 + 1; j++) for (const k of this.cgrid.get(this.key(i, j)) ?? []) {
        if (this.circ[k + 3]! < y) continue; const dx = x - this.circ[k]!, dz = z - this.circ[k + 1]!, R = r + this.circ[k + 2]!, d = Math.hypot(dx, dz); if (d >= R || d < 1e-6) continue
        const nx = dx / d, nz = dz / d; x += nx * (R - d + 1e-4); z += nz * (R - d + 1e-4); hit = { d: R - d, nx, nz }; any = true
      }
      if (!any) break
    }
    return { x, z, hit }
  }
  /** move a disc in small steps so nothing is ever skipped through */
  sweep(x: number, z: number, dx: number, dz: number, r: number, y = 0): { x: number; z: number; hit: Hit | null } {
    const n = Math.max(1, Math.ceil(Math.hypot(dx, dz) / (r * 0.5))); let hit: Hit | null = null
    for (let i = 0; i < n; i++) { const q = this.resolve(x + dx / n, z + dz / n, r, y); x = q.x; z = q.z; hit = q.hit ?? hit }
    return { x, z, hit }
  }
  /** distance along a ray to the first wall at least minH high (not round obstacles), or max */
  ray(x: number, z: number, dx: number, dz: number, max: number, minH = 0): number {
    let best = max; const S = this.S, seen = new Set<number>()
    for (let s = 0; s <= Math.min(best + S, max + S); s += S * 0.5) { const i = Math.floor((x + dx * s) / S), j = Math.floor((z + dz * s) / S)
      for (let a = -1; a <= 1; a++) for (let c = -1; c <= 1; c++) for (const k of this.grid.get(this.key(i + a, j + c)) ?? []) { if (seen.has(k)) continue; seen.add(k); if (this.seg[k + 4]! < minH) continue; const ax = this.seg[k]!, az = this.seg[k + 1]!, ex = this.seg[k + 2]! - ax, ez = this.seg[k + 3]! - az, den = dx * ez - dz * ex; if (Math.abs(den) < 1e-9) continue; const t = ((ax - x) * ez - (az - z) * ex) / den, u = ((ax - x) * dz - (az - z) * dx) / den; if (u >= 0 && u <= 1 && t > 0 && t < best) best = t } }
    return best
  }
}
export function pointInRing(p: ArrayLike<number>, x: number, z: number, scale = 1): boolean {
  let c = false; for (let i = 0, n = p.length, j = n - 2; i < n; j = i, i += 2) { const xi = p[i]! * scale, zi = p[i + 1]! * scale, xj = p[j]! * scale, zj = p[j + 1]! * scale; if (zi > z !== zj > z && x < ((xj - xi) * (z - zi)) / (zj - zi) + xi) c = !c } return c
}
