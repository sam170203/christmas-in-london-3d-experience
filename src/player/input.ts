/** Keyboard, mouse and touch, reduced to a few numbers. */
export class Input {
  keys = new Set<string>(); private hits = new Set<string>(); lookX = 0; lookY = 0; wheel = 0
  /** touch stick, -1..1 */ stickX = 0; stickY = 0; enabled = false; touchRun = false
  private off: (() => void)[] = []
  constructor(private el: HTMLElement, private onLock: (locked: boolean) => void, onEscape: () => void = () => {}) {
    const on = <T extends Event>(t: EventTarget, n: string, f: (e: T) => void, o?: AddEventListenerOptions) => { t.addEventListener(n, f as EventListener, o); this.off.push(() => t.removeEventListener(n, f as EventListener, o)) }
    on<KeyboardEvent>(window, 'keydown', (e) => { if (!this.enabled || e.metaKey || e.ctrlKey) return; if ((e.target as HTMLElement).tagName === 'INPUT') return; if (e.code === 'Escape') { onEscape(); return } if (['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Tab'].includes(e.code)) e.preventDefault(); if (!e.repeat) this.hits.add(e.code); this.keys.add(e.code) })
    on<KeyboardEvent>(window, 'keyup', (e) => { this.keys.delete(e.code) })
    on(window, 'blur', () => this.keys.clear())
    let drag = false
    on<MouseEvent>(el, 'mousedown', () => { if (!this.enabled) return; drag = true; if (!document.pointerLockElement) this.lock() })
    on<MouseEvent>(window, 'mouseup', () => { drag = false })
    on<MouseEvent>(window, 'mousemove', (e) => { if (!this.enabled || !(document.pointerLockElement === el || drag)) return; this.lookX += Math.max(-180, Math.min(180, e.movementX)); this.lookY += Math.max(-180, Math.min(180, e.movementY)) })
    on<WheelEvent>(el, 'wheel', (e) => { if (this.enabled) this.wheel += Math.sign(e.deltaY) }, { passive: true })
    on(document, 'pointerlockchange', () => this.onLock(document.pointerLockElement === el))
    const T = new Map<number, { x: number; y: number; ox: number; oy: number; side: 'move' | 'look' }>()
    on<TouchEvent>(el, 'touchstart', (e) => { if (!this.enabled) return; e.preventDefault(); for (const t of Array.from(e.changedTouches)) T.set(t.identifier, { x: t.clientX, y: t.clientY, ox: t.clientX, oy: t.clientY, side: t.clientX < innerWidth * 0.42 ? 'move' : 'look' }) }, { passive: false })
    on<TouchEvent>(el, 'touchmove', (e) => { if (!this.enabled) return; e.preventDefault(); for (const t of Array.from(e.changedTouches)) { const s = T.get(t.identifier); if (!s) continue; if (s.side === 'look') { this.lookX += (t.clientX - s.x) * 1.6; this.lookY += (t.clientY - s.y) * 1.6 } else { this.stickX = Math.max(-1, Math.min(1, (t.clientX - s.ox) / 56)); this.stickY = Math.max(-1, Math.min(1, (t.clientY - s.oy) / 56)); this.touchRun = Math.hypot(t.clientX - s.ox, t.clientY - s.oy) > 95 } s.x = t.clientX; s.y = t.clientY } }, { passive: false })
    const end = (e: TouchEvent) => { for (const t of Array.from(e.changedTouches)) { if (T.get(t.identifier)?.side === 'move') { this.stickX = this.stickY = 0; this.touchRun = false } T.delete(t.identifier) } }
    on<TouchEvent>(el, 'touchend', end); on<TouchEvent>(el, 'touchcancel', end)
  }
  lock() { try { const p = this.el.requestPointerLock() as unknown as Promise<void> | undefined; p?.catch?.(() => {}) } catch { /* drag to look still works */ } }
  unlock() { if (document.pointerLockElement) document.exitPointerLock() }
  /** true once per key press */
  hit(c: string) { return this.hits.delete(c) }
  /** pretend a key was pressed (touch buttons, tests) */
  press(c: string) { this.hits.add(c) }
  axis(a: string[], b: string[]) { return (b.some((k) => this.keys.has(k)) ? 1 : 0) - (a.some((k) => this.keys.has(k)) ? 1 : 0) }
  get moveX() { return Math.max(-1, Math.min(1, this.axis(['KeyA', 'ArrowLeft'], ['KeyD', 'ArrowRight']) + this.stickX)) }
  get moveY() { return Math.max(-1, Math.min(1, this.axis(['KeyW', 'ArrowUp'], ['KeyS', 'ArrowDown']) + this.stickY)) }
  get run() { return this.keys.has('ShiftLeft') || this.keys.has('ShiftRight') || this.touchRun }
  takeLook() { const r: [number, number] = [this.lookX, this.lookY]; this.lookX = this.lookY = 0; return r }
  endFrame() { this.hits.clear(); this.wheel = 0 }
  dispose() { this.off.forEach((f) => f()) }
}
