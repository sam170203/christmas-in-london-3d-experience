/// <reference lib="webworker" />
import { parseCity, type City } from './city'
import { buildFar, buildNearTile, type NearTile } from './tileBuilder'
import { buildGroundExtras } from './groundBuilder'
import { buildKit } from './kit'
import { buildEmbankment } from './embankment'

let city: City
type Req = { type: 'init'; url: string } | { type: 'near'; ids: number[] }
const post = (m: unknown, t: Transferable[] = []) => (self as unknown as DedicatedWorkerGlobalScope).postMessage(m, t)
self.onmessage = async (e: MessageEvent<Req>) => {
  const m = e.data
  if (m.type === 'init') {
    city = parseCity(await (await fetch(m.url)).json())
    const kit = [0, 1, 2].map((l) => [...buildKit(l)]), far = buildFar(city.buildings, city.streets, (b) => b.id), ground = buildGroundExtras(city)
    post({ type: 'ready', kit, far, ground, walls: buildEmbankment(city) })
  } else {
    for (const id of m.ids) {
      const t: NearTile = buildNearTile([city.buildings[id]!], city.streets), s = t.statics
      post({ type: 'near', id, tile: t }, [s.position.buffer, s.normal.buffer, s.uv.buffer, s.surf.buffer, s.color.buffer, s.index.buffer, t.bulbs.buffer, ...t.units.map((u) => u.data.buffer)] as Transferable[])
    }
  }
}
