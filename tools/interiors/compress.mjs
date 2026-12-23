// Merge by material, quantise, webp textures, meshopt.   node compress.mjs MODULES_DIR IN.glb OUT.glb
// MODULES_DIR has @gltf-transform/{core,extensions,functions}, sharp and meshoptimizer installed.
import { createRequire } from 'node:module'
import { pathToFileURL } from 'node:url'
import { statSync } from 'node:fs'
const [, , dir, src, dst] = process.argv, req = createRequire(dir + '/x.js'), load = async m => import(pathToFileURL(req.resolve(m)).href)
const pick = m => m.default ?? m
const { NodeIO } = await load('@gltf-transform/core').then(m => m.NodeIO ? m : pick(m))
const X = await load('@gltf-transform/extensions').then(m => m.ALL_EXTENSIONS ? m : pick(m)), F = await load('@gltf-transform/functions').then(m => m.quantize ? m : pick(m))
const { MeshoptEncoder, MeshoptDecoder } = await load('meshoptimizer'), sharp = pick(await load('sharp'))
await MeshoptEncoder.ready; await MeshoptDecoder.ready
const io = new NodeIO().registerExtensions(X.ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
const d = await io.read(src)
await d.transform(F.dedup(), F.prune({ keepLeaves: true, keepAttributes: true }), F.textureCompress({ encoder: sharp, targetFormat: 'webp', quality: 86, resize: [1024, 1024] }),
  F.weld(), F.reorder({ encoder: MeshoptEncoder }), F.quantize({ quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 14 }))
d.createExtension(X.EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: X.EXTMeshoptCompression.EncoderMethod.QUANTIZE })
await io.write(dst, d)
let tris = 0, prims = 0
for (const m of d.getRoot().listMeshes()) for (const p of m.listPrimitives()) { prims++; tris += p.getIndices().getCount() / 3 }
console.log(dst, (statSync(dst).size / 1024 | 0) + ' KB', tris + ' triangles', prims + ' primitives')
