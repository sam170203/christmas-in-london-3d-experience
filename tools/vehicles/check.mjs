// Load every delivered GLB in three.js under headless Chromium: nodes, size, orientation, console errors, screenshots.
// GT=<dir with node_modules of three + playwright> node check.mjs MODELS_DIR SHOT_DIR [name ...]
import { createRequire } from 'node:module'
import http from 'node:http'
import fs from 'node:fs'
import path from 'node:path'
import { pathToFileURL } from 'node:url'
const GT = process.env.GT || process.cwd()
const req = createRequire(path.join(GT, 'x.js'))
const { chromium } = await import(pathToFileURL(req.resolve('playwright')).href).then((m) => m.default ?? m)
const [dir, shots, ...only] = process.argv.slice(2)
fs.mkdirSync(shots, { recursive: true })
const page_ = `<!doctype html><body style="margin:0;background:#000"><script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
const W = 960, H = 600
const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true })
r.setSize(W, H); r.toneMapping = THREE.ACESFilmicToneMapping; document.body.append(r.domElement)
const env = new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(), .03).texture
const L = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
window.run = async (url, light) => {
  const g = await L.loadAsync(url)
  const s = new THREE.Scene(); s.background = new THREE.Color(0x1a2028); s.environment = env; s.environmentIntensity = .55
  g.scene.traverse(o => { if (o.isMesh && !o.material.name.startsWith('glass')) o.material.side = THREE.FrontSide })
  s.add(g.scene); const d = new THREE.DirectionalLight(0xfff0dd, 1.6); d.position.set(4, 7, 6); s.add(d)
  const f = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.MeshStandardMaterial({ color: 0x20242a, roughness: .35 })); f.rotation.x = -Math.PI / 2; s.add(f)
  if (window.NIGHT) { s.background.set(0x2a3442); s.environmentIntensity = .035; d.intensity = .02; f.material.emissive.set(0x2a2622) }
  // like the app: one dressed copy per source material, lit or not according to the first mesh that uses it
  const seen = new Map()
  if (light) g.scene.traverse(o => { if (!o.isMesh) return; const src = o.material; if (seen.has(src)) { o.material = seen.get(src); return }
    const m = o.material = src.clone(); seen.set(src, m); if (o.geometry.attributes._light) { m.onBeforeCompile = h => {
    h.vertexShader = 'attribute vec3 _light; varying vec3 vL;\\n' + h.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\\n vL = _light;')
    h.fragmentShader = 'varying vec3 vL;\\n' + h.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\\n totalEmissiveRadiance += diffuseColor.rgb * vL * ' + light.toFixed(2) + ';') } } })
  g.scene.updateMatrixWorld(true)
  const b = new THREE.Box3().setFromObject(g.scene), n = {}, mats = new Set(); let tri = 0, calls = 0
  g.scene.traverse(o => { if (o.name) n[o.name] = o.getWorldPosition(new THREE.Vector3()).toArray().map(v => +v.toFixed(3)); if (o.isMesh) { calls++; tri += o.geometry.index.count / 3; mats.add(o.material.name) } })
  window.S = { s, g, b }
  const sw = g.scene.getObjectByName('steering_wheel')
  const axis = sw ? new THREE.Vector3(0, 1, 0).applyQuaternion(sw.quaternion).toArray().map(v => +v.toFixed(3)) : null
  return { min: b.min.toArray(), max: b.max.toArray(), nodes: n, tri, calls, mats: [...mats], axis, cams: Object.keys(n).filter(k => k.startsWith('cam')) }
}
window.night = (v) => { window.NIGHT = v }
window.view = (p, t, fov) => { const c = new THREE.PerspectiveCamera(fov, W / H, .03, 100); c.position.set(...p); c.lookAt(...t); r.render(S.s, c); return r.domElement.toDataURL('image/png') }
window.spin = (a, b) => { for (const k of ['wheel_FL', 'wheel_FR', 'wheel_RL', 'wheel_RR']) { const o = S.g.scene.getObjectByName(k); if (!o) continue; o.rotation.order = 'YXZ'; o.rotation.x = a; if (k[6] === 'F') o.rotation.y = b }
  const w = S.g.scene.getObjectByName('steering_wheel'); if (w) w.rotateY(b * 3) }
window.ready = true
</script>`
const mime = { '.js': 'text/javascript', '.glb': 'model/gltf-binary', '.wasm': 'application/wasm' }
const srv = http.createServer((q, a) => {
  const u = decodeURIComponent(q.url.split('?')[0])
  if (u === '/') return a.writeHead(200, { 'content-type': 'text/html' }).end(page_)
  const f = u.startsWith('/three/') ? path.join(GT, 'node_modules', u) : path.join(dir, u)
  if (!fs.existsSync(f)) return a.writeHead(404).end()
  a.writeHead(200, { 'content-type': mime[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(a)
}).listen(0)
const port = srv.address().port
const br = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] })
const pg = await br.newPage({ viewport: { width: 960, height: 600 } })
const errs = []
pg.on('console', (m) => ['error', 'warning'].includes(m.type()) && !/favicon|GPU stall|404/.test(m.text()) && errs.push(m.text()))
pg.on('pageerror', (e) => errs.push(String(e)))
await pg.goto(`http://127.0.0.1:${port}/`)
await pg.waitForFunction('window.ready')
if (process.env.NIGHT) await pg.evaluate(() => night(true))
const J = JSON.parse(fs.readFileSync(path.join(dir, 'vehicles.json'), 'utf8'))
const save = (n, u) => fs.writeFileSync(path.join(shots, n + '.png'), Buffer.from(u.split(',')[1], 'base64'))
let bad = 0
for (const [n, v] of Object.entries(J.vehicles)) {
  if (only.length && !only.includes(n)) continue
  for (const k of ['lod0', 'lod1', 'lod2']) {
    const i = await pg.evaluate(([u, l]) => run(u, l), ['/' + v.files[k], v.lightScale || 0])
    const sz = [i.max[0] - i.min[0], i.max[1] - i.min[1], i.max[2] - i.min[2]]
    const p = []
    if (Math.abs(sz[2] - v.length) > (k === 'lod2' ? .25 : .15)) p.push(`length ${sz[2].toFixed(2)} vs ${v.length}`)
    if (Math.abs(i.min[1]) > .02) p.push(`ground ${i.min[1].toFixed(3)}`)
    if (i.tri !== v.triangles[k]) p.push(`tris ${i.tri} vs ${v.triangles[k]}`)
    if (k === 'lod0') {
      for (const [w, q] of [...Object.entries(v.wheels || {}), ...Object.entries(v.points || {})]) if (!i.nodes[w] || Math.hypot(...q.map((x, j) => x - i.nodes[w][j])) > .003) p.push(`node ${w}`)
      if (v.points?.light_head_L && !(v.points.light_head_L[2] > 0 && v.points.light_head_L[0] > 0)) p.push('front is not +Z')
      if (v.steeringWheel && Math.hypot(...v.steeringWheel.axis.map((x, j) => x - i.axis[j])) > .01) p.push(`steering axis ${i.axis}`)
    } else if (i.mats.length > 3) p.push('materials ' + i.mats)
    bad += p.length
    console.log(n, k, 'size', sz.map((x) => x.toFixed(2)).join(' x '), 'tris', i.tri, 'draws', i.calls, 'mats', i.mats.length, p.length ? 'PROBLEMS ' + p.join('; ') : 'ok')
    const L = v.length, h = v.height
    save(`${n}.${k}.f34`, await pg.evaluate((a) => view(...a), [[L * .62, h * .85 + .2, L * .95], [0, h * .42, 0], 34]))
    save(`${n}.${k}.r34`, await pg.evaluate((a) => view(...a), [[-L * .62, h * .85 + .2, -L * .95], [0, h * .42, 0], 34]))
    if (k === 'lod0') {
      for (const c of i.cams) for (const [t, a] of [['', 0], ['.l60', 60], ['.r60', -60]]) {
        // whoever sits upstairs must see walls, not the back of one-sided paint: glass aside, everything is drawn front faces only
        const e = v.points[c], y = (a * Math.PI) / 180
        save(`${n}.${c}${t}`, await pg.evaluate((q) => view(...q), [e, [e[0] + Math.sin(y), e[1] - .12, e[2] + Math.cos(y)], 72]))
      }
      if (v.wheels) { await pg.evaluate(() => spin(.7, .45)); save(`${n}.steer`, await pg.evaluate((a) => view(...a), [[L * .62, h * .5, L * .95], [0, h * .3, L * .1], 30])) }
    }
  }
}
for (const [n, v] of Object.entries(J.props || {})) {
  if (only.length && !only.includes(n)) continue
  for (const k of Object.keys(v.files)) {
    const i = await pg.evaluate((u) => run(u, 0), '/' + v.files[k])
    const p = []
    if (i.tri !== v.triangles[k]) p.push(`tris ${i.tri} vs ${v.triangles[k]}`)
    if (Math.abs(i.min[1]) > .02) p.push(`ground ${i.min[1].toFixed(3)}`)
    for (const [w, q] of Object.entries(v.points)) if (!i.nodes[w] || Math.hypot(...q.map((x, j) => x - i.nodes[w][j])) > .003) p.push(`node ${w}`)
    const cam = [[7, 2.2, 9], [0, 2.7, 0], 42]
    save(`${n}.${k}`, await pg.evaluate((a) => view(...a), cam))
    const under = await pg.evaluate((name) => { const o = S.g.scene.getObjectByName(name); if (!o) return null; o.rotation.y = -.35; let c = 0; o.traverse((m) => { if (m.isMesh) c++ }); return { c, at: o.position.toArray() } }, v.spin.node)
    if (!under?.c || Math.hypot(under.at[0], under.at[2]) > .001) p.push('spin node ' + JSON.stringify(under))
    save(`${n}.${k}.turned`, await pg.evaluate((a) => view(...a), cam))
    bad += p.length
    console.log(n, k, 'size', i.max.map((x, j) => (x - i.min[j]).toFixed(2)).join(' x '), 'tris', i.tri, 'draws', i.calls, 'meshes under spin', under?.c, p.length ? 'PROBLEMS ' + p.join('; ') : 'ok')
  }
}
console.log('console problems:', errs.length, [...new Set(errs)].slice(0, 8))
console.log(bad ? `${bad} PROBLEMS` : 'ALL OK')
await br.close(); srv.close()
