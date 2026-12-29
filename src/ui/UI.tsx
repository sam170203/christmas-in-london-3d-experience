import { useCallback, useEffect, useRef, useState } from 'react'
import { useStore } from '@/store'
import { WISH } from '@/config/wish'
import { actions } from './actions'
import { MapView, PocketMap } from './MapView'
import { AboutPanel, PostcardsPanel, SettingsPanel, openPanel } from './panels'
import { Key } from './keys'

const link = 'rounded px-1 py-1.5 text-[18px] text-snowlight/90 underline decoration-transparent decoration-1 underline-offset-[7px] transition-colors hover:decoration-lamp'
function Title() {
  const ready = useStore((s) => s.phase === 'title'), progress = useStore((s) => s.progress), text = useStore((s) => s.progressText), wish = useStore((s) => s.wishFound), cards = useStore((s) => s.postcards.length), panel = useStore((s) => s.panel), start = useRef<HTMLButtonElement>(null)
  useEffect(() => { if (ready && panel === 'none') start.current?.focus({ preventScroll: true, focusVisible: false } as FocusOptions) }, [ready, panel])
  return <main className="dusk soft-text absolute inset-0 flex flex-col justify-end p-7 pb-10 sm:p-14 sm:pb-14">
    <h1 className="appear font-title text-[clamp(3.1rem,8.6vw,8.2rem)] leading-[.88] tracking-[-.012em]" style={{ textShadow: '0 2px 40px rgb(6 12 26 / .7)' }}>A Christmas<br />in London</h1>
    <p className="appear mt-5 font-letter text-[clamp(1.25rem,2vw,1.75rem)] text-snowlight/90 italic" style={{ animationDelay: '.5s' }}>A little journey through the city of Christmas.</p>
    <nav className="mt-9 flex min-h-14 flex-wrap items-center gap-x-9 gap-y-3">
      {ready ? <><button ref={start} onClick={() => actions.begin()} className="plate hang px-8 py-4 text-[20px] font-bold tracking-[.01em] text-snowlight transition-[filter] hover:brightness-125">Start exploring</button>
        <button className={`${link} appear`} onClick={() => openPanel('settings')}>Settings</button><button className={`${link} appear`} onClick={() => openPanel('about')}>About this experience</button>
        {cards > 0 && <button className={`${link} appear`} onClick={() => openPanel('postcards')}>Your postcards</button>}{wish && <button className={`${link} appear`} onClick={() => actions.wish()}>{WISH.title}</button>}</>
        : <div role="status" className="w-full max-w-sm"><div className="h-[3px] overflow-hidden rounded bg-white/20"><div className="h-full rounded bg-lamp transition-[width] duration-700" style={{ width: `${Math.round(progress * 100)}%` }} /></div><p className="mt-3 text-[16px] opacity-85">{text || 'Opening the door'}…</p></div>}
    </nav>
  </main>
}
/** Street plate: swings in whenever you turn a corner into somewhere new, then rests small. */
function Plate() {
  const place = useStore((s) => s.place), [big, setBig] = useState(true)
  useEffect(() => { setBig(true); const t = setTimeout(() => setBig(false), 5200); return () => clearTimeout(t) }, [place])
  if (!place) return null
  return <div key={place} className={`plate hang inline-block transition-[padding,font-size,opacity] duration-700 ${big ? 'px-6 py-3.5 text-[24px]' : 'px-4 py-2 text-[16px] opacity-85'} font-bold`} aria-live="polite">{place}</div>
}
function CardView() {
  const card = useStore((s) => s.card), set = useStore((s) => s.set)
  useEffect(() => { if (!card) return; const t = setTimeout(() => { if (useStore.getState().card === card) set({ card: null }) }, 4500 + card.body.length * 55); return () => clearTimeout(t) }, [card, set])
  if (!card) return null
  return <article key={card.id} className="arrive dusk-card soft-text pointer-events-auto max-w-[430px]" aria-live="polite"><h2 className="font-letter text-[32px] leading-tight sm:text-[38px]">{card.title}</h2><p className="mt-2 text-[16px] leading-relaxed text-snowlight/90 sm:text-[17px]">{card.body}</p></article>
}
const icon = 'plate grid size-11 place-items-center transition-[filter] hover:brightness-125'
function Hud() {
  const { prompt, toast, riding, auto, speed, touch, settings, seated, moment, card } = useStore(), [hint, setHint] = useState(true), set = useStore((s) => s.set), setting = useStore((s) => s.setting)
  useEffect(() => { setHint(true); const t = setTimeout(() => setHint(false), riding ? 12000 : 15000); return () => clearTimeout(t) }, [riding, auto, seated])
  const hints: [string, string][] = riding ? auto ? [['Mouse', 'Look around'], ['C', 'Seat'], ['W', 'Drive yourself'], ['E', 'Get out']] : [['W A S D', 'Drive'], ['Space', 'Handbrake'], ['C', 'Seat'], ['R', 'Be driven'], ['E', 'Get out']] : seated ? [['Mouse', 'Look around'], ['W', 'Walk on']] : [['W A S D', 'Walk'], ['Shift', 'Run'], ['C', 'View'], ['M', 'Map'], ['P', 'Photograph']]
  return <div className="pointer-events-none absolute inset-0 z-10 p-4 sm:p-7">
    <div className={`flex items-start justify-between transition-opacity duration-700 ${moment ? 'opacity-0' : ''}`}><Plate /><div className="pointer-events-auto flex gap-2.5">
      <button aria-label={settings.muted ? 'Turn sound on' : 'Mute sound'} aria-pressed={settings.muted} className={icon} onClick={() => setting('muted', !settings.muted)}><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z" fill="currentColor" />{settings.muted ? <path d="m16 9.5 5 5m0-5-5 5" /> : <path d="M15.5 9a4.2 4.2 0 0 1 0 6M18.3 6.5a8 8 0 0 1 0 11" />}</svg></button>
      <button aria-label="Pause" className={icon} onClick={() => actions.pause()}><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><path d="M5 7.5h14M5 12h14M5 16.5h14" /></svg></button></div></div>
    <div className={`absolute left-4 max-w-[calc(100%-2rem)] sm:left-7 ${touch ? 'top-24' : 'bottom-16 sm:bottom-20'}`}><CardView /></div>
    {settings.hints && !touch && <ul className={`soft-text absolute bottom-5 left-4 flex gap-5 text-[14px] transition-opacity duration-1000 sm:bottom-7 sm:left-7 ${hint ? 'opacity-95' : 'opacity-0'}`}>{hints.map(([k, t]) => <li key={k} className="flex items-center gap-2"><Key>{k}</Key>{t}</li>)}</ul>}
    {prompt && <button key={prompt.id} onClick={() => actions.press('KeyE')} className={`arrive soft-text pointer-events-auto absolute left-1/2 flex -translate-x-1/2 items-center gap-3 text-[18px] ${card ? 'bottom-[46%] xl:bottom-[23%]' : 'bottom-[23%]'}`} style={{ animationName: 'appear', animationDuration: '.3s' }}><Key>{prompt.key}</Key>{prompt.text}</button>}
    {toast && <p className="appear soft-text absolute top-24 left-1/2 -translate-x-1/2 text-center text-[17px]" style={{ animationDuration: '.4s' }} role="status">{toast}</p>}
    <div className={`absolute right-4 bottom-4 flex flex-col items-end gap-3 transition-opacity duration-700 sm:right-7 sm:bottom-7 ${moment ? 'opacity-0' : ''}`}>{riding && <p className="soft-text text-[17px] tabular-nums">{Math.round(Math.abs(speed) * 2.237)} mph</p>}<div className="pointer-events-auto"><PocketMap /></div></div>
    {touch && <TouchPad />}<button className="sr-only" onClick={() => set({ map: true })}>Map</button>
  </div>
}
function TouchPad() {
  const b = 'plate pointer-events-auto grid size-14 place-items-center text-[14px] font-semibold active:brightness-150', riding = useStore((s) => s.riding)
  return <div className="absolute right-4 bottom-[142px] flex flex-col gap-3 sm:bottom-[182px] [@media(max-height:480px)]:right-[230px] [@media(max-height:480px)]:bottom-7 [@media(max-height:480px)]:flex-row">{(riding ? [['KeyC', 'Seat'], ['KeyR', 'Driver'], ['KeyE', 'Get out']] : [['KeyC', 'View'], ['KeyP', 'Photo']]).map(([k, t]) => <button key={k} className={b} onPointerDown={() => actions.press(k!)}>{t}</button>)}</div>
}
function Pause() {
  const place = useStore((s) => s.place), wish = useStore((s) => s.wishFound), cards = useStore((s) => s.postcards.length), n = useStore((s) => s.discovered.length), panel = useStore((s) => s.panel), first = useRef<HTMLButtonElement>(null)
  useEffect(() => { if (panel === 'none') first.current?.focus({ focusVisible: false } as FocusOptions) }, [panel])
  useEffect(() => { if (panel !== 'none') return; const h = (e: KeyboardEvent) => { if (e.code === 'Escape') actions.resume() }; window.addEventListener('keydown', h); return () => window.removeEventListener('keydown', h) }, [panel])
  const item = 'block text-left font-letter text-[30px] leading-[1.45] text-snowlight/90 transition-colors hover:text-lamp sm:text-[36px]'
  return <div role="dialog" aria-label="Paused" className="appear absolute inset-0 z-20 flex flex-col justify-end bg-gradient-to-r from-enamel-deep/92 via-enamel-deep/55 to-enamel-deep/10 p-7 pb-12 sm:justify-center sm:p-16" style={{ animationDuration: '.4s' }}>
    <p className="mb-7 max-w-[34ch] text-[17px] leading-relaxed text-snowlight/85">Take your time. {place === 'London' || !place ? 'The city' : place} will wait{n > 1 ? `, and so will the ${n} places you have found` : ''}.</p>
    <button ref={first} className={item} onClick={() => actions.resume()}>Keep walking</button><button className={item} onClick={() => { useStore.getState().set({ phase: 'playing', map: true }) }}>Open the map</button>
    <button className={item} onClick={() => openPanel('postcards')}>Your postcards{cards ? ` (${cards})` : ''}</button>{wish && <button className={item} onClick={() => actions.wish()}>{WISH.title}</button>}<button className={item} onClick={() => openPanel('settings')}>Settings</button><button className={item} onClick={() => openPanel('about')}>About this experience</button>
    <button className={item} onClick={() => useStore.getState().set({ phase: 'title' })}>Back to the beginning</button>
  </div>
}
/** The letter. Words come one line at a time and stay; nothing hurries them. */
function Wish() {
  const lines = WISH.lines, [n, setN] = useState(0), [skip, setSkip] = useState(false), shown = WISH.lines.filter(Boolean).length
  useEffect(() => { const t = setTimeout(() => setN((k) => Math.min(shown + 1, k + 1)), n === 0 ? 6500 : WISH.pace * 1000); return () => clearTimeout(t) }, [n, shown])
  useEffect(() => { const t = setTimeout(() => setSkip(true), 4000), h = (e: KeyboardEvent) => { if (e.code === 'Escape') actions.endWish() }; window.addEventListener('keydown', h); return () => { clearTimeout(t); window.removeEventListener('keydown', h) } }, [])
  let k = 0
  return <div className="absolute inset-0 z-20 flex flex-col items-center justify-center px-8" style={{ background: 'radial-gradient(ellipse 75% 62% at 50% 46%, rgb(6 12 26 / .44), rgb(6 12 26 / .10) 68%, transparent)' }}>
    <div className="soft-text max-w-[21em] text-center font-letter text-[clamp(1.5rem,3.1vw,2.6rem)] leading-[1.42]" aria-live="polite">{WISH.dedication && <p className={`mb-8 italic transition-opacity duration-[2500ms] ${n > 0 ? 'opacity-100' : 'opacity-0'}`}>{WISH.dedication}</p>}{lines.map((l, i) => { if (!l) return <br key={i} />; const me = ++k; return <p key={i} className="transition-opacity duration-[2800ms] ease-out" style={{ opacity: n >= me ? 1 : 0 }}>{l}</p> })}</div>
    <button onClick={() => actions.endWish()} className={`soft-text absolute bottom-9 rounded px-3 py-2 text-[17px] transition-opacity duration-1000 ${n > shown ? 'opacity-100' : skip ? 'opacity-45 hover:opacity-100' : 'pointer-events-none opacity-0'}`}>{n > shown ? 'Walk back into the city' : 'Leave'}</button>
  </div>
}
export function UI() {
  const phase = useStore((s) => s.phase), panel = useStore((s) => s.panel), map = useStore((s) => s.map), error = useStore((s) => s.error), set = useStore((s) => s.set), close = useCallback(() => set({ panel: 'none' }), [set])
  if (error) return <div role="alert" className="absolute inset-0 grid place-items-center bg-enamel-deep p-8"><div className="max-w-[46ch]"><h1 className="font-letter text-4xl">London did not load</h1><p className="mt-4 text-[17px] leading-relaxed opacity-90">{error}</p><p className="mt-3 text-[17px] leading-relaxed opacity-90">Try again, or open the page in an up-to-date Chrome, Edge, Firefox or Safari with graphics acceleration switched on.</p><button className="plate mt-7 px-6 py-3 font-semibold" onClick={() => actions.retry()}>Try again</button></div></div>
  return <>
    {(phase === 'loading' || phase === 'title') && <Title />}{phase === 'playing' && !map && <Hud />}{phase === 'playing' && map && <MapView />}{phase === 'paused' && <Pause />}{phase === 'wish' && <Wish />}
    {panel === 'settings' && <SettingsPanel onClose={close} />}{panel === 'about' && <AboutPanel onClose={close} />}{panel === 'postcards' && <PostcardsPanel onClose={close} />}
  </>
}
