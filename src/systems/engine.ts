import * as THREE from 'three'
import { G } from '@/render/globals'
import { Pipeline } from '@/render/pipeline'
import { ContactShadows } from '@/render/contact'
import { loadStripArray } from '@/render/surfaces'
import { cityUniforms } from '@/render/cityMaterial'
import { loadVolume } from '@/render/volume'
import { makeSky } from '@/render/sky'
import { parseCity, type City } from '@/world/city'
import { CityStream } from '@/world/CityStream'
import { cullGround, loadGround } from '@/world/Ground'
import { clearOfFootbridges, footbridge, RAILS } from '@/world/bridges'
import { planDecor } from '@/world/decor'
import { CAROUSEL, planSites } from '@/world/sites'
import { CollisionWorld } from '@/world/collide'
import { PathGraph, kerbWalks } from '@/world/graph'
import { marketWalks } from '@/world/market'
import { Kerbs, type Item } from '@/world/scatter'
import { ChristmasTrees } from '@/environments/ChristmasTrees'
import { Hangings } from '@/environments/Hangings'
import { Landmarks } from '@/environments/Landmarks'
import { buildStreetFurniture } from '@/environments/street'
import type { ScatterSet } from '@/environments/ScatterSet'
import { Input } from '@/player/input'
import { Player, damp } from '@/player/Player'
import { placeAt } from '@/config/places'
import { WISH_VIEW } from '@/config/views'
import { QUALITY, type Quality, type QualityName } from '@/config/quality'
import { useStore } from '@/store'
import { actions } from '@/ui/actions'
import { drawMap } from '@/ui/mapCanvas'
import { Guide } from './guide'
import { Interactions } from './interact'
import { Sound } from './sound'
import { TitleCamera } from './title'
import { Weather } from './weather'
import type { Crowd } from './Crowd'
import type { Fleet } from '@/vehicles/Fleet'

export const BASE = new URL('./', document.baseURI).href
const HARD: Record<string, number> = { lamp_regent: 0.2, lamp_lantern: 0.18, lamp_dolphin: 0.3, phone_box: 0.55, phone_box_k2: 0.6, pillar_box: 0.28, bus_stop: 0.2, advert_column: 0.7, bollard: 0.14, litter_bin: 0.3, belisha_beacon: 0.1, traffic_signal: 0.12, tree0: 0.25, tree1: 0.25, tree2: 0.25 }
export interface Sitter { id: number; x: number; y: number; z: number; h: number; me?: boolean; clip: 'drive' | 'sit' | 'sell' }
/** Something with a frame of its own: crowds, traffic, weather, sound... */
export interface System { update(dt: number, e: Engine): void; dispose?(): void }
export type Director = (dt: number, cam: THREE.PerspectiveCamera) => void

