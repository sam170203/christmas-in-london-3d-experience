// Compress raw GLBs (webp textures, quantisation, meshopt) and write vehicles.json + swap blinds.
// node pack.mjs RAW_DIR OUT_DIR [name ...]     needs @gltf-transform/{core,extensions,functions}, sharp, meshoptimizer
import { createRequire } from 'node:module'
import fs from 'node:fs'
import path from 'node:path'
import { pathToFileURL } from 'node:url'

const req = createRequire(path.join(process.env.GT || process.cwd(), 'x.js'))
const load = (m) => import(pathToFileURL(req.resolve(m)).href)
const { NodeIO } = await load('@gltf-transform/core')
const { ALL_EXTENSIONS, EXTMeshoptCompression } = await load('@gltf-transform/extensions')
const { reorder, quantize, textureCompress, dedup } = await load('@gltf-transform/functions')
const { MeshoptEncoder, MeshoptDecoder } = await load('meshoptimizer')
const sharp = (await load('sharp')).default
await MeshoptEncoder.ready
await MeshoptDecoder.ready

const [raw, out, ...only] = process.argv.slice(2)
fs.mkdirSync(out, { recursive: true })
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })

async function pack(src, dst) {
  const doc = await io.read(src)
  await doc.transform(
    dedup({ propertyTypes: ['Texture', 'Accessor'] }),
    textureCompress({ encoder: sharp, targetFormat: 'webp', quality: 86, effort: 6 }),
    reorder({ encoder: MeshoptEncoder, target: 'size' }),
    // 14-bit positions (< 1 mm on a bus), 12-bit normals for clean reflections, 12-bit linear colours for dark trim
    quantize({ quantizePosition: 14, quantizeNormal: 12, quantizeTexcoord: 12, quantizeColor: 12, quantizeGeneric: 10, quantizationVolume: 'mesh' }),
  )
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER })
  await io.write(dst, doc)
  return fs.statSync(dst).size
}

const order = ['bus', 'cab', 'car', 'saloon', 'hatch', 'suv', 'van', 'bus_modern', 'bicycle', 'pedicab']
const jp = path.join(out, 'vehicles.json')
const J = fs.existsSync(jp) ? JSON.parse(fs.readFileSync(jp, 'utf8')) : {}
Object.assign(J, {
  version: 1,
  units: 'metres, radians; glTF axes: +Y up, front of the vehicle +Z, +X is the vehicle\'s left (UK kerb side), origin on the ground at the centre',
  notes: {
    wheels: 'wheel_FL/FR/RL/RR: origin at the hub. Roll = rotation about local X (positive drives forwards); steer = rotation about Y, use order YXZ',
    steeringWheel: 'steering_wheel: multiply its rest rotation by a turn about its own local Y (localAxis); `axis` is that column axis in vehicle space, pointing at the driver',
    points: 'empties, also present as nodes in the full model. Cameras look along +Z',
    lods: 'lod0 = full model with named nodes; lod1/lod2 = one node `body`, at most three materials, colours in COLOR_0 (linear)',
    color0: 'COLOR_0 is linear (glTF standard): baked occlusion, multiplied by the part colour on trim and trim_gloss',
    light: 'buses only: vertex attribute _LIGHT (`_light` in three.js), linear RGB irradiance of the saloon lamps on interior meshes: add baseColor * COLOR_0 * _light * lightScale while the interior lights are on',
  },
  attribution: 'Original models made for this project (tools/vehicles). Lettering set in SIL OFL 1.1 fonts, see tools/vehicles/README.md',
})
J.vehicles ??= {}
for (const n of order) {
  const part = path.join(raw, n + '.part.json')
  if ((only.length && !only.includes(n)) || !fs.existsSync(part)) continue
  const v = JSON.parse(fs.readFileSync(part, 'utf8'))
  v.files = {}
  v.bytes = {}
  for (const [k, s] of [['lod0', ''], ['lod1', '.lod1'], ['lod2', '.lod2']]) {
    const f = `${n}${s}.glb`
    v.bytes[k] = await pack(path.join(raw, `${n}${s}_raw.glb`), path.join(out, f))
    v.files[k] = f
  }
  if (n.startsWith('bus')) v.lightScale = 1.6
  J.vehicles[n] = v
  console.log(n, v.triangles, v.bytes)
}
J.vehicles = Object.fromEntries(order.filter((n) => J.vehicles[n]).map((n) => [n, J.vehicles[n]]))
// street props that are not vehicles live under `props`
for (const n of ['carousel']) {
  const part = path.join(raw, n + '.prop.json')
  if ((only.length && !only.includes(n)) || !fs.existsSync(part)) continue
  const v = { ...JSON.parse(fs.readFileSync(part, 'utf8')), files: { lod0: n + '.glb', lod1: n + '.lod1.glb' }, bytes: {} }
  for (const k of ['lod0', 'lod1']) v.bytes[k] = await pack(path.join(raw, v.files[k].replace('.glb', '_raw.glb')), path.join(out, v.files[k]))
  ;(J.props ??= {})[n] = v
  console.log(n, v.triangles, v.bytes)
}
const blinds = path.join(raw, 'blinds')
if (fs.existsSync(blinds)) {
  fs.mkdirSync(path.join(out, 'blinds'), { recursive: true })
  J.blinds = {}
  for (const f of fs.readdirSync(blinds).filter((f) => f.endsWith('.png')).sort()) {
    const w = f.replace('.png', '.webp')
    await sharp(path.join(blinds, f)).webp({ quality: 88 }).toFile(path.join(out, 'blinds', w))
    const [route, where] = f.replace('.png', '').split('.')
    ;(J.blinds[route] ??= {})[where] = 'blinds/' + w
  }
}
fs.writeFileSync(jp, JSON.stringify(J, null, 1))
