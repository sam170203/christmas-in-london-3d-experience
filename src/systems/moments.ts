import * as THREE from 'three'
import { portraitLight } from '@/render/room'
import { useStore } from '@/store'
import type { Engine } from './engine'
type V = [number, number, number]
/** A look worth stopping for: the camera eases into it, drifts, and hands back as soon as one walks on. */
export interface Moment { from: V; to?: V; look: V; lookTo?: V; fov?: number; seconds?: number; /** take the photograph after this many seconds */ photo?: number; /** what the visitor does meanwhile */ act?: string; ends?: number; stand?: { x: number; z: number; heading: number } }
const S = () => useStore.getState()
export function play(e: Engine, m: Moment) {
  if (e.ride) return; let t = 0, shot = false; const T = m.seconds ?? 14, a = new THREE.Vector3(), look = new THREE.Vector3(), yaw = e.player.yaw, was = S().view, [sway] = [new THREE.Vector2()]; e.glide(1.7); if (m.stand) { e.player.pos.x = m.stand.x; e.player.pos.z = m.stand.z; e.player.heading = m.stand.heading } e.player.act = m.act ?? null; S().set({ seated: true, moment: true, prompt: null })
  const done = () => { portraitLight.value = 0; e.ride = null; e.player.act = null; e.player.speed = 0; e.player.gait = 'idle'; if (!m.stand) e.player.yaw = yaw; else e.player.yaw = m.stand.heading; S().set({ seated: false, moment: false, view: was }); e.glide(1.2) }
  e.player.gait = 'idle'; e.player.speed = 0
  e.ride = { still: true, focus: e.player.pos, leave: () => { portraitLight.value = 0; e.player.act = null; S().set({ seated: false, moment: false }) },
    update: (dt) => { t += dt; if (m.photo) portraitLight.value = 0.42 * Math.min(1, Math.max(0, t - 0.6)); const I = e.input, [lx, ly] = I.takeLook(); sway.x = Math.max(-0.5, Math.min(0.5, sway.x + lx * 0.0012)); sway.y = Math.max(-0.3, Math.min(0.3, sway.y - ly * 0.0010)); sway.multiplyScalar(Math.exp(-dt * 0.12)); if (m.photo && !shot && t > m.photo) { shot = true; e.shutter = true } if (t > 0.7 && (Math.hypot(I.moveX, I.moveY) > 0.3 || I.hit('KeyE') || I.hit('Space')) || (m.ends && t > m.ends)) done() },
    camera: (c) => { const k0 = Math.min(1, t / T), k = k0 * k0 * (3 - 2 * k0), F = m.from, O = m.to ?? F, L = m.look, N = m.lookTo ?? L; a.set(F[0] + (O[0] - F[0]) * k, F[1] + (O[1] - F[1]) * k + Math.sin(t * 0.5) * 0.008, F[2] + (O[2] - F[2]) * k); look.set(L[0] + (N[0] - L[0]) * k, L[1] + (N[1] - L[1]) * k, L[2] + (N[2] - L[2]) * k); c.position.copy(a); c.rotation.order = 'YXZ'; c.lookAt(look); c.rotation.y -= sway.x; c.rotation.x += sway.y; c.rotation.z = 0; const f = (m.fov ?? 48) * (c.aspect < 1 ? 1.3 : 1); if (Math.abs(c.fov - f) > 0.01) { c.fov = f; c.updateProjectionMatrix() } c.updateMatrixWorld() } }
}
/** someone takes your picture: you stand with your back to the view and the camera turns round */
export function portrait(e: Engine, x: number, z: number, view: V, far = 3.3, act = 'pose') {
  let dx = x - view[0], dz = z - view[2]; const l = Math.hypot(dx, dz) || 1; dx /= l; dz /= l; const free = Math.max(1.7, Math.min(far, e.walls.ray(x, z, dx, dz, far + 0.6) - 0.4)), side = 0.62, cx = x + dx * free - dz * side, cz = z + dz * free + dx * side, g = e.floor(x, z), reach = 9, up = (view[1] - 1.5) / l
  play(e, { from: [cx + dx * 0.35, g + 1.5, cz + dz * 0.35], to: [cx, g + 1.42, cz], look: [cx - dx * reach - dz * side * 0.9, g + 1.36 + Math.min(1.5, up * reach * 0.3), cz - dz * reach + dx * side * 0.9], fov: 44, seconds: 6, photo: 3.6, act, ends: 9, stand: { x, z, heading: Math.atan2(dx, -dz) + 0.1 } })
}
