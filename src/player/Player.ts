import * as THREE from 'three'
import type { CollisionWorld } from '@/world/collide'
import type { Input } from './input'

export const damp = (a: number, b: number, k: number, dt: number) => b + (a - b) * Math.exp(-k * dt)
export const wrap = (a: number) => { a = (a + Math.PI) % (Math.PI * 2); return (a < 0 ? a + Math.PI * 2 : a) - Math.PI }
export const dampAngle = (a: number, b: number, k: number, dt: number) => a + wrap(b - a) * (1 - Math.exp(-k * dt))
const WALK = 2.05, RUN = 5.0, R = 0.32

/** The visitor on foot, and the camera that follows them. Yaw 0 looks north (-z), growing clockwise. */
export class Player {
  readonly pos = new THREE.Vector3(); private vx = 0; private vz = 0; private vy = 0; private air = false
  /** where the body faces, where the camera looks */
  heading = 0; yaw = 0; pitch = 0.02; speed = 0; gait: 'idle' | 'walk' | 'run' = 'idle'; phase = 0; view: 'third' | 'first' = 'third'
  private camD = 3.4; private blend = 1; private eye = new THREE.Vector3(); private floor = 0.12; dist = 3.4; seat: { x: number; y: number; z: number; heading: number } | null = null
  /** a gesture for the camera (waving, posing) instead of standing about */
  act: string | null = null
  /** metres walked since the last footstep */ private stride = 0; onStep: ((run: boolean) => void) | null = null
  constructor(/** what one bumps into: the city, or the room one is in */ public walls: CollisionWorld, private ground: (x: number, z: number) => number) {}
  place(x: number, z: number, yaw: number) { this.pos.set(x, this.ground(x, z), z); this.floor = this.pos.y; this.yaw = this.heading = yaw; this.pitch = 0.02; this.vx = this.vz = this.vy = 0; this.eye.set(x, this.pos.y + 1.6, z) }
  look(input: Input, sens: number, invert: boolean) { const [lx, ly] = input.takeLook(); this.yaw = wrap(this.yaw + lx * 0.0022 * sens); this.pitch = Math.max(-1.15, Math.min(1.25, this.pitch - ly * 0.0020 * sens * (invert ? -1 : 1))); if (input.wheel) this.dist = Math.max(1.6, Math.min(6, this.dist + input.wheel * 0.35)) }
  /** `blocked` lets other systems (cars, crowds) push the walker */
  step(dt: number, input: Input, blocked?: (x: number, z: number, r: number) => { x: number; z: number }) {
    let mx = input.moveX, my = input.moveY; const l = Math.hypot(mx, my)
    if (this.seat) { this.speed = damp(this.speed, 0, 10, dt); this.gait = 'idle'; this.pos.set(this.seat.x, this.seat.y, this.seat.z); this.heading = dampAngle(this.heading, this.seat.heading, 8, dt); if (l > 0.3) this.seat = null; return }
    if (l > 1) { mx /= l; my /= l }
    const top = (input.run ? RUN : WALK) * Math.min(1, l), s = Math.sin(this.yaw), c = Math.cos(this.yaw), tx = (c * mx - s * my) * top, tz = (s * mx + c * my) * top, k = this.air ? 1.5 : l > 0.05 ? 7 : 9
    this.vx = damp(this.vx, tx, k, dt); this.vz = damp(this.vz, tz, k, dt); const x0 = this.pos.x, z0 = this.pos.z
    let q: { x: number; z: number } = this.walls.sweep(x0, z0, this.vx * dt, this.vz * dt, R); if (blocked) { q = blocked(q.x, q.z, R); q = this.walls.resolve(q.x, q.z, R) }
    const moved = Math.hypot(q.x - x0, q.z - z0); this.pos.x = q.x; this.pos.z = q.z
    this.floor = damp(this.floor, this.ground(q.x, q.z), 14, dt)
    if (input.hit('Space') && !this.air) { this.vy = 3.0; this.air = true }
    if (this.air) { this.vy -= 9.8 * dt; this.pos.y += this.vy * dt; if (this.pos.y <= this.floor) { this.pos.y = this.floor; this.air = false; this.vy = 0; this.onStep?.(true) } } else this.pos.y = this.floor
    this.speed = damp(this.speed, dt > 0 ? moved / dt : 0, 12, dt)
    if (l > 0.05 && moved > 1e-4) this.heading = dampAngle(this.heading, Math.atan2(this.vx, -this.vz), 9, dt)
    this.gait = this.speed > 3.2 ? 'run' : this.speed > 0.25 ? 'walk' : 'idle'
    this.stride += moved; const len = this.gait === 'run' ? 1.25 : 0.74; if (this.stride > len && !this.air) { this.stride = 0; this.onStep?.(this.gait === 'run') }
    this.phase += moved
  }
  camera(cam: THREE.PerspectiveCamera, dt: number, fov: number, bob: boolean) {
    this.blend = damp(this.blend, this.view === 'third' ? 1 : 0, 7, dt); const b = this.blend, cp = Math.cos(this.pitch), sp = Math.sin(this.pitch), sy = Math.sin(this.yaw), cy = Math.cos(this.yaw), fx = sy * cp, fz = -cy * cp
    const h = this.seat ? 1.18 : 1.62, ey = this.pos.y + h + (bob && this.view === 'first' ? Math.sin((this.phase / 0.74) * Math.PI) * 0.018 * Math.min(1, this.speed) : 0)
    // heavy smoothing vertically (kerbs), light horizontally
    this.eye.x = damp(this.eye.x, this.pos.x, 22, dt); this.eye.z = damp(this.eye.z, this.pos.z, 22, dt); this.eye.y = damp(this.eye.y, ey, 12, dt)
    const side = 0.42 * b, px = this.eye.x + cy * side, pz = this.eye.z + sy * side, py = this.eye.y + 0.06 * b
    // pull the camera in when a wall is behind it
    const hx = -fx, hz = -fz, hl = Math.hypot(hx, hz) || 1, free = this.walls.ray(px, pz, hx / hl, hz / hl, this.dist * hl + 0.4) - 0.28, want = Math.max(0.35, Math.min(this.dist, free / hl))
    this.camD = want < this.camD ? damp(this.camD, want, 24, dt) : damp(this.camD, want, 4, dt); const d = this.camD * b
    cam.position.set(px - fx * d, Math.max(this.floor + 0.22, py - sp * d), pz - fz * d); cam.rotation.order = 'YXZ'; cam.rotation.set(this.pitch, -this.yaw, 0)
    const f = fov + (1 - b) * 5 + Math.min(1, Math.max(0, this.speed - 2.4) / 3) * 3; if (Math.abs(cam.fov - f) > 0.05) { cam.fov = damp(cam.fov, f, 6, dt); cam.updateProjectionMatrix() }
    cam.updateMatrixWorld()
  }
  /** body is hidden when the camera is inside it */
  get bodyVisible() { return this.blend > 0.35 && this.camD * this.blend > 0.75 }
}
