import * as THREE from 'three'
import type { QualityName } from '@/config/quality'
import { cityUniforms as U } from './cityMaterial'
import { pixels } from './surfaces'
interface Strip { first: number; count: number; colour: string; depth: string; backdrop: string; lo: { colour: string; depth: string; backdrop: string } }
interface Pack { layers: number; files: Strip[]; items: { id: string; layer: number; gain: number }[] }
async function stack(urls: string[], first: number[], layers: number, counts: number[], srgb: boolean, mips: boolean): Promise<THREE.DataArrayTexture> {
  const px = await Promise.all(urls.map(pixels)), w = px[0]!.w, h = Math.round(px[0]!.h / counts[0]!), data = new Uint8Array(w * h * 4 * layers); px.forEach((p, i) => data.set(p.data.subarray(0, w * h * 4 * counts[i]!), w * h * 4 * first[i]!))
  const t = new THREE.DataArrayTexture(data, w, h, layers); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping
  t.magFilter = mips ? THREE.LinearFilter : THREE.NearestFilter; t.minFilter = mips ? THREE.LinearMipmapLinearFilter : THREE.NearestFilter; t.generateMipmaps = mips; t.anisotropy = mips ? 4 : 1; t.needsUpdate = true; return t
}
async function pack(base: string, name: 'windows' | 'rooms', small: boolean) {
  const dir = base + 'textures/windows/', p: Pack = await (await fetch(dir + name + '.json')).json(), first = p.files.map((f) => f.first), n = p.files.map((f) => f.count), of = (k: 'colour' | 'depth' | 'backdrop', lo: boolean) => p.files.map((f) => dir + (lo ? f.lo[k] : f[k]))
  const [a, d, b] = await Promise.all([stack(of('colour', small), first, p.layers, n, true, true), stack(of('depth', small), first, p.layers, n, false, false), stack(of('backdrop', small), first, p.layers, n, true, true)]); return { p, a, d, b }
}
/** Shop windows, the rooms upstairs and the names over the doors. Until they are here the shader makes up simple rooms. */
export async function loadDioramas(base: string, q: QualityName) {
  const small = q === 'low' || q === 'medium'; U.uReliefSteps.value = q === 'low' ? 16 : q === 'medium' ? 26 : 40
  const signs = new THREE.TextureLoader().loadAsync(base + 'textures/signs.webp').then((t) => { t.colorSpace = THREE.NoColorSpace; t.flipY = false; t.anisotropy = 8; t.minFilter = THREE.LinearMipmapLinearFilter; U.uSigns.value = t; U.uHasSigns.value = 1 })
  const windows = pack(base, 'windows', small).then(({ p, a, d, b }) => { U.uWinA.value = a; U.uWinD.value = d; U.uWinB.value = b; for (const i of p.items) U.uWinGain.value[Number(i.id.slice(4))]?.set(i.layer, i.gain); U.uHasWin.value = 1 })
  const rooms = pack(base, 'rooms', true).then(({ p, a, d, b }) => { U.uRoomA.value = a; U.uRoomD.value = d; U.uRoomB.value = b; for (const i of p.items) U.uRoomGain.value[i.layer] = i.gain; U.uHasRoom.value = p.layers })
  await Promise.all([signs, windows, rooms])
}
