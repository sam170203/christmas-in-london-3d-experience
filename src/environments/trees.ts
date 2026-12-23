/** Bare London planes in winter: grown branch by branch, three shapes, three levels of detail. */
import * as THREE from 'three'
import { MeshBuilder } from '@/world/meshBuilder'
import { mulberry } from '@/world/random'
import { patchMaterial } from '@/render/globals'
import { cityUniforms } from '@/render/cityMaterial'
type V = [number, number, number]
export interface Branch { a: V; b: V; ra: number; rb: number; level: number }
export function growTree(seed: number): Branch[] {
  const r = mulberry(seed), out: Branch[] = []
  const grow = (p: V, d: V, len: number, rad: number, level: number) => {
    const n = level < 3 ? 4 : level === 3 ? 3 : 2; let q = p, dir = d, rr = rad
    for (let i = 0; i < n; i++) {
      const wob = level ? 0.24 : 0.07, nd: V = [dir[0] + (r() - 0.5) * wob, dir[1] + (r() - 0.4) * wob + (level > 1 ? 0.03 : 0.05), dir[2] + (r() - 0.5) * wob], l = Math.hypot(...nd); dir = [nd[0] / l, nd[1] / l, nd[2] / l]
      const s = len / n, e: V = [q[0] + dir[0] * s, q[1] + dir[1] * s, q[2] + dir[2] * s], r1 = rr * (level ? 0.8 : 0.9); out.push({ a: q, b: e, ra: rr, rb: r1, level })
      if (level < 4 && (level > 0 || i >= 1)) { const k = level === 0 ? 2 + (i === n - 1 ? 2 : 0) : level === 3 ? (r() < 0.45 ? 2 : 1) : r() < 0.75 ? 2 : 1
        for (let j = 0; j < k; j++) { const a = r() * 6.283, up = level === 0 ? 0.75 : 0.35, sp = level === 0 ? 0.75 : 0.85, u: V = [Math.cos(a) * sp + dir[0] * up, 0.35 + dir[1] * up * (0.6 + r() * 0.5) - (level > 1 ? 0.15 : 0), Math.sin(a) * sp + dir[2] * up], ul = Math.hypot(...u); grow(e, [u[0] / ul, u[1] / ul, u[2] / ul], len * (level === 0 ? 0.62 : 0.58) * (0.75 + r() * 0.5), r1 * (level === 0 ? 0.5 : 0.55), level + 1) } }
      q = e; rr = r1
    }
  }
  grow([0, -0.1, 0], [0, 1, 0], 6.6, 0.24, 0); return out
}
export const TREE_SEEDS = [11, 29, 53]
export function buildTrees() {
  const mat = patchMaterial(new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.9, side: THREE.DoubleSide }), { key: 'bark', uniforms: cityUniforms, surface: '{ vec4 n=texture(uNoise,vWP.xz*0.9+vWP.y*0.23), m=texture(uNoise,vWP.zx*0.31+vWP.y*0.11); diffuseColor.rgb=mix(vec3(0.075,0.066,0.052),vec3(0.21,0.20,0.155),smoothstep(0.45,0.6,m.r*0.6+n.g*0.4)); diffuseColor.rgb*=0.55; }' })
  return TREE_SEEDS.map((seed) => {
    const br = growTree(seed)
    return [4, 4, 3].map((max, lod) => {
      const b = new MeshBuilder()
      let ix = 0; for (const q of br) { if (q.level > max || (lod === 1 && q.level === 4 && ix++ % 2)) continue
        const seg = lod ? (q.level > 2 - (lod - 1) ? 2 : q.level ? 3 : 5) : [8, 5, 4, 3, 2][q.level]!, d: V = [q.b[0] - q.a[0], q.b[1] - q.a[1], q.b[2] - q.a[2]], l = Math.hypot(...d) || 1, w: V = [d[0] / l, d[1] / l, d[2] / l], u: V = Math.abs(w[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0], x: V = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]], xl = Math.hypot(...x); x[0] /= xl; x[1] /= xl; x[2] /= xl; const y: V = [w[1] * x[2] - w[2] * x[1], w[2] * x[0] - w[0] * x[2], w[0] * x[1] - w[1] * x[0]]
        const k0 = b.count, ra = Math.max(q.ra, 0.007), rb = Math.max(q.rb, 0.005), flare = q.level === 0 && q.a[1] < 0 ? 1.45 : 1; for (let i = 0; i <= seg; i++) { const a = (i / seg) * (seg === 2 ? Math.PI : 6.2832), c = Math.cos(a), s = Math.sin(a), nn: V = [x[0] * c + y[0] * s, x[1] * c + y[1] * s, x[2] * c + y[2] * s]; b.vert([q.a[0] + nn[0] * ra * flare, q.a[1] + nn[1] * ra * flare, q.a[2] + nn[2] * ra * flare], nn, [0, 0], 0); b.vert([q.b[0] + nn[0] * rb, q.b[1] + nn[1] * rb, q.b[2] + nn[2] * rb], nn, [0, 1], 0); if (i < seg) { const k = k0 + i * 2; b.i.push(k, k + 2, k + 3, k, k + 3, k + 1) } }
      }
      const m = b.build(), g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(m.position, 3)); g.setAttribute('normal', new THREE.BufferAttribute(m.normal, 4, true)); g.setIndex(new THREE.BufferAttribute(m.index, 1))
      return [{ geo: g, mat, local: new THREE.Matrix4() }]
    })
  })
}
