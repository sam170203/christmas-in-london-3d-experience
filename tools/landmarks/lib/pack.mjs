// node pack.mjs in.glb out.glb : reorder + quantise + meshopt, attributes untouched (UV1 must stay TEXCOORD_1)
import { createRequire } from 'module';
const require = createRequire(process.env.LM_SCRATCH + '/gt/x.js');
const { NodeIO } = require('@gltf-transform/core');
const { ALL_EXTENSIONS, EXTMeshoptCompression, EXTTextureWebP } = require('@gltf-transform/extensions');
const { reorder, quantize, dedup, prune } = require('@gltf-transform/functions');
const { MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier } = require('meshoptimizer');
const sharp = require('sharp');
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(process.argv[2]);
for (const t of doc.getRoot().listTextures()) {
  t.setImage(new Uint8Array(await sharp(Buffer.from(t.getImage())).webp({ quality: 88 }).toBuffer())).setMimeType('image/webp');
}
if (doc.getRoot().listTextures().length) doc.createExtension(EXTTextureWebP).setRequired(true);
if (process.env.LM_BUDGET) { // {"mesh name": triangles, "*": ratio, "err": metres}: simplify distant versions
  await MeshoptSimplifier.ready; MeshoptSimplifier.useExperimentalFeatures = true; const B = JSON.parse(process.env.LM_BUDGET), rep = {};
  for (const mesh of doc.getRoot().listMeshes()) {
    const ps = mesh.listPrimitives(), tot = ps.reduce((a, p) => a + p.getIndices().getCount(), 0) / 3, k = (B[mesh.getName()] ?? tot * (B['*'] ?? 1)) / tot; if (k >= 1) continue; let n1 = 0;
    for (const p of ps) {
      const pos = p.getAttribute('POSITION'), P = new Float32Array(pos.getArray()), N = new Float32Array(p.getAttribute('NORMAL').getArray()), I = new Uint32Array(p.getIndices().getArray()), scale = MeshoptSimplifier.getScale(P, 3);
      let [J] = MeshoptSimplifier.simplifyWithAttributes(I, P, 3, N, 3, [.25, .25, .25], null, Math.max(6, Math.floor(I.length / 3 * k) * 3), (B.err ?? .03) / Math.max(scale, 1e-6), ['Prune']);
      n1 += J.length / 3; if (!J.length) { mesh.removePrimitive(p); continue; }
      const map = new Map(), K = new Uint32Array(J.length); J.forEach((v, i) => { if (!map.has(v)) map.set(v, map.size); K[i] = map.get(v); }); const src = [...map.keys()];
      for (const s of p.listSemantics()) { const a = p.getAttribute(s), e = a.getElementSize(), A = a.getArray(), O = new A.constructor(src.length * e); src.forEach((v, i) => { for (let c = 0; c < e; c++) O[i * e + c] = A[v * e + c]; }); p.setAttribute(s, a.clone().setArray(O)); }
      p.setIndices(p.getIndices().clone().setArray(K));
    }
    rep[mesh.getName()] = [tot, n1];
  }
  console.log('simplified', JSON.stringify(rep)); await doc.transform(prune({ keepAttributes: true, keepIndices: true, keepLeaves: true, keepExtras: true }));
}
await doc.transform(dedup(), reorder({ encoder: MeshoptEncoder }),
  quantize({ quantizePosition: 15, quantizeNormal: 10, quantizeTexcoord: 15, quantizeColor: 8, quantizationVolume: 'mesh' }));
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
await io.write(process.argv[3], doc);