/** Owns the world. React mounts it; everything that moves is stepped from update(). */
export class Engine {
  ground!: THREE.Group; city!: City; stream!: CityStream; hangings!: Hangings; furniture!: ScatterSet; landmarks!: Landmarks; kerbs!: Kerbs; trees!: ChristmasTrees; graph!: PathGraph; items: Item[] = []
  weather!: Weather; sound!: Sound; crowd: Crowd | null = null; fleet: Fleet | null = null; spots = new Interactions(); guide!: Guide
  pipeline: Pipeline; q: Quality; qn: QualityName; time = 0; volGain = 1.12; private volBase = 1; readonly walls = new CollisionWorld(); readonly shadows = new ContactShadows(); input: Input; player: Player; systems: System[] = []
  /** when set, nobody else touches the camera (screenshots, wish scene, title) */
  director: Director | null = null
  /** people sitting in vehicles this frame: feet position, heading, who */
  readonly sitters: Sitter[] = []
  /** where the visitor is, on foot or on wheels */
  readonly focus = new THREE.Vector3(); /** the name of the café one is in */ indoors: string | null = null
  /** set by vehicles: takes over controls and camera while riding */
  ride: { update(dt: number, e: Engine): void; camera(cam: THREE.PerspectiveCamera, dt: number): void; focus: THREE.Vector3; leave?(): void; still?: boolean } | null = null
  /** lets crowds and cars nudge the walker aside */
  nudge: ((x: number, z: number, r: number) => { x: number; z: number }) | null = null
  /** set while the pointer is released on purpose (map, touch, tests) */
  keepUnlocked = false; shutter = false; private fade = 0; private fadeTo = 0; private fadeK = 3; private blend: { p: THREE.Vector3; q: THREE.Quaternion; fov: number; t: number; d: number } | null = null
  constructor(readonly gl: THREE.WebGLRenderer, readonly scene: THREE.Scene, readonly camera: THREE.PerspectiveCamera, qn: QualityName) {
    this.qn = qn; this.q = QUALITY[qn]; this.pipeline = new Pipeline(gl, this.q); gl.toneMapping = THREE.NoToneMapping; gl.info.autoReset = false
    camera.near = 0.08; camera.far = 5000; camera.updateProjectionMatrix()
    this.input = new Input(gl.domElement, (locked) => { const s = useStore.getState(); if (!locked && s.phase === 'playing' && !s.map && !this.keepUnlocked) this.pause() })
    this.player = new Player(this.walls, (x, z) => this.floor(x, z))
  }
  floor(x: number, z: number): number { if (this.indoors) return 0.14; const b = footbridge(x, z); if (b !== null) return b; const k = this.kerbs?.nearest(x, z); return k && k.d < 0 ? 0 : 0.12 }
  async load(progress: (f: number, what: string) => void) {
    progress(0.04, 'Unfolding the map')
    const city = (this.city = parseCity(await (await fetch(BASE + 'data/city.json')).json())); drawMap(city)
    this.stream = new CityStream(city, this.q); this.kerbs = new Kerbs(city); this.landmarks = new Landmarks(BASE)
    for (const b of city.buildings) if (b.chains.length) this.walls.addRing(b.p, 1, b.h)
    for (const r of city.river) for (let i = 0, n = r.length; i < n; i += 2) { const ax = r[i]! / 100, az = r[i + 1]! / 100, dx = r[(i + 2) % n]! / 100 - ax, dz = r[(i + 3) % n]! / 100 - az; for (const [s, t] of clearOfFootbridges(ax, az, ax + dx, az + dz)) this.walls.addSegment(ax + dx * s, az + dz * s, ax + dx * t, az + dz * t, 1.2) }
    for (const r of RAILS) this.walls.addSegment(...r, 1.2)
    for (const r of city.region) this.walls.addRing(r, 0.01)
    const noise = new THREE.TextureLoader().loadAsync(BASE + 'textures/noise.png').then((t) => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; G.uNoise.value = t })
    const surf = Promise.all([loadStripArray(BASE + 'textures/surf_a.webp', true), loadStripArray(BASE + 'textures/surf_b.webp', false)]).then(([a, b]) => { cityUniforms.uSurfA.value = a; cityUniforms.uSurfB.value = b })
    progress(0.16, 'Lighting the lamps')
    await Promise.all([noise, surf, loadVolume(BASE).then(() => { this.volBase = G.uVolGain.value }), this.landmarks.init(this.walls)])
    progress(0.4, 'Raising the shopfronts')
    const { ground } = await this.stream.ready
    this.ground = await loadGround(BASE, ground); this.scene.add(this.stream.root, this.ground, makeSky(), this.landmarks.root)
    progress(0.6, 'Hanging the angels')
    const decor = planDecor(city); this.hangings = new Hangings(decor); this.trees = new ChristmasTrees(decor.trees, this.walls); this.scene.add(this.hangings.root, this.trees.root)
    const f = await buildStreetFurniture(BASE, city, ground.beacons, 1); this.furniture = f.set; this.items = f.items; this.scene.add(f.set.root)
    for (const it of f.items) { const r = HARD[it.kind]; if (r) this.walls.addCircle(it.x, it.z, r) }
    this.pipeline.onMirror = (on) => { this.stream.mirrorPass(on); G.uPx.value *= on ? this.q.mirror : 1 / this.q.mirror }
    for (const s of planSites(city).stalls) { const [w, d, f] = s.kind === 'cart_chestnut' ? [0.75, 0.55, 0.6] : [1.55, 1.15, 1.42], c = Math.cos(s.yaw), n = Math.sin(s.yaw); this.walls.addRing([[-w, -d], [w, -d], [w, f], [-w, f]].flatMap(([x, z]) => [s.x + x! * c + z! * n, s.z - x! * n + z! * c]), 1, 3) }
    this.walls.addRing(Array.from({ length: 16 }, (_, i) => [CAROUSEL.x + Math.sin(i * 0.3927) * CAROUSEL.r, CAROUSEL.z + Math.cos(i * 0.3927) * CAROUSEL.r]).flat(), 1, 3)
    progress(0.72, 'Finding the way')
    this.graph = new PathGraph({ walks: [...city.walks, ...marketWalks(), ...kerbWalks(city, this.walls)] }, this.walls, (x, z) => { const k = this.kerbs.nearest(x, z); return !!k && k.d < -0.3 }); this.weather = new Weather(this.qn === 'low' ? 3500 : 9000); this.guide = new Guide(this.graph); this.sound = new Sound(city.river); this.scene.add(this.weather.root, this.guide.root, this.shadows.mesh)
    this.systems.push(this.weather, this.spots, this.guide, this.sound); this.wire()
    const { populate } = await import('./populate'); await populate(this, progress)
    progress(1, 'Welcome')
  }
  /** connects the interface to the world */
  private wire() {
    const S = useStore.getState
    actions.begin = () => { void this.sound.unlock(); const t = this.director; S().set({ phase: 'playing', panel: 'none' }); this.director = null; if (t) this.glide(3.2); this.lock() }
    actions.resume = () => { void this.sound.unlock(); S().set({ phase: 'playing', map: false, panel: 'none' }); this.lock() }
    actions.pause = () => this.pause()
    actions.travel = (x, z, yaw) => { S().set({ phase: 'playing' }); this.lock(); void this.travel(x, z, yaw) }
    actions.guide = (x, z, name) => this.guide.to(x, z, name); actions.clearGuide = () => this.guide.clear(); actions.route = () => this.guide.route
    actions.pose = () => ({ x: this.focus.x, z: this.focus.z, yaw: -this.camera.rotation.y }); actions.press = (c) => { this.input.press(c) }; actions.photo = () => { this.shutter = true }
    actions.wish = () => void this.wish(); actions.endWish = () => void this.endWish()
  }
  private lock() { if (!S().touch && !this.keepUnlocked) this.input.lock(); function S() { return useStore.getState() } }
  pause() { this.input.unlock(); useStore.getState().set({ phase: 'paused', prompt: null }) }
  /** ease from wherever the camera is now to wherever it is told to go next */
  glide(d = 0.9) { this.blend = { p: this.camera.position.clone(), q: this.camera.quaternion.clone(), fov: this.camera.fov, t: 0, d } }
  async curtain(down: boolean, seconds = 0.6) { this.fadeTo = down ? 1 : 0; this.fadeK = 1 / seconds; await new Promise((r) => setTimeout(r, seconds * 1000 + 40)) }
  private async wait(x: number, z: number, most = 9000) { const t = performance.now(); do await new Promise((r) => setTimeout(r, 120)); while (!this.settled(x, z) && performance.now() - t < most) }
  async travel(x: number, z: number, deg: number) { await this.curtain(true); this.ride?.leave?.(); this.ride = null; this.indoors = null; this.player.walls = this.walls; useStore.getState().set({ riding: null, seated: false, card: null }); this.player.place(x, z, deg * 0.0174533); this.guide.clear(); this.blend = null; await this.wait(x, z); await this.curtain(false, 1) }
  hintWish() { const s = useStore.getState(); s.set({ wishFound: true }); setTimeout(() => { s.set({ toast: 'Something is waiting for you by the river. You will find it on the pause page.' }); setTimeout(() => s.set({ toast: null }), 9000) }, 14000) }
  async wish() {
    const s = useStore.getState(); this.input.unlock(); await this.curtain(true, 1.2); s.set({ phase: 'wish', panel: 'none', map: false, card: null, prompt: null, wishFound: true }); void this.sound.unlock(); this.sound.wish(true); this.weather.boost = 0.62
    const V = WISH_VIEW, back = { x: this.player.pos.x, z: this.player.pos.z, yaw: this.player.yaw }; this.back = back; this.player.place(V.stand[0], V.stand[1], V.yaw * 0.0174533); let t = 0
    this.director = (dt, c) => { t += dt; const k = 1 - Math.exp(-t / 26); c.position.set(V.from[0] + (V.to[0] - V.from[0]) * k, V.from[1] + (V.to[1] - V.from[1]) * k + Math.sin(t * 0.23) * 0.02, V.from[2] + (V.to[2] - V.from[2]) * k); c.fov = V.fov; c.updateProjectionMatrix(); c.lookAt(V.look[0], V.look[1] + Math.sin(t * 0.11) * 0.4, V.look[2]); c.updateMatrixWorld() }
    await this.wait(V.stand[0], V.stand[1]); await this.curtain(false, 3)
  }
  private back: { x: number; z: number; yaw: number } | null = null
  async endWish() { await this.curtain(true, 1.4); this.sound.wish(false); this.weather.boost = 0; this.director = null; const b = this.back; if (b) this.player.place(b.x, b.z, b.yaw); useStore.getState().set({ phase: 'playing' }); await this.wait(this.player.pos.x, this.player.pos.z, 5000); await this.curtain(false, 1.4) }
  showTitle() { this.director = new TitleCamera(this).step; useStore.getState().set({ phase: 'title', prompt: null, card: null }) }
  setQuality(qn: QualityName) { if (qn === this.qn) return; this.qn = qn; this.q = QUALITY[qn]; this.pipeline.setQuality(this.q); this.stream.q = this.q }
  /** everything near a point is modelled and loaded */
  settled(x: number, z: number) { return this.stream.missing(Math.min(this.q.near, 70)) === 0 && !this.landmarks.pending(x, z) }
  private dry = false
  /** run the world ahead without drawing it (tests) */
  simulate(seconds: number, dt = 1 / 30) { this.dry = true; for (let t = 0; t < seconds; t += dt) this.update(dt); this.dry = false }
  update(dt: number) {
    const s = useStore.getState(), st = s.settings, playing = s.phase === 'playing' && !s.map; this.input.enabled = playing
    this.time += dt; G.uTime.value = this.time; const cam = this.camera
    if (s.phase === 'title' && !this.director) this.showTitle()
    if (this.director) { this.director(dt, cam); if (s.phase !== 'wish') this.focus.copy(this.player.pos) }
    else {
      if (playing) {
        if (this.input.hit('KeyM')) { s.set({ map: true }); this.input.unlock() } if (this.input.hit('KeyP')) this.shutter = true
        if (this.ride) this.ride.update(dt, this)
        else { this.player.look(this.input, st.sensitivity, st.invertY); if (this.input.hit('KeyC')) s.set({ view: s.view === 'third' ? 'first' : 'third' }); this.player.view = this.indoors ? 'first' : s.view; this.player.step(dt, this.input, this.nudge ?? undefined); if (s.seated !== !!this.player.seat) s.set({ seated: !!this.player.seat }) }
      }
      if (this.ride) { this.ride.camera(cam, dt); this.focus.copy(this.ride.focus) } else { this.player.camera(cam, dt, st.fov, st.headBob); this.focus.copy(this.player.pos) }
      const name = this.indoors ?? placeAt(this.focus.x, this.focus.z)?.name ?? 'London'; if (name !== s.place) s.set({ place: name })
    }
    const b = this.blend; if (b) { b.t += dt; const k = Math.min(1, b.t / b.d), u = k * k * k * (k * (k * 6 - 15) + 10); cam.position.lerpVectors(b.p, cam.position.clone(), u); cam.quaternion.copy(b.q.clone().slerp(cam.quaternion.clone(), u)); cam.fov = b.fov + (cam.fov - b.fov) * u; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); if (k >= 1) this.blend = null }
    G.uPx.value = G.uResolution.value.y / (2 * Math.tan((cam.fov * Math.PI) / 360))
    this.sitters.length = 0; this.shadows.begin(); for (const y of this.systems) y.update(dt, this); this.shadows.end()
    G.uVolGain.value = this.volBase * this.volGain
    this.stream.update(cam); cullGround(this.ground, cam.position.x, cam.position.z); this.hangings.update(cam); this.furniture.update(cam); this.landmarks.update(cam.position, 17.5 * 60 + G.uTime.value / 60); this.trees.update(cam.position)
    // One mirror: the wet street while there is a street to see, the Thames once you stand at its edge or above it.
    G.uMirrorY.value = this.mirrorLevel()
    this.fade = this.fadeTo > this.fade ? Math.min(this.fadeTo, this.fade + dt * this.fadeK) : Math.max(this.fadeTo, this.fade - dt * this.fadeK); this.pipeline.grade.uFade.value = this.flash > 0 ? 0.85 : this.fade * this.fade * (3 - 2 * this.fade); this.flash -= dt
    if (this.dry) { this.input.endFrame(); return }
    this.pipeline.render(this.scene, cam); if (this.shutter) this.develop(); this.input.endFrame()
  }
  private flash = 0; private mirrorAt = 0.12
  private mirrorLevel(): number {
    if (this.indoors) return this.mirrorAt; const c = this.camera, k = this.kerbs?.nearest(c.position.x, c.position.z), d = c.getWorldDirection(new THREE.Vector3()), l = Math.hypot(d.x, d.z) || 1, free = this.water(c.position.x + (d.x / l) * 9, c.position.z + (d.z / l) * 9) || this.water(c.position.x + (d.x / l) * 26, c.position.z + (d.z / l) * 26)
    this.mirrorAt = free ? -5 : k && k.d < 1.2 ? 0 : 0.12; return this.mirrorAt
  }
  /** is this point over the Thames? */
  water(x: number, z: number): boolean { let c = false; for (const p of this.city.river) for (let i = 0, n = p.length, j = n - 2; i < n; j = i, i += 2) { const zi = p[i + 1]! / 100, zj = p[j + 1]! / 100; if (zi > z !== zj > z && x < ((p[j]! / 100 - p[i]! / 100) * (z - zi)) / (zj - zi) + p[i]! / 100) c = !c } return c }
  /** a photograph becomes a postcard */
  private develop() {
    this.shutter = false; this.flash = 0.09; this.sound?.play('camera'); const s = useStore.getState(), src = this.gl.domElement, w = 960, h = 640, k = Math.max(w / src.width, h / src.height), c = document.createElement('canvas'); c.width = w; c.height = h
    c.getContext('2d')!.drawImage(src, (w - src.width * k) / 2, (h - src.height * k) / 2, src.width * k, src.height * k); const name = this.indoors ?? placeAt(this.focus.x, this.focus.z)?.name ?? 'London'
    s.set({ postcards: [...s.postcards, `${name}|${c.toDataURL('image/jpeg', 0.84)}`].slice(-16), toast: `A postcard from ${name}` }); setTimeout(() => useStore.getState().set({ toast: null }), 2600)
  }
  dispose() { this.input.dispose(); for (const y of this.systems) y.dispose?.() }
}
export { damp }
