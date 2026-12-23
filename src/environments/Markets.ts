import * as THREE from 'three'
import { loadModel } from '@/render/models'
import { dressModel } from '@/render/tri'
import { LAYER } from '@/render/pipeline'
import { bulbGeometry, makeBulbMaterial } from '@/render/bulbs'
import { mulberry } from '@/world/random'
import type { Item } from '@/world/scatter'
import type { SitePlan } from '@/world/sites'
import { ScatterSet, partsOf, type Proto } from './ScatterSet'
import { makeSteam } from './Steam'
/** Timber stalls, bulbs strung between them, and steam. */
export async function buildMarkets(base: string, p: SitePlan): Promise<{ root: THREE.Group; set: ScatterSet | null }> {
  const root = new THREE.Group(); root.name = 'markets'; const P: number[] = [], C: number[] = [], A: number[] = [], wire: number[] = [], r = mulberry(11)
  for (const [ax, ay, az, bx, by, bz] of p.festoons) { const L = Math.hypot(bx - ax, bz - az), sag = L * 0.07, at = (t: number): [number, number, number] => [ax + (bx - ax) * t, ay + (by - ay) * t - sag * 4 * t * (1 - t), az + (bz - az) * t], n = Math.max(4, Math.round(L / 0.55)); for (let i = 0; i < 10; i++) wire.push(...at(i / 10), ...at((i + 1) / 10)); for (let i = 0; i <= n; i++) { const [x, y, z] = at(i / n); P.push(x, y - 0.1, z); C.push(11, 8.0, 4.3); A.push(0.055, r(), 0.08) } }
  const bulbs = new THREE.Points(bulbGeometry({ p: P, c: C, a: A }), makeBulbMaterial()); bulbs.frustumCulled = false; const wg = new THREE.BufferGeometry(); wg.setAttribute('position', new THREE.Float32BufferAttribute(wire, 3)); const cables = new THREE.LineSegments(wg, new THREE.LineBasicMaterial({ color: 0x050506, transparent: true, opacity: 0.7 })); cables.layers.set(LAYER.NO_MIRROR); root.add(bulbs, cables)
  const hot: { x: number; y: number; z: number; s: number }[] = []; for (const s of p.stalls) { const at = (lx: number, y: number, lz: number, k: number) => hot.push({ x: s.x + Math.cos(s.yaw) * lx + Math.sin(s.yaw) * lz, y: y + 0.12, z: s.z - Math.sin(s.yaw) * lx + Math.cos(s.yaw) * lz, s: k }); if (s.kind === 'stall_drink') { at(-0.6, 1.35, 0.35, 0.9); at(0.55, 1.35, 0.35, 0.7) } else if (s.kind === 'stall_food') { at(-0.35, 1.2, 0.3, 1.1); at(0.6, 1.2, 0.3, 0.8) } else if (s.kind === 'cart_chestnut') at(0, 1.1, 0, 1.2) } root.add(makeSteam(hot))
  let set: ScatterSet | null = null
  try {
    const kit = dressModel((await loadModel(base + 'models/landmarks/market_kit.glb')).scene), lod1 = await loadModel(base + 'models/landmarks/market_kit_lod1.glb').then((g) => dressModel(g.scene)).catch(() => null), protos = new Map<string, Proto>()
    const find = (s: THREE.Object3D | null, n: string) => { let o: THREE.Object3D | undefined; s?.traverse((q) => { if (q.name === n) o ??= q }); return o }
    for (const k of new Set([...p.stalls.map((s) => s.kind), ...p.props.map((q) => q.kind)])) { const a = find(kit, k), b = find(lod1, k); if (!a) { console.warn('market kit has no', k); continue } const big = /stall|cart/.test(k); protos.set(k, { lods: b ? [partsOf(a), partsOf(b)] : [partsOf(a)], dist: b ? [big ? 20 : 12, big ? 190 : 70] : [big ? 150 : 60], radius: big ? 1.9 : 1.2, mirror: big }) }
    const items: Item[] = [...p.stalls.map((s) => ({ kind: s.kind, x: s.x, y: 0.12, z: s.z, yaw: s.yaw, s: 1 })), ...p.props.map((q) => ({ kind: q.kind, x: q.x, y: 0.12, z: q.z, yaw: q.yaw, s: 1 }))]; set = new ScatterSet(items, protos, 1); root.add(set.root)
  } catch (e) { console.warn('the market stalls have not arrived', e) }
  return { root, set }
}
