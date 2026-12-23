import type * as THREE from 'three'
import { TITLE_SHOTS } from '@/config/views'
import type { Engine } from './engine'
/** The slow walk behind the title. It breathes a little, turns back before it arrives, and never cuts. */
export class TitleCamera {
  private t = 0
  constructor(e: Engine) { const p = TITLE_SHOTS[0]!; e.player.place(p.b[0], p.b[2] - 6, -0.38) }
  step = (dt: number, c: THREE.PerspectiveCamera) => { this.t += dt; const S = TITLE_SHOTS[0]!, k = 0.5 - 0.5 * Math.cos((this.t / S.s) * Math.PI), m = (a: number, b: number) => a + (b - a) * k; c.position.set(m(S.a[0], S.b[0]), m(S.a[1], S.b[1]) + Math.sin(this.t * 0.5) * 0.012, m(S.a[2], S.b[2])); c.fov = c.aspect < 1 ? S.fov * 1.35 : S.fov; c.updateProjectionMatrix(); c.lookAt(m(S.la[0], S.lb[0]), m(S.la[1], S.lb[1]) + Math.sin(this.t * 0.31) * 0.05, m(S.la[2], S.lb[2])); c.updateMatrixWorld() }
}
