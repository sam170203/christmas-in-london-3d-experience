import * as THREE from 'three'
import { cityUniforms, makeCityMaterial } from '@/render/cityMaterial'
import { LAYER } from '@/render/pipeline'
import { M } from '@/world/layout'
import { MARKET_WINDOWS } from '@/world/market'
import { mulberry } from '@/world/random'
export interface Shopfront { /** middle of the glass, in the building's own axes */ pos: [number, number, number]; /** degrees */ yaw: number; w: number; h: number; name: string }
/** The windows of the little shops inside a landmark: the same painted, deep scenes as in the streets, set just behind its glass. */
export function marketShops(shops: Shopfront[]): THREE.Group {
  const root = new THREE.Group(), mat = makeCityMaterial(true); root.name = 'market_shops'
  for (const w of new Set(shops.map((s) => s.w))) {
    const list = shops.filter((s) => s.w === w), h = list[0]!.h, g = new THREE.InstancedBufferGeometry(), u = Math.min(1, w / 3.2) / 2, set = (n: string, a: number[], k: number) => g.setAttribute(n, new THREE.Float32BufferAttribute(a, k))
    set('position', [-w / 2, 0, 0, w / 2, 0, 0, w / 2, h, 0, -w / 2, h, 0], 3); set('normal', [0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1], 3); set('uv', [0.5 - u, 0, 0.5 + u, 0, 0.5 + u, 1, 0.5 - u, 1], 2); set('surf', [M.GLASS_SHOP, M.GLASS_SHOP, M.GLASS_SHOP, M.GLASS_SHOP], 1); set('color', Array(16).fill(0.8), 4); g.setIndex([0, 1, 2, 0, 2, 3])
    const inst = (n: string, k: number, f: (s: Shopfront, i: number) => number[]) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(list.flatMap(f)), k); g.setAttribute(n, a); return a }, R = mulberry(77), of = (s: Shopfront) => { const a = (s.yaw * Math.PI) / 180; return [Math.sin(a), Math.cos(a)] as const }
    inst('iPos', 4, (s) => { const [sn, c] = of(s); return [s.pos[0] - sn * 0.04, s.pos[1] - h / 2, s.pos[2] - c * 0.04, c] }); inst('iScl', 4, (s) => [1, 1, 1, -of(s)[0]]); inst('iTint', 3, () => [1, 1, 1])
    // the first scene on the shop's list that has been painted; asked again once the pictures are here
    const has = (n: number) => cityUniforms.uWinGain.value[n]!.x > -0.5, pick = (s: Shopfront) => { const l = MARKET_WINDOWS[s.name] ?? [3]; return l.find(has) ?? l[0]! }, data = inst('iData', 4, (s) => [R(), 0.8 + R() * 0.35, pick(s), 1]); g.instanceCount = list.length
    let done = !!cityUniforms.uHasWin.value; const m = new THREE.Mesh(g, mat); m.frustumCulled = false; m.layers.set(LAYER.NO_MIRROR); m.name = 'shop_windows'
    if (!done) m.onBeforeRender = () => { if (done || !cityUniforms.uHasWin.value) return; done = true; list.forEach((s, i) => data.setZ(i, pick(s))); data.needsUpdate = true }
    root.add(m)
  }
  return root
}
