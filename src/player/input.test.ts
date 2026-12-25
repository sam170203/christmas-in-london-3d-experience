import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { Input } from './input'
const key = (code: string) => Object.assign(new Event('keydown'), { code, repeat: false, metaKey: false, ctrlKey: false })
describe('keyboard', () => {
  beforeEach(() => { vi.stubGlobal('window', new EventTarget()); vi.stubGlobal('document', Object.assign(new EventTarget(), { pointerLockElement: null })) }); afterEach(() => vi.unstubAllGlobals())
  it('Escape pauses even when the browser never took hold of the mouse', () => {
    let paused = 0; const i = new Input(new EventTarget() as HTMLElement, () => {}, () => paused++); window.dispatchEvent(key('Escape')); expect(paused).toBe(0)
    i.enabled = true; window.dispatchEvent(key('Escape')); expect(paused).toBe(1); expect(i.hit('Escape')).toBe(false); window.dispatchEvent(key('KeyE')); expect(paused).toBe(1); expect(i.hit('KeyE')).toBe(true)
  })
})
