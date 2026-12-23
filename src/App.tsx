import { useEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import type * as THREE from 'three'
import { Engine } from './systems/engine'
import { Adaptive, guessQuality } from './systems/adaptive'
import { QUALITY, type QualityName } from './config/quality'
import { useStore } from './store'
import { UI } from './ui/UI'

const params = new URLSearchParams(location.search), W = window as never as Record<string, unknown>
const shot = params.get('shot')?.split(',').map(Number)
/** Deterministic still for tests: draws only once everything near the camera has arrived. */
function still(e: Engine, n: { current: number }) {
  const c = e.camera, [x, y, z, yaw = 0, pitch = 0, fov = 60] = shot!; if (!n.current) e.player.pos.set(x!, e.floor(x!, z!), z!)
  e.director = () => { c.position.set(x!, y!, z!); c.rotation.order = 'YXZ'; c.rotation.set(pitch * 0.017453, yaw * -0.017453, 0); c.fov = fov; c.updateProjectionMatrix(); c.updateMatrixWorld() }
  e.director(0, c); e.stream.update(c); e.landmarks.update(c.position)
  if (e.stream.missing(e.q.near) || e.landmarks.pending(x!, z!) || n.current > 3) return
  if (!n.current) e.time = Number(params.get('t') ?? 12); e.update(0.02)
  if (++n.current > 3) { W.__stats = { ...e.stream.stats, calls: e.gl.info.render.calls, triangles: e.gl.info.render.triangles }; W.__ready = true }
}
function World({ q, setDpr }: { q: QualityName; setDpr: (n: number) => void }) {
  const { gl, scene, camera } = useThree(), eng = useRef<Engine | null>(null), ok = useRef(false), n = useRef(0), ad = useRef<Adaptive | null>(null), want = useStore((s) => s.settings.quality)
  useEffect(() => {
    const e = new Engine(gl, scene, camera as THREE.PerspectiveCamera, q), S = useStore.getState; eng.current = e; W.__engine = e; W.__store = useStore; ad.current = new Adaptive(e, setDpr); e.keepUnlocked = params.has('free')
    if (shot) S().set({ phase: 'loading' })
    e.load((progress, progressText) => S().set({ progress, progressText })).then(() => { ok.current = true; W.__loaded = true; const p = params.get('play')?.split(',').map(Number); if (p) { e.player.place(p[0]!, p[1]!, (p[2] ?? 0) * 0.017453); S().set({ phase: 'playing' }) } else if (!shot) e.showTitle() }).catch((err) => { console.error(err); W.__error = String(err); S().set({ error: String(err?.message ?? err) }) })
    return () => e.dispose()
  }, [gl, scene, camera]) // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { const e = eng.current; if (!e || !ok.current) return; const qn = want === 'auto' ? guessQuality(gl) : want; e.setQuality(qn); setDpr(Math.min(devicePixelRatio, QUALITY[qn].dpr)) }, [want, gl, setDpr])
  useFrame((_, dt) => { const e = eng.current; if (!e || !ok.current) return; if (shot) still(e, n); else { e.update(Math.min(dt, 0.1)); ad.current!.tick(dt) } }, 1)
  return null
}
export function App() {
  const gpu = useMemo(() => { try { return document.createElement('canvas').getContext('webgl2') } catch { return null } }, []), set = useStore((s) => s.set)
  const q = useMemo(() => (params.get('q') as QualityName) ?? (useStore.getState().settings.quality === 'auto' ? guessQuality() : (useStore.getState().settings.quality as QualityName)), []), [dpr, setDpr] = useState(Number(params.get('dpr') ?? Math.min(devicePixelRatio, QUALITY[q].dpr)))
  useEffect(() => { if (!gpu) set({ error: 'This browser cannot draw 3D scenes (WebGL 2 is missing or switched off).' }); const t = () => set({ touch: true }); window.addEventListener('touchstart', t, { once: true, passive: true }); return () => window.removeEventListener('touchstart', t) }, [gpu, set])
  if (!gpu) return <UI />
  return <><Canvas dpr={dpr} flat gl={{ antialias: false, powerPreference: 'high-performance', stencil: false, depth: false, preserveDrawingBuffer: !!shot }} camera={{ fov: 60, position: [0, 1.7, 0] }}><World q={q} setDpr={setDpr} /></Canvas>{!shot && <UI />}</>
}
