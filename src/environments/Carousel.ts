import * as THREE from 'three'
import { loadModel } from '@/render/models'
import { dressModel } from '@/render/tri'
import { useStore } from '@/store'
import { CAROUSEL } from '@/world/sites'
import type { Engine, System } from '@/systems/engine'
/** The old gallopers in Leicester Square. Always turning; hop on whenever you like. */
const TURN = -0.42, FLOOR = 0.12, TAKEN = [2, 4, 5, 8, 9, 12, 14, 15]
export class Carousel implements System {
  root = new THREE.Group(); private a = 0; private near: THREE.Object3D; private far: THREE.Object3D; private spins: THREE.Object3D[] = []; private seats: THREE.Vector3[] = []; private mine = -1; private view = 0; private lookX = 0; private lookY = 0; private t = 0
  private constructor(near: THREE.Object3D, far: THREE.Object3D) {
    this.near = near; this.far = far; this.root.add(near, far); this.root.position.set(CAROUSEL.x, FLOOR, CAROUSEL.z)
    for (const o of [near, far]) o.traverse((n) => { if (n.name === 'spin') this.spins.push(n) }); for (let i = 1; i <= 16; i++) { const s = near.getObjectByName('seat_' + i); if (s) this.seats.push(s.position.clone()) }
  }
  static async make(base: string) { const [a, b] = await Promise.all(['carousel.glb', 'carousel.lod1.glb'].map((f) => loadModel(base + 'models/vehicles/' + f))); return new Carousel(dressModel(a!.scene), dressModel(b!.scene)) }
  /** where a seat is now, and which way its horse faces */
  private seat(i: number) { const s = this.seats[i]!, c = Math.cos(this.a), n = Math.sin(this.a), x = s.x * c + s.z * n, z = -s.x * n + s.z * c; return { x: CAROUSEL.x + x, y: FLOOR + s.y, z: CAROUSEL.z + z, h: Math.atan2(-z, -x), ox: x, oz: z, r: Math.hypot(x, z) } }
  update(dt: number, e: Engine) {
    this.a = (this.a + dt * TURN) % (Math.PI * 2); const d = Math.hypot(e.camera.position.x - CAROUSEL.x, e.camera.position.z - CAROUSEL.z); this.root.visible = d < 260 && !e.indoors; if (!this.root.visible) return
    const close = d < (e.qn === 'low' ? 13 : 24); this.near.visible = close; this.far.visible = !close; for (const s of this.spins) s.rotation.y = this.a; if (d > 45) return
    for (const i of this.mine >= 0 ? [...TAKEN.filter((k) => k !== this.mine), this.mine] : TAKEN) { if (!this.seats[i]) continue; const s = this.seat(i), me = i === this.mine; if (me && this.view === 1) continue; e.sitters.push({ id: 9e6 + i, x: s.x, y: s.y - 0.45, z: s.z, h: s.h, clip: 'sit', ...(me ? { me } : {}) }) }
  }
  board(e: Engine) {
    if (e.ride || !this.seats.length) return; const p = e.player.pos; let best = 0, bd = 1e9; for (let i = 0; i < this.seats.length; i++) { if (TAKEN.includes(i) || Math.hypot(this.seats[i]!.x, this.seats[i]!.z) < 2.6) continue; const s = this.seat(i), q = Math.hypot(s.x - p.x, s.z - p.z); if (q < bd) { bd = q; best = i } }
    const back = { x: p.x, z: p.z }, was = useStore.getState().view, set = useStore.getState().set; this.mine = best; this.view = 0; this.lookX = this.lookY = this.t = 0; e.glide(1.6); e.sound.play('sleigh_bells', p.x, p.z, 0.6); set({ seated: true, prompt: null })
    const leave = () => { this.mine = -1; set({ seated: false, view: was }) }
    e.ride = { still: true, focus: new THREE.Vector3(CAROUSEL.x, 0, CAROUSEL.z), leave,
      update: (dt) => { this.t += dt; const I = e.input, [lx, ly] = I.takeLook(), k = 0.0022 * useStore.getState().settings.sensitivity; this.lookX += lx * k; this.lookY = Math.max(-0.7, Math.min(0.7, this.lookY - ly * k)); if (I.hit('KeyC')) { this.view = 1 - this.view; this.lookX = this.lookY = 0; e.glide(0.9) } if (this.t > 0.8 && (I.hit('KeyE') || I.hit('Space') || I.moveY < -0.3)) { leave(); e.ride = null; const h = Math.atan2(CAROUSEL.x - back.x, -(CAROUSEL.z - back.z)); e.player.place(back.x, back.z, h); e.glide(1.4) } },
      camera: (c) => { const s = this.seat(this.mine), nx = s.ox / s.r, nz = s.oz / s.r, bob = Math.sin(this.t * 1.7) * 0.025; c.rotation.order = 'YXZ'
        if (this.view === 1) { c.position.set(s.x, s.y + 0.86 + bob, s.z); c.rotation.set(this.lookY + 0.02, -(s.h + this.lookX), 0) }
        else { const w = 2.5, b = 1.5, fx = Math.sin(s.h), fz = -Math.cos(s.h); c.position.set(s.x + nx * w - fx * b * -1, s.y + 0.55 + bob, s.z + nz * w - fz * b * -1); c.lookAt(s.x - fx * 0.25, s.y + 0.42, s.z - fz * 0.25); c.rotation.y -= this.lookX * 0.6; c.rotation.x += this.lookY * 0.6 }
        const f = this.view ? 66 : 52; if (Math.abs(c.fov - f) > 0.01) { c.fov = f; c.updateProjectionMatrix() } c.updateMatrixWorld() } }
  }
}
