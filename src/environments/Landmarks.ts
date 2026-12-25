import * as THREE from 'three'
import { loadModel } from '@/render/models'
import { dressModel } from '@/render/tri'
import type { CollisionWorld } from '@/world/collide'
import { LAYER } from '@/render/pipeline'
import { marketShops, type Shopfront } from './MarketShops'

export interface LandmarkMeta { /** little shops inside: their windows are painted scenes */ shopfronts?: Shopfront[]; /** round columns one cannot walk through */ columns?: { granite: [number, number][]; iron: [number, number][] }; /** far skyline: where it stands seen from the West End and from Tower Bridge (the map is folded between them) */ fromWest?: [number, number, number]; fromEast?: [number, number, number]; dial?: { sides: Record<string, [number, number, number]> }; file: string; tris: number; position?: [number, number, number]; yaw?: number; lightMap?: string; lightScale?: number; lightMapIntensity?: number; lod1?: string; lod1LightMap?: string; lod1LightScale?: number; collision?: { poly: [number, number][]; height?: number }[]; viewpoints?: { pos: number[]; look: number[] }[]; bounds: { min: number[]; max: number[] }; kit?: boolean; title?: string }
interface L { id: string; m: LandmarkMeta; root: THREE.Group; hi?: THREE.Object3D; lo?: THREE.Object3D; busyHi?: boolean; busyLo?: boolean; r: number; near: number; hands?: { o: THREE.Object3D; axis: THREE.Vector3; hour: boolean }[] }
/** Monuments: a light version is always there on the skyline, the full one arrives as you walk up to it. */
export class Landmarks {
  readonly root = new THREE.Group(); private list: L[] = []; meta: Record<string, LandmarkMeta> = {}; onLoad: ((id: string, o: THREE.Object3D) => void) | null = null
  constructor(private base: string) { this.root.name = 'landmarks' }
  async init(world: CollisionWorld) {
    this.meta = await (await fetch(this.base + 'models/landmarks/landmarks.json')).json()
    for (const [id, m] of Object.entries(this.meta)) {
      const at = m.position ?? m.fromWest; if (m.kit || !at) continue
      const root = new THREE.Group(); root.position.fromArray(at); root.rotation.y = m.yaw ?? 0; root.updateMatrixWorld(true); this.root.add(root)
      const s = m.bounds, r = Math.hypot(s.max[0]! - s.min[0]!, s.max[2]! - s.min[2]!) / 2; this.list.push({ id, m, root, r, near: r + 110 })
      const c = Math.cos(m.yaw ?? 0), sn = Math.sin(m.yaw ?? 0); for (const p of m.collision ?? []) world.addRing(p.poly.flatMap(([x, z]) => [at[0] + x * c + z * sn, at[2] - x * sn + z * c]), 1, p.height ?? 99)
      for (const [r, ps] of [[0.44, m.columns?.granite], [0.2, m.columns?.iron]] as const) for (const [x, z] of ps ?? []) world.addCircle(at[0] + x * c + z * sn, at[2] - x * sn + z * c, r)
    }
  }
  private async load(l: L, hi: boolean) {
    const file = hi ? l.m.file : l.m.lod1 ?? l.m.file, own = hi || !l.m.lod1, lm = own ? l.m.lightMap : l.m.lod1LightMap, scale = own ? l.m.lightScale : l.m.lod1LightScale
    if (hi) l.busyHi = true; else l.busyLo = true
    try {
      const [g, t] = await Promise.all([loadModel(this.base + 'models/landmarks/' + file), lm ? new THREE.TextureLoader().loadAsync(this.base + 'models/landmarks/' + lm) : null])
      if (t) { t.flipY = false; t.colorSpace = THREE.SRGBColorSpace }
      const o = dressModel(g.scene, t ? { lightmap: t, lightScale: (scale ?? 1) * (l.m.fromWest ? 5 : 1) /* floodlit, and seen through a mile of mist */ } : {}); o.traverse((n) => { if (!hi && l.m.lod1) n.layers.enable(LAYER.MAIN) })
      if (hi && l.m.shopfronts) { const b = o.getObjectByName('shop_back'); if (b) b.visible = false; o.add(marketShops(l.m.shopfronts)) }
      if (hi) l.hi = o; else l.lo = o; if (l.m.dial) o.traverse((n) => { const q = /^hand_(hour|minute)_([nesw])$/.exec(n.name); if (q) (l.hands ??= []).push({ o: n, axis: new THREE.Vector3(...l.m.dial!.sides[q[2]!]!), hour: q[1] === 'hour' }) }); l.root.add(o); this.onLoad?.(l.id, o)
    } catch (e) { console.warn('landmark', l.id, e) }
  }
  pending(x: number, z: number) { return this.list.some((l) => { if (l.m.fromWest) return false; const d = Math.hypot(l.root.position.x - x, l.root.position.z - z); return (!l.lo && d < 1500) || (d < l.near && l.m.lod1 && !l.hi) }) }
  /** `minutes` past midnight, for the great clock */
  update(p: THREE.Vector3, minutes = 17.5 * 60) {
    for (const l of this.list) {
      for (const h of l.hands ?? []) h.o.quaternion.setFromAxisAngle(h.axis, -(h.hour ? minutes / 720 : minutes / 60) * Math.PI * 2)
      if (l.m.fromWest) { const q = p.x > 1760 ? l.m.fromEast! : l.m.fromWest; if (l.root.position.x !== q[0]) { l.root.position.fromArray(q); l.root.updateMatrixWorld(true) } if (!l.busyLo) void this.load(l, false); continue }
      const d = Math.hypot(l.root.position.x - p.x, l.root.position.z - p.z), near = d < l.near && !!l.m.lod1
      if (!l.lo && !l.busyLo && d < 1500) void this.load(l, false)
      if (near && !l.hi && !l.busyHi) void this.load(l, true)
      if (l.hi) l.hi.visible = near; if (l.lo) l.lo.visible = !(near && l.hi)
    }
  }
}
