/** Arcade driving: forgiving, planted, and impossible to get stuck. Pure maths, no three.js. Heading 0 = north, clockwise. */
import type { CollisionWorld } from '@/world/collide'
export interface Spec { len: number; wid: number; base: number; top: number; accel: number; brake: number; lock: number; /** seconds for the wheels to follow the hand */ hand: number }
export const SPECS: Record<'bus' | 'cab' | 'car', Spec> = {
  bus: { len: 9.2, wid: 2.5, base: 5.1, top: 12.5, accel: 1.7, brake: 5.2, lock: 0.72, hand: 0.42 },
  cab: { len: 4.58, wid: 1.85, base: 2.886, top: 15.5, accel: 3.0, brake: 7.5, lock: 0.78, hand: 0.24 },
  car: { len: 3.05, wid: 1.45, base: 2.036, top: 16.5, accel: 3.5, brake: 8.0, lock: 0.66, hand: 0.18 },
}
export interface Pose { x: number; z: number; h: number; v: number; steer: number; /** for the body to lean by */ along: number; across: number; braking: boolean; reversing: boolean; wait: number; slip: number; bump: number }
export const newPose = (x: number, z: number, h: number): Pose => ({ x, z, h, v: 0, steer: 0, along: 0, across: 0, braking: false, reversing: false, wait: 0, slip: 0, bump: 0 })
export interface Drive { go: number; steer: number; hand: boolean }
/** circles that stand for a vehicle: offsets along its length, and their radius */
export const circles = (len: number, wid: number): { o: number[]; r: number } => { const r = wid / 2, n = Math.max(2, Math.ceil(len / (wid * 0.95))), o: number[] = []; for (let i = 0; i < n; i++) o.push(-len / 2 + r + ((len - 2 * r) * i) / (n - 1)); return { o, r } }
export interface Solid { x: number; z: number; r: number }
/** `clear`: metres of empty road straight ahead before a person; `rough`: off the carriageway */
export function step(c: Pose, s: Spec, d: Drive, dt: number, world: CollisionWorld, solids: Solid[], clear = 1e9, rough = false) {
  const v0 = c.v, max = rough ? Math.min(s.top, 4.2) : s.top; let a = 0; c.braking = false
  if (d.go > 0.02) { if (c.v < -0.1) { a = s.brake; c.braking = true } else a = s.accel * d.go * Math.max(0, 1 - (c.v / max) ** 2) * (c.v < 2 ? 1.25 : 1); c.wait = 0; c.reversing = c.v < -0.1 }
  else if (d.go < -0.02) { if (c.v > 0.15) { a = s.brake * d.go; c.braking = true; c.wait = 0.22 } else if ((c.wait -= dt) <= 0) { c.reversing = true; a = -s.accel * 0.8 * Math.max(0, 1 + c.v / 3.4) } else c.v = 0 }
  else { a = -Math.sign(c.v) * Math.min(Math.abs(c.v) / dt, 0.55 + 0.035 * c.v * c.v * 0.3); c.reversing = c.v < -0.1 }
  if (c.v > max) a = Math.min(a, -(c.v - max) * 2.5)
  if (d.hand) { a = -Math.sign(c.v) * Math.min(Math.abs(c.v) / dt, s.brake * 0.95); c.braking = true }
  c.v += a * dt; if (d.go < 0 && v0 > 0 && c.v < 0) c.v = 0; if (d.go > 0 && v0 < 0 && c.v > 0) c.v = 0
  // nobody on this street gets hurt: the brakes know before the driver does
  if (c.v > 0) { const safe = Math.sqrt(2 * 7.5 * Math.max(0, clear - 1.1)); if (c.v > safe) { c.v = Math.max(safe, c.v - 14 * dt); c.braking = true; if (clear < 1.25) c.v = 0 } }
  const lock = s.lock / (1 + (Math.abs(c.v) / 7.5) ** 1.6), want = d.steer * lock; c.steer += (want - c.steer) * (1 - Math.exp(-dt / s.hand))
  const rate = (c.v * Math.tan(c.steer)) / s.base, grip = d.hand && Math.abs(c.v) > 3 ? 1 : 0; c.slip += ((grip ? rate * 1.6 : 0) - c.slip) * (1 - Math.exp(-dt * (grip ? 4 : 3)))
  const h0 = c.h, x0 = c.x, z0 = c.z; c.h += rate * (1 + 0.25 * grip) * dt; const drift = -c.slip * 0.16, mv = c.h + drift; c.x += Math.sin(mv) * c.v * dt; c.z -= Math.cos(mv) * c.v * dt
  const { o, r } = circles(s.len, s.wid); let worst = 0
  const contact = (fix: boolean) => { let deep = 0, px = 0, pz = 0, turn = 0, n = 0, nx = 0, nz = 0; const fx = Math.sin(c.h), fz = -Math.cos(c.h)
    for (const k of o) { const cx = c.x + fx * k, cz = c.z + fz * k; let q = world.resolve(cx, cz, r, 0.35), dx = q.x - cx, dz = q.z - cz; for (const b of solids) { const ex = cx + dx - b.x, ez = cz + dz - b.z, l = Math.hypot(ex, ez), R = r + b.r; if (l < R && l > 1e-4) { dx += (ex / l) * (R - l); dz += (ez / l) * (R - l) } } const l = Math.hypot(dx, dz); if (l < 1e-5) continue; deep = Math.max(deep, l); px += dx; pz += dz; turn += (k * (fx * dz - fz * dx)) / (s.len * s.len * 0.3); n++; nx += dx / l; nz += dz / l }
    if (n && fix) { c.x += px / n; c.z += pz / n; c.h += Math.max(-0.05, Math.min(0.05, turn / n)); const m = Math.hypot(nx, nz) || 1, head = Math.abs((nx * fx + nz * fz) / m), into = (nx * fx + nz * fz) * c.v < 0; if (into) { c.bump = Math.max(c.bump, Math.abs(c.v) * head); c.v *= 1 - Math.min(1, head * 1.05 + 0.02) } } return deep }
  for (let i = 0; i < 4; i++) { worst = contact(true); if (worst < 0.004) break }
  if (worst >= 0.004 && contact(false) > 0.12) { c.x = x0; c.z = z0; c.h = h0; if (Math.abs(c.v) > 0.3) c.bump = Math.max(c.bump, Math.abs(c.v)); c.v = 0 }
  c.bump = Math.max(0, c.bump - dt * 8); const k = 1 - Math.exp(-dt * 5); c.along += ((c.v - v0) / Math.max(dt, 1e-3) - c.along) * k; c.across += (rate * c.v - c.across) * k
}
