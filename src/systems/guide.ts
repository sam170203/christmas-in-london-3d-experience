import * as THREE from 'three'
import type { PathGraph } from '@/world/graph'
import { bulbGeometry, makeBulbMaterial } from '@/render/bulbs'
import { useStore } from '@/store'
import type { Engine, System } from './engine'
/** "Show me the way": a few warm glints along the pavement ahead, and a dotted line on the map. */
export class Guide implements System {
  route: number[] | null = null; readonly root: THREE.Points; private readonly N = 26; private t = 0; private pos: THREE.BufferAttribute; private goal: { x: number; z: number; name: string } | null = null
  constructor(private g: PathGraph) { const z = new Float32Array(this.N * 3), a = new Float32Array(this.N * 3), c = new Float32Array(this.N * 3); for (let i = 0; i < this.N; i++) { a.set([0.05, (i * 0.13) % 1, 0.55], i * 3); const k = 4.2 * (1 - i / this.N); c.set([k, k * 0.72, k * 0.36], i * 3) } const geo = bulbGeometry({ p: z, c, a }); this.pos = geo.getAttribute('position') as THREE.BufferAttribute; this.root = new THREE.Points(geo, makeBulbMaterial()); this.root.frustumCulled = false; this.root.visible = false }
  to(x: number, z: number, name: string) { this.goal = { x, z, name }; this.t = 0; useStore.getState().set({ target: this.goal }) }
  clear() { this.goal = this.route = null; this.root.visible = false; useStore.getState().set({ target: null }) }
  update(dt: number, e: Engine) {
    const T = this.goal; if (!T) return; const p = e.focus; if (Math.hypot(p.x - T.x, p.z - T.z) < 14) { this.clear(); return }
    this.t -= dt; if (this.t <= 0) { this.t = 1.6; this.route = this.g.route(p.x, p.z, T.x, T.z) } const r = this.route; this.root.visible = !!r && !useStore.getState().riding; if (!r) return
    let i = 2, s = 2.4; const a = this.pos.array as Float32Array; for (let k = 0; k < this.N; k++) { let need = s; i = 2; while (i < r.length - 2) { const l = Math.hypot(r[i]! - r[i - 2]!, r[i + 1]! - r[i - 1]!); if (need <= l) break; need -= l; i += 2 } const l = Math.hypot(r[i]! - r[i - 2]!, r[i + 1]! - r[i - 1]!) || 1, q = Math.min(1, need / l); a[k * 3] = r[i - 2]! + (r[i]! - r[i - 2]!) * q; a[k * 3 + 1] = 0.3 + 0.05 * Math.sin(e.time * 1.7 + k); a[k * 3 + 2] = r[i - 1]! + (r[i + 1]! - r[i - 1]!) * q; s += 1.7 } this.pos.needsUpdate = true
  }
}
