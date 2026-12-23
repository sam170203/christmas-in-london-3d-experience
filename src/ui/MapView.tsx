import { useEffect, useRef, useState } from 'react'
import { PLACES, LANDMARKS, type Place } from '@/config/places'
import { useStore } from '@/store'
import { actions } from './actions'
import { MAP, mapSheet, toMap } from './mapCanvas'
const arrow = (g: CanvasRenderingContext2D, x: number, y: number, yaw: number, s: number) => { g.save(); g.translate(x, y); g.rotate(yaw); g.beginPath(); g.moveTo(0, -s); g.lineTo(s * 0.68, s * 0.8); g.lineTo(0, s * 0.42); g.lineTo(-s * 0.68, s * 0.8); g.closePath(); g.fillStyle = '#b3262e'; g.strokeStyle = '#f6f1e6'; g.lineWidth = s * 0.2; g.lineJoin = 'round'; g.stroke(); g.fill(); g.restore() }
const trail = (g: CanvasRenderingContext2D, r: number[] | null, f: (x: number, z: number) => [number, number], w: number) => { if (!r) return; g.beginPath(); for (let i = 0; i < r.length; i += 2) { const [x, y] = f(r[i]!, r[i + 1]!); if (i) g.lineTo(x, y); else g.moveTo(x, y) } g.setLineDash([0.1, w * 2.2]); g.lineCap = 'round'; g.lineJoin = 'round'; g.lineWidth = w; g.strokeStyle = '#fff3d6'; g.stroke(); g.setLineDash([]) }

