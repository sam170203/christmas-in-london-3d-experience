import { useEffect, useRef, type ReactNode } from 'react'
import { useStore, type Settings } from '@/store'
export function Slider({ label, k, min, max, step = 0.01, show }: { label: string; k: keyof Settings; min: number; max: number; step?: number; show?: (v: number) => string }) {
  const v = useStore((s) => s.settings[k]) as number, set = useStore((s) => s.setting)
  return <label className="block py-1.5"><span className="flex justify-between text-[15px]"><span>{label}</span><span className="tabular-nums opacity-70">{show ? show(v) : `${Math.round(v * 100)}%`}</span></span><input type="range" min={min} max={max} step={step} value={v} style={{ ['--v' as string]: `${((v - min) / (max - min)) * 100}%` }} onChange={(e) => set(k, Number(e.target.value) as never)} /></label>
}
export function Choice<T extends string>({ label, k, options }: { label: string; k: keyof Settings; options: [T, string][] }) {
  const v = useStore((s) => s.settings[k]) as T, set = useStore((s) => s.setting)
  return <fieldset className="py-2"><legend className="mb-2 text-[15px]">{label}</legend><div className="flex flex-wrap gap-2">{options.map(([o, t]) => <button key={o} aria-pressed={v === o} onClick={() => set(k, o as never)} className={`rounded-[4px] px-3 py-1.5 text-[15px] transition-colors ${v === o ? 'bg-lamp font-semibold text-ink' : 'bg-white/8 hover:bg-white/16'}`}>{t}</button>)}</div></fieldset>
}
export function Toggle({ label, k }: { label: string; k: keyof Settings }) {
  const v = useStore((s) => s.settings[k]) as boolean, set = useStore((s) => s.setting)
  return <button role="switch" aria-checked={v} onClick={() => set(k, !v as never)} className="flex w-full items-center justify-between py-2.5 text-left text-[15px]"><span>{label}</span><span className={`relative h-6 w-11 rounded-full transition-colors ${v ? 'bg-lamp' : 'bg-white/20'}`}><span className={`absolute top-1 size-4 rounded-full transition-all ${v ? 'left-6 bg-ink' : 'left-1 bg-snowlight'}`} /></span></button>
}
/** A sheet over the evening: closes with Esc or its button, returns focus where it was. */
export function Sheet({ title, onClose, children, wide }: { title: string; onClose: () => void; children: ReactNode; wide?: boolean }) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => { const prev = document.activeElement as HTMLElement | null; ref.current?.focus(); const k = (e: KeyboardEvent) => { if (e.code === 'Escape') { e.stopPropagation(); onClose() } }; window.addEventListener('keydown', k, true); return () => { window.removeEventListener('keydown', k, true); prev?.focus?.() } }, [onClose])
  return <div className="appear absolute inset-0 z-30 flex justify-end bg-enamel-deep/45" style={{ animationDuration: '.35s' }} onClick={(e) => { if (e.target === e.currentTarget) onClose() }}>
    <div ref={ref} tabIndex={-1} role="dialog" aria-label={title} className={`sheet quiet-scroll h-full w-full overflow-y-auto px-7 pt-8 pb-12 outline-none sm:px-10 ${wide ? 'sm:max-w-3xl' : 'sm:max-w-md'}`}>
      <div className="mb-6 flex items-baseline justify-between gap-6"><h2 className="font-letter text-4xl">{title}</h2><button onClick={onClose} className="rounded px-2 py-1 text-[15px] opacity-80 hover:opacity-100">Close</button></div>{children}
    </div></div>
}
