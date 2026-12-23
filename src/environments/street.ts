import * as THREE from 'three'
import type { City } from '@/world/city'
import { planScatter } from '@/world/scatter'
import { loadModel } from '@/render/models'
import { dressModel } from '@/render/tri'
import { bulbGeometry, makeBulbMaterial } from '@/render/bulbs'
import { ScatterSet, partsOf, type Proto } from './ScatterSet'
import { buildTrees } from './trees'

/** how far each piece of furniture is drawn, and whether it shows in the wet road */
const FAR: Record<string, [number, boolean?]> = { lamp_regent: [170, true], lamp_lantern: [120, true], lamp_dolphin: [170, true], phone_box: [130, true], phone_box_k2: [130, true], pillar_box: [90, true], bus_stop: [110, true], traffic_signal: [130, true], belisha_beacon: [120, true], advert_column: [110, true], finger_post: [60], bench: [70], bollard: [55], litter_bin: [55] }
export async function buildStreetFurniture(base: string, city: City, beacons: Float32Array, density: number) {
  const { items, lampHeads } = planScatter(city, beacons), kit = dressModel((await loadModel(base + 'models/landmarks/street_kit.glb')).scene), protos = new Map<string, Proto>()
  const lod1 = await loadModel(base + 'models/landmarks/street_kit_lod1.glb').then((g) => dressModel(g.scene)).catch(() => null)
  for (const n of kit.children) { const parts = partsOf(n), f = FAR[n.name]; if (!f) continue; const box = new THREE.Box3().setFromObject(n), low = lod1?.children.find((c) => c.name === n.name); protos.set(n.name, { lods: low ? [parts, partsOf(low)] : [parts], dist: low ? [18, f[0]] : [f[0]], radius: box.getSize(new THREE.Vector3()).length() / 2, mirror: f[1] }) }
  buildTrees().forEach((lods, i) => protos.set('tree' + i, { lods, dist: [28, 75, 260], radius: 8, mirror: false }))
  const set = new ScatterSet(items, protos, density)
  // the whole city's lamps twinkle to the horizon
  const p: number[] = [], c: number[] = [], a: number[] = []; lampHeads.forEach(([x, y, z, k], i) => { p.push(x, y, z); c.push(9 * k, 6.6 * k, 3.7 * k); a.push(0.2, i * 0.37, 0.03) })
  const pts = new THREE.Points(bulbGeometry({ p, c, a }), makeBulbMaterial()); pts.frustumCulled = false; set.root.add(pts)
  return { set, items, kit }
}
