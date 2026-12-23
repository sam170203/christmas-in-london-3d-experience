/** Performers and their audiences, stallholders and customers, and the places where one simply stops to look. */
import { VIEWPOINTS } from '@/config/viewpoints'
import { WISH_VIEW } from '@/config/views'
import { WISH } from '@/config/wish'
import { useStore } from '@/store'
import { TREES } from '@/world/decor'
import { hash3 } from '@/world/random'
import { planSites } from '@/world/sites'
import type { Crowd } from './Crowd'
import type { Act, Scene } from './crowdSim'
import type { Engine } from './engine'
import { play, portrait } from './moments'
const S = () => useStore.getState()
/** carried away from the stall */
const TAKES: Record<string, 'cup' | 'bag_kraft' | 'bag_red' | 'present'> = { stall_drink: 'cup', stall_food: 'bag_kraft', cart_chestnut: 'bag_kraft', stall_a: 'bag_red', stall_b: 'bag_red', stall_c: 'bag_kraft' }
let held: ReturnType<typeof setTimeout> | undefined
export function bringToLife(e: Engine, crowd: Crowd | null) {
  const p = planSites(e.city), sc: Scene[] = [], busker = crowd?.who('busker'), choir = crowd?.who('choir'), free = (x: number, z: number, r = 0.3) => !e.walls.resolve(x, z, r).hit && !e.water(x, z), put = (s: Scene) => { if (free(s.x, s.z)) sc.push(s) }
  for (const t of p.troupes) {
    const fx = Math.sin(t.h), fz = -Math.cos(t.h), rx = -fz, rz = fx, at = (f: number, r: number): [number, number] => [t.x + fx * f + rx * r, t.z + fz * f + rz * r], h3 = (k: number) => hash3(Math.round(t.x), k, 17); e.sound.emitter('troupe_' + t.id, t.sound, t.x, 1.5, t.z, t.radius)
    if (t.kind === 'choir') for (let row = 0; row < 2; row++) for (let i = 0; i < 8 - row; i++) { const u = (i - (7 - row) / 2) * 0.72, a = u * 0.13, [x, z] = at(-row * 0.85 - Math.abs(u) * -0.12, u); sc.push({ x, z, h: t.h - a, act: 'sing', ...(choir !== undefined && (i + row) % 3 === 0 ? { who: choir } : {}), y: 0.12 + row * 0.24 }) }
    else if (t.kind === 'brass') for (let i = 0; i < 5; i++) { const u = (i - 2) * 0.8, [x, z] = at(Math.abs(u) * 0.2, u); sc.push({ x, z, h: t.h - u * 0.16, act: 'sing', ...(choir !== undefined && i % 2 === 0 ? { who: choir } : {}) }) }
    else sc.push({ x: t.x, z: t.z, h: t.h, act: t.kind === 'sax' ? 'sax' : 'play', ...(busker === undefined ? {} : { who: busker }) })
    // a loose half-circle of listeners, couples a little closer together, nobody in the middle where the visitor will stand
    for (let i = 0; i < t.audience; i++) { const row = i % 3, a = ((i + 0.5) / t.audience - 0.5) * 2.5 + (h3(i) - 0.5) * 0.12; if (Math.abs(a) < 0.17) continue; const R = 4.6 + row * 1.25 + h3(i + 50) * 0.8, x = t.x + Math.sin(t.h + a) * R, z = t.z - Math.cos(t.h + a) * R, k = h3(i + 90), act: Act = k < 0.16 ? 'photo' : k < 0.3 ? 'clap' : k < 0.4 ? 'look' : k < 0.5 ? 'talk' : 'idle'; put({ x, z, h: Math.atan2(t.x - x, -(t.z - z)) + (h3(i + 130) - 0.5) * 0.3, act }) }
    const [sx, sz] = at(3.9, 0), wide = t.kind === 'choir' ? 1.4 : 1, [cx, cz] = at(5.4 * wide, -1.6), [dx, dz] = at(4.2 * wide, 1.5); e.spots.add({ id: 'hear_' + t.id, x: sx, z: sz, r: 3.4, text: t.text, use: () => play(e, { from: [cx, 1.72, cz], to: [dx, 1.6, dz], look: [t.x - rx * 0.8, 1.45, t.z - rz * 0.8], lookTo: [t.x + rx * 0.5, 1.75, t.z + rz * 0.5], fov: t.kind === 'choir' ? 50 : 40, seconds: 32 }) })
  }
  for (const [i, s] of p.stalls.entries()) {
    const fx = Math.sin(s.yaw), fz = Math.cos(s.yaw), rx = fz, rz = -fx, h = Math.PI - s.yaw, cart = s.kind === 'cart_chestnut', back = cart ? 0.95 : 0.3; sc.push({ x: s.x - fx * back, z: s.z - fz * back, h, act: 'sell', y: 0.12 })
    const n = Math.floor(hash3(i, 5, 2) * 3.4); for (let k = 0; k < n; k++) { const o = (k - (n - 1) / 2) * 0.75 + (hash3(i, k, 6) - 0.5) * 0.3, d = (cart ? 1.0 : 1.65) + hash3(i, k, 7) * 0.5, q = hash3(i, k, 8); put({ x: s.x + fx * d + rx * o, z: s.z + fz * d + rz * o, h: h + Math.PI + (hash3(i, k, 9) - 0.5) * 0.9, act: s.kind === 'stall_drink' && q < 0.6 ? 'clap' : q < 0.35 ? 'talk' : 'idle', bag: hash3(i, k, 10) }) }
    if (cart) e.sound.emitter('cart' + i, 'chestnuts', s.x, 1.1, s.z, 11)
    e.spots.add({ id: 'stall' + i, x: s.x + fx * (cart ? 1.1 : 1.9), z: s.z + fz * (cart ? 1.1 : 1.9), r: 1.7, text: s.offer, use: () => { const take = TAKES[s.kind] ?? null; S().set({ card: { id: 'stall' + i + '_' + Math.round(e.time), title: s.name, body: s.line } }); if (s.voice) e.sound.play(s.voice, s.x, s.z); e.sound.play(take === 'cup' ? 'cup_clink' : 'ui_paper', undefined, undefined, 0.7); if (crowd) { crowd.holding = take; clearTimeout(held); held = setTimeout(() => { crowd.holding = null }, take === 'cup' ? 150000 : 240000) } } })
  }
  // people looking up at the big trees, and one of them is you
  for (const t of TREES) {
    const R = t.r + 3.4; for (let i = 0; i < 16; i++) { const a = i * 0.3927 + hash3(i, t.h, 3) * 0.25, d = R + 0.6 + hash3(i, t.h, 4) * 2.6, k = hash3(i, t.h, 5), x = t.x + Math.sin(a) * d, z = t.z - Math.cos(a) * d; if (k < 0.32) continue; const face = Math.atan2(t.x - x, -(t.z - z)); if (k > 0.8) { const nx = Math.cos(a) * 0.62, nz = Math.sin(a) * 0.62; put({ x, z, h: face + Math.PI, act: 'pose' }); put({ x: x + nx, z: z + nz, h: face + Math.PI, act: 'idle' }); put({ x: x + Math.sin(a) * 2.7 + nx * 0.5, z: z - Math.cos(a) * 2.7 + nz * 0.5, h: face, act: 'photo' }) } else put({ x, z, h: face + (k - 0.5) * 0.4, act: k < 0.55 ? 'look' : k < 0.68 ? 'photo' : 'idle' }) }
    for (let i = 0; i < 6; i++) { const a = (i / 6) * 6.283; e.spots.add({ id: `tree_${t.id}${i}`, x: t.x + Math.sin(a) * (t.r + 1.6), z: t.z - Math.cos(a) * (t.r + 1.6), r: 2.6, text: 'Look up at the tree', use: () => { const q = e.player.pos, b = Math.atan2(q.x - t.x, -(q.z - t.z)), D = t.r + 1.4, E = t.r + 3.6; play(e, { from: [t.x + Math.sin(b) * D, 1.62, t.z - Math.cos(b) * D], to: [t.x + Math.sin(b + 0.5) * E, 1.5, t.z - Math.cos(b + 0.5) * E], look: [t.x + Math.sin(b) * t.r * 0.5, 2.2, t.z - Math.cos(b) * t.r * 0.5], lookTo: [t.x, t.h * 0.82, t.z], fov: 54, seconds: 13 }) } }) }
  }
  for (const v of VIEWPOINTS) e.spots.add({ id: 'view_' + v.id, x: v.x, z: v.z, r: v.r ?? 2.4, text: v.text, use: () => { if (v.kind === 'photo') { const q = e.walls.resolve(v.x, v.z, 0.34); portrait(e, q.x, q.z, v.view) } else play(e, v) } })
  for (const it of e.items) if (it.kind.startsWith('phone_box')) { const fx = Math.sin(it.yaw), fz = Math.cos(it.yaw), x = it.x + fx * 1.0 + fz * 0.35, z = it.z + fz * 1.0 - fx * 0.35; if (!free(x, z)) continue; e.spots.add({ id: `phone${it.x | 0}_${it.z | 0}`, x, z, r: 1.5, text: 'Take a photo by the phone box', use: () => portrait(e, x, z, [it.x - fx * 2.2, 2.2, it.z - fz * 2.2], 3.1, 'wave') }) }
  // someone waits by the river, looking at the bridge; in the wish, you stand beside them
  if (crowd && WISH.companion) sc.push({ x: WISH_VIEW.companion[0], z: WISH_VIEW.companion[1], h: (WISH_VIEW.yaw + 14) * 0.0174533, act: 'idle', who: crowd.who(WISH.companion) })
  crowd?.scenes(sc); return sc.length
}