/** The pocket map in the corner. Click it, or press M, for the big one. */
export function PocketMap() {
  const ref = useRef<HTMLCanvasElement>(null), target = useStore((s) => s.target)
  useEffect(() => {
    let id = 0, last = 0; const draw = (t: number) => { id = requestAnimationFrame(draw); if (t - last < 66) return; last = t; const c = ref.current, m = mapSheet(); if (!c || !m) return; const g = c.getContext('2d')!, W = c.width, H = c.height, p = actions.pose(), k = 0.62 * (W / 190), [mx, my] = toMap(p.x, p.z), s = k / MAP.k
      g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = '#1a2d50'; g.fillRect(0, 0, W, H); g.setTransform(s, 0, 0, s, W / 2 - mx * s, H * 0.56 - my * s); g.imageSmoothingQuality = 'high'; g.drawImage(m, 0, 0); g.setTransform(1, 0, 0, 1, 0, 0)
      const f = (x: number, z: number): [number, number] => { const [a, b] = toMap(x, z); return [W / 2 + (a - mx) * s, H * 0.56 + (b - my) * s] }; trail(g, actions.route(), f, W * 0.02)
      const T = useStore.getState().target; if (T) { let [x, y] = f(T.x, T.z); const q = W * 0.05; x = Math.max(q, Math.min(W - q, x)); y = Math.max(q, Math.min(H - q, y)); g.beginPath(); g.arc(x, y, W * 0.026, 0, 7); g.fillStyle = '#f2c37a'; g.fill() }
      arrow(g, W / 2, H * 0.56, p.yaw, W * 0.045) }
    id = requestAnimationFrame(draw); return () => cancelAnimationFrame(id)
  }, [])
  return <button aria-label="Open the map" onClick={() => useStore.getState().set({ map: true })} className="group relative block overflow-hidden rounded-[5px] opacity-90 shadow-[0_6px_22px_rgb(0_0_0/.4)] ring-1 ring-snowlight/45 transition-opacity hover:opacity-100">
    <canvas ref={ref} width={380} height={270} className="block h-[104px] w-[146px] sm:h-[135px] sm:w-[190px]" />
    {target && <span className="absolute inset-x-0 bottom-0 truncate bg-enamel-deep/75 px-2 py-0.5 text-left text-[13px]">To {target.name}</span>}
  </button>
}
/** The whole city on one sheet. */
export function MapView() {
  const box = useRef<HTMLDivElement>(null), cv = useRef<HTMLCanvasElement>(null), found = useStore((s) => s.discovered), [sel, setSel] = useState<Place | null>(null), [v, setV] = useState({ x: 0, y: 0, k: 0 }), drag = useRef<{ x: number; y: number; m: boolean } | null>(null), set = useStore((s) => s.set), target = useStore((s) => s.target)
  const close = () => { set({ map: false }); actions.resume() }
  /** the sheet always fills the window; if it is smaller than the window it sits in the middle */
  const clamp = (n: { x: number; y: number; k: number }) => { const b = box.current!, fit = (o: number, view: number, size: number) => (size <= view ? (view - size) / 2 : Math.min(0, Math.max(view - size, o))); return { k: n.k, x: fit(n.x, b.clientWidth, MAP.w * MAP.k * n.k), y: fit(n.y, b.clientHeight, MAP.h * MAP.k * n.k) } }
  useEffect(() => { const b = box.current!, p = actions.pose(), k = Math.max(b.clientWidth / (MAP.w * MAP.k), b.clientHeight / (MAP.h * MAP.k)) * 1.15, [mx, my] = toMap(p.x, p.z); setV(clamp({ k, x: b.clientWidth / 2 - mx * k, y: b.clientHeight / 2 - my * k })) }, [])
  useEffect(() => { const h = (e: KeyboardEvent) => { if (e.code === 'Escape' || e.code === 'KeyM') { e.preventDefault(); e.stopPropagation(); close() } }; window.addEventListener('keydown', h, true); return () => window.removeEventListener('keydown', h, true) })
  useEffect(() => { const c = cv.current, m = mapSheet(), b = box.current; if (!c || !m || !b || !v.k) return; const d = Math.min(2, devicePixelRatio); c.width = b.clientWidth * d; c.height = b.clientHeight * d; const g = c.getContext('2d')!; g.fillStyle = '#1a2d50'; g.fillRect(0, 0, c.width, c.height); g.setTransform(v.k * d, 0, 0, v.k * d, v.x * d, v.y * d); g.imageSmoothingQuality = 'high'; g.drawImage(m, 0, 0); g.setTransform(d, 0, 0, d, 0, 0); const f = (x: number, z: number): [number, number] => { const [a, q] = toMap(x, z); return [a * v.k + v.x, q * v.k + v.y] }; trail(g, actions.route(), f, 5)
    for (const l of LANDMARKS) { const [x, y] = f(l.x, l.z); g.beginPath(); g.arc(x, y, 3, 0, 7); g.fillStyle = found.includes(l.id) ? '#f2c37a' : 'rgba(246,241,230,.45)'; g.fill() }
    const p = actions.pose(); arrow(g, ...f(p.x, p.z), p.yaw, 13) }, [v, found, target])
  const at = (p: Place) => { const [x, y] = toMap(p.x, p.z); return { left: x * v.k + v.x, top: y * v.k + v.y } }
  // names step aside for each other, the important ones first
  const labels: { p: Place; left: number; top: number }[] = []
  if (v.k > 0) for (const p of [...PLACES].sort((a, b) => +(b.map === 'major') - +(a.map === 'major'))) { if (p.map === 'minor' && v.k < 0.7 && sel?.id !== p.id) continue; const { left, top } = at(p), w = p.name.length * (p.map === 'major' ? 10.6 : 8.4), free = (dy: number) => labels.every((q) => Math.abs(q.top - top - dy) > 25 || Math.abs(q.left - left) > (w + q.p.name.length * (q.p.map === 'major' ? 10.6 : 8.4)) / 2 + 6), dy = [0, -14, 14, -26, 26, -38, 38].find(free); if (dy !== undefined || p.map === 'major') labels.push({ p, left, top: top + (dy ?? 0) }) }
  return <div ref={box} role="dialog" aria-label="Map of London" className="appear absolute inset-0 z-20 touch-none overflow-hidden bg-enamel" style={{ animationDuration: '.3s' }}
    onPointerDown={(e) => { drag.current = { x: e.clientX, y: e.clientY, m: false } }} onPointerUp={() => { drag.current = null }}
    onPointerMove={(e) => { const d = drag.current; if (!d || !e.buttons) return; const dx = e.clientX - d.x, dy = e.clientY - d.y; d.x = e.clientX; d.y = e.clientY; setV((q) => clamp({ ...q, x: q.x + dx, y: q.y + dy })) }}
    onWheel={(e) => { const f = Math.exp(-e.deltaY * 0.0012), b = box.current!; setV((q) => { const k = Math.max(Math.min(b.clientWidth / (MAP.w * MAP.k), b.clientHeight / (MAP.h * MAP.k)), Math.min(2.6, q.k * f)), r = k / q.k; return clamp({ k, x: e.clientX - (e.clientX - q.x) * r, y: e.clientY - (e.clientY - q.y) * r }) }) }}>
    <canvas ref={cv} className="absolute inset-0 h-full w-full" />
    {labels.map(({ p, left, top }) => { const on = found.includes(p.id), S = sel?.id === p.id; return <button key={p.id} style={{ left, top }} onPointerDown={(e) => e.stopPropagation()} onClick={() => setSel(p)} className={`soft-text absolute -translate-x-1/2 -translate-y-1/2 px-2 py-1 font-letter whitespace-nowrap ${p.map === 'major' ? 'text-[22px]' : 'text-[17px]'} ${S ? 'text-lamp' : on ? 'text-snowlight' : 'text-snowlight/65'} hover:text-lamp`}>{p.name}</button> })}
    <div className="pointer-events-none absolute inset-x-0 top-0 flex items-start justify-between p-5 sm:p-8"><h2 className="soft-text font-letter text-4xl">London</h2><button onClick={close} onPointerDown={(e) => e.stopPropagation()} className="plate pointer-events-auto px-5 py-2.5 text-[15px] font-semibold">Back to the street</button></div>
    {sel && <div onPointerDown={(e) => e.stopPropagation()} className="arrive sheet absolute inset-x-4 bottom-4 rounded-md p-6 sm:right-auto sm:left-8 sm:bottom-8 sm:w-[390px]"><h3 className="font-letter text-3xl">{sel.name}</h3><p className="mt-2 mb-5 text-[15px] leading-relaxed opacity-85">{found.includes(sel.id) ? sel.body : 'You have not been here yet.'}</p>
      <div className="flex flex-wrap gap-3"><button className="rounded-[4px] bg-lamp px-4 py-2 text-[15px] font-semibold text-ink" onClick={() => { set({ map: false }); actions.travel(...sel.arrive) }}>Take a cab there</button><button className="rounded-[4px] bg-white/12 px-4 py-2 text-[15px] hover:bg-white/20" onClick={() => { actions.guide(sel.arrive[0], sel.arrive[1], sel.name); close() }}>Show me the way on foot</button></div></div>}
    {!sel && target && <button onPointerDown={(e) => e.stopPropagation()} onClick={() => { actions.clearGuide(); setV((q) => ({ ...q })) }} className="plate absolute bottom-6 left-6 px-4 py-2 text-[15px]">Stop guiding me to {target.name}</button>}
  </div>
}
