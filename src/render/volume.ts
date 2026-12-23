import * as THREE from 'three'
import { G } from './globals'
import { pixels } from './surfaces'
interface VolumeMeta { min: [number, number]; size: [number, number]; n: [number, number, number]; gain: number }
/** Unpack a 2 x 5 atlas of horizontal slices into a 3D texture. */
async function volume(url: string, layers: number): Promise<THREE.Data3DTexture> {
  const { data, w, h } = await pixels(url), W = w / 2, H = h / (layers / 2), out = new Uint8Array(W * H * layers * 4)
  for (let k = 0; k < layers; k++) { const ox = (k % 2) * W, oy = (k >> 1) * H; for (let y = 0; y < H; y++) out.set(data.subarray(((oy + y) * w + ox) * 4, ((oy + y) * w + ox + W) * 4), (k * H + y) * W * 4) }
  const t = new THREE.Data3DTexture(out, W, H, layers); t.format = THREE.RGBAFormat; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 4; t.needsUpdate = true
  return t
}
export async function loadVolume(base: string) {
  const m: VolumeMeta = await (await fetch(base + 'data/volume.json')).json()
  const [a, b] = await Promise.all([volume(base + 'textures/vol_a.webp', m.n[2]), volume(base + 'textures/vol_b.webp', m.n[2])])
  G.uVolA.value = a; G.uVolB.value = b; G.uVolMin.value.fromArray(m.min); G.uVolInv.value.set(1 / m.size[0], 1 / m.size[1]); G.uVolGain.value = m.gain * 0.5
}
