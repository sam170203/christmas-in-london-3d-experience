import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
import type { GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js'
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), cache = new Map<string, Promise<GLTF>>()
export function loadModel(url: string): Promise<GLTF> { let p = cache.get(url); if (!p) cache.set(url, (p = loader.loadAsync(url))); return p }
