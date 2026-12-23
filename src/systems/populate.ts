/** Brings the city to life once its stones are standing. Each part may fail on its own without taking London with it. */
import { useStore } from '@/store'
import { PLACES } from '@/config/places'
import { BASE, type Engine } from './engine'
import { Crowd } from './Crowd'
import { Fleet } from '@/vehicles/Fleet'
import { Screens } from '@/environments/Screens'
import { Cafe } from '@/environments/Cafe'
import { Carousel } from '@/environments/Carousel'
import { buildMarkets } from '@/environments/Markets'
import { loadDioramas } from '@/render/dioramas'
import { CAROUSEL, planSites } from '@/world/sites'
import { bringToLife } from './life'
export async function populate(e: Engine, progress: (f: number, what: string) => void) {
  benches(e); progress(0.76, 'Dressing the windows'); await part('shop windows', () => loadDioramas(BASE, e.qn)); progress(0.8, 'Letting people in')
  const busy = (x: number, z: number) => { let k = 0.18; for (const p of PLACES) { const w = 1.3 - Math.hypot(x - p.x, z - p.z) / p.r; if (w > 0) k = Math.max(k, Math.min(1, w * 1.4)) } return k }
  const fleet = await part('traffic', () => Fleet.make(e, BASE)); if (fleet) { e.fleet = fleet; e.systems.push(fleet) } progress(0.88, 'Letting people in')
  // before the crowd: it hands its riders over to be drawn
  await part('carousel', async () => { const c = await Carousel.make(BASE); e.scene.add(c.root); e.systems.push(c); e.sound.emitter('carousel', 'carousel_organ', CAROUSEL.x, 2.4, CAROUSEL.z, 34); for (let i = 0; i < 10; i++) { const a = i * 0.6283; e.spots.add({ id: 'carousel' + i, x: CAROUSEL.x + Math.sin(a) * 5.3, z: CAROUSEL.z + Math.cos(a) * 5.3, r: 2, text: 'Ride the carousel', use: (q) => c.board(q) }) } })
  await part('cafés', () => { e.systems.push(Cafe.make(e, BASE)) })
  const crowd = await part('people', () => Crowd.make(e, BASE, busy)); if (crowd) { crowd.density = busy; e.crowd = crowd; e.systems.push(crowd); if (fleet) crowd.sim.danger = fleet.danger } progress(0.94, 'Warming the mulled wine')
  const sites = planSites(e.city); await part('markets', async () => { const m = await buildMarkets(BASE, sites); e.scene.add(m.root); if (m.set) { const set = m.set; e.systems.push({ update: (_, q) => set.update(q.camera) }) } })
  await part('screens', async () => { const s = new Screens(sites.screen); e.scene.add(s.root); await s.load(BASE) })
  await part('performers', () => bringToLife(e, crowd))
}
function benches(e: Engine) {
  const S = useStore.getState
  for (const it of e.items) if (it.kind === 'bench') { const h = Math.PI - it.yaw, ox = Math.sin(it.yaw), oz = Math.cos(it.yaw); e.spots.add({ id: `bench${it.x | 0}_${it.z | 0}`, x: it.x + ox * 0.5, z: it.z + oz * 0.5, r: 1.5, text: 'Sit down for a while', use: () => { e.glide(1.1); e.player.seat = { x: it.x + ox * 0.12, y: 0.12, z: it.z + oz * 0.12, heading: h }; e.player.yaw = h; e.player.pitch = 0.03; S().set({ seated: true, view: 'first' }) } }) }
}
async function part<T>(name: string, f: () => Promise<T> | T): Promise<T | null> { try { return await f() } catch (err) { console.error('London is missing its ' + name, err); return null } }
