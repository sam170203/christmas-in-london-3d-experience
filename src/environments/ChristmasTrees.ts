import * as THREE from 'three'
import type { BigTree } from '@/world/decor'
import { mulberry } from '@/world/random'
import { patchMaterial } from '@/render/globals'
import { bulbGeometry, makeBulbMaterial } from '@/render/bulbs'
import type { CollisionWorld } from '@/world/collide'

/** one spruce bough: a twig along +z with side twigs, every needle its own sliver */
function bough(seed: number, twigs: number, needles: number, wide: number): THREE.BufferGeometry {
  const r = mulberry(seed), p: number[] = [], n: number[] = [], c: number[] = []
  const twig = (o: THREE.Vector3, d: THREE.Vector3, len: number, count: number) => {
    const side = new THREE.Vector3().crossVectors(d, new THREE.Vector3(0, 1, 0)).normalize(), up = new THREE.Vector3().crossVectors(side, d).normalize()
    for (let i = 0; i < count; i++) {
      const t = (i + r() * 0.6) / count, a = r() * 6.283, base = o.clone().addScaledVector(d, len * t).addScaledVector(up, -0.12 * len * t * t), out = side.clone().multiplyScalar(Math.cos(a)).addScaledVector(up, Math.sin(a) * 0.75 + 0.15).addScaledVector(d, 0.95).normalize(), L = (0.065 + 0.045 * r()) * (1 - t * 0.35) * wide, w = side.clone().multiplyScalar(Math.sin(a)).addScaledVector(up, -Math.cos(a)).multiplyScalar(0.0065 * wide * wide), tip = base.clone().addScaledVector(out, L), nn = out.clone().multiplyScalar(0.35).addScaledVector(up, 0.8).normalize()
      p.push(...base.clone().add(w).toArray(), ...base.clone().sub(w).toArray(), ...tip.toArray()); for (let k = 0; k < 3; k++) n.push(...nn.toArray()); const s = 0.35 + 0.5 * t + 0.15 * r(); c.push(s * 0.55, s * 0.55, s * 0.55, s * 0.55, s * 0.55, s * 0.55, s * 1.25, s * 1.25, s * 1.25)
    }
  }
  const z = new THREE.Vector3(0, 0, 1); twig(new THREE.Vector3(), z, 1, Math.round(needles * 1.6))
  for (let i = 0; i < twigs; i++) { const t = 0.12 + (0.82 * i) / twigs, s = i % 2 ? 1 : -1, L = 0.52 * (1 - t * 0.72); twig(new THREE.Vector3(0, -0.12 * t * t, t), new THREE.Vector3(s * 0.8, (r() - 0.55) * 0.25, 0.62).normalize(), L, Math.round(needles * (0.4 + L))) }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); return g
}
/** the shaded inside of the tree: ragged, nearly black, so nothing shows through */
function core(h: number, y0: number, prof: (f: number) => number, r: () => number): THREE.BufferGeometry {
  const p: number[] = [], ix: number[] = [], rows = 34, cols = 26; for (let j = 0; j <= rows; j++) for (let i = 0; i <= cols; i++) { const f = j / rows, a = (i / cols) * Math.PI * 2, k = (j % 2 ? 0.80 : 0.66) * (i === cols ? 0 : 1) * (0.9 + 0.2 * r()), R = i === cols ? 0 : prof(Math.min(0.995, f)) * k; p.push(Math.sin(a) * R, y0 + f * (h - y0 - 0.7) - R * (0.24 + (j % 2 ? 0.1 : 0)), Math.cos(a) * R) }
  for (let j = 0; j <= rows; j++) for (let k = 0; k < 3; k++) p[(j * (cols + 1) + cols) * 3 + k] = p[j * (cols + 1) * 3 + k]!
  for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) { const a = j * (cols + 1) + i, b = a + cols + 1; ix.push(a, a + 1, b, b, a + 1, b + 1) } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); g.computeVertexNormals(); return g
}
interface T { near: THREE.Object3D; far: THREE.Object3D; x: number; z: number }
/** The great trees: spruce boughs, ornaments and a few thousand lights each. */
export class ChristmasTrees {
  readonly root = new THREE.Group(); private ts: T[] = []; private bulbs = makeBulbMaterial()
  constructor(trees: BigTree[], world: CollisionWorld) {
    this.root.name = 'christmas trees'
    const needle = patchMaterial(new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: 0.6 }), { key: 'needle', surface: 'diffuseColor.rgb*=vec3(0.030,0.062,0.030);' })
    const bark = patchMaterial(new THREE.MeshStandardMaterial({ color: 0x2a1d14, roughness: 0.95 }), { key: 'model' }), planter = patchMaterial(new THREE.MeshStandardMaterial({ color: 0x16211b, roughness: 0.4 }), { key: 'model' })
    const dark = patchMaterial(new THREE.MeshStandardMaterial({ color: 0x0b140b, roughness: 1, side: THREE.DoubleSide }), { key: 'model' })
    const g0 = bough(1, 15, 26, 1), g1 = bough(2, 8, 9, 1.75), ball = new THREE.SphereGeometry(1, 14, 10)
    const glass = (color: number, rough = 0.12) => patchMaterial(new THREE.MeshStandardMaterial({ color, metalness: 0.95, roughness: rough, envMapIntensity: 2.2 }), { key: 'model' })
    for (const t of trees) {
      const r = mulberry(Math.round(t.x * 7 + t.z)), g = new THREE.Group(); g.position.set(t.x, 0.12, t.z); const y0 = t.h * 0.075 + 0.5, prof = (f: number) => t.r * Math.pow(1 - f, 0.86) + 0.12, n = Math.round(t.h * t.r * 13), M = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(0, 0, 0, 'YXZ')
      const near = new THREE.InstancedMesh(g0, needle, n), far = new THREE.InstancedMesh(g1, needle, n)
      for (let i = 0; i < n; i++) {
        // denser near the skin: each bough starts part-way out along an invisible limb
        const f = 1 - Math.sqrt(1 - (i + 0.5) / n), y = y0 + f * (t.h - y0 - 0.5), R = prof(f), a = i * 2.39996 + r() * 0.3, len = Math.min(R, 0.9 + 1.0 * r()) * (0.8 + 0.35 * r()), start = Math.max(0, (R - len) * (r() < 0.62 ? 1 : 0.55 * r())), droop = 0.16 + 0.26 * (1 - f) + (r() - 0.5) * 0.22
        e.set(droop, a, (r() - 0.5) * 0.5); M.compose(new THREE.Vector3(Math.sin(a) * start, y - start * 0.22, Math.cos(a) * start), q.setFromEuler(e), new THREE.Vector3(len * (0.9 + 0.3 * r()), len, len)); near.setMatrixAt(i, M); far.setMatrixAt(i, M)
      }
      near.computeBoundingSphere(); far.computeBoundingSphere()
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.05, t.h * 0.014 + 0.08, t.h - 0.6, 10), bark); trunk.position.y = t.h / 2; const pot = new THREE.Mesh(new THREE.CylinderGeometry(t.r * 0.42, t.r * 0.46, y0 * 0.62, 28), planter); pot.position.y = y0 * 0.31; const heart = new THREE.Mesh(core(t.h, y0, prof, r), dark); g.add(trunk, pot, near, far, heart)
      const P: number[] = [], C: number[] = [], A: number[] = [], dot = (x: number, y: number, z: number, c: number[], k: number, s: number, tw: number) => { P.push(t.x + x, y + 0.12, t.z + z); C.push(c[0]! * k, c[1]! * k, c[2]! * k); A.push(s, r(), tw) }
      const W = [1, 0.74, 0.42], N = [1, 0.92, 0.8]
      if (t.style === 'trafalgar') { const lines = 26; for (let i = 0; i < lines; i++) { const a = (i / lines) * 6.283; for (let y = y0 * 0.9; y < t.h - 0.6; y += 0.34) { const f = (y - y0) / (t.h - y0), R = prof(Math.max(0, f)) + 0.1; dot(Math.sin(a) * R, y, Math.cos(a) * R, N, 17, 0.042, 0.12) } } }
      else { const m = Math.round(t.h * t.r * 34); for (let i = 0; i < m; i++) { const f = 1 - Math.sqrt(1 - r()), a = i * 2.39996 + r(), R = prof(f) * (0.82 + 0.2 * r()); dot(Math.sin(a) * R, y0 + f * (t.h - y0 - 0.4) - R * 0.14, Math.cos(a) * R, t.style === 'white' ? N : r() < 0.86 ? W : N, 9.5, 0.03, r() < 0.2 ? 0.9 : 0.3) } }
      if (t.style !== 'trafalgar') {
        const kinds: [THREE.Material, number, number][] = t.style === 'warm' ? [[glass(0xc8962e), 90, 0.16], [glass(0x8c0f14), 90, 0.17], [glass(0xd9c7a0, 0.35), 50, 0.12]] : [[glass(0xaebfd4), 90, 0.13], [glass(0x2a4b8c), 50, 0.14]]
        for (const [m, cnt, s] of kinds) { const im = new THREE.InstancedMesh(ball, m, cnt); for (let i = 0; i < cnt; i++) { const f = (1 - Math.sqrt(1 - r())) * 0.93, a = r() * 6.283, R = prof(f) * 0.98, k = s * (0.75 + 0.6 * r()); M.makeScale(k, k * 1.05, k).setPosition(Math.sin(a) * R, y0 + f * (t.h - y0 - 0.6) - R * 0.2, Math.cos(a) * R); im.setMatrixAt(i, M) } im.computeBoundingSphere(); g.add(im) }
      }
      // the star
      const sh = new THREE.Shape(), k = t.h * 0.034; for (let i = 0; i < 10; i++) { const a = (i / 10) * 6.283, R = i % 2 ? k * 0.42 : k; if (i) sh.lineTo(Math.sin(a) * R, Math.cos(a) * R); else sh.moveTo(0, k) } const sg = new THREE.ExtrudeGeometry(sh, { depth: k * 0.16, bevelEnabled: true, bevelSize: k * 0.05, bevelThickness: k * 0.12, bevelSegments: 1 }); sg.translate(0, 0, -k * 0.08); const star = new THREE.Mesh(sg, new THREE.MeshBasicMaterial({ color: new THREE.Color(5.5, 4.2, 2.4) })); star.position.y = t.h + k * 0.5; star.rotation.y = 0.3; g.add(star)
      for (let i = 0; i < 40; i++) { const a = r() * 6.283, b = r() * 6.283, R = k * (0.6 + r()); dot(Math.sin(a) * Math.cos(b) * R, t.h + k * 0.5 + Math.sin(b) * R, Math.cos(a) * Math.cos(b) * R * 0.4, N, 5, 0.025, 0.95) }
      const pts = new THREE.Points(bulbGeometry({ p: P, c: C, a: A }), this.bulbs); this.root.add(g, pts); g.updateMatrixWorld(true); this.ts.push({ near, far, x: t.x, z: t.z }); world.addCircle(t.x, t.z, t.r * 0.62, 99)
    }
  }
  update(p: THREE.Vector3) { for (const t of this.ts) { const near = Math.hypot(t.x - p.x, t.z - p.z) < 26; t.near.visible = near; t.far.visible = !near } }
}
