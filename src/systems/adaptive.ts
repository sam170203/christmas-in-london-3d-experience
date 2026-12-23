import type * as THREE from 'three'
import { QUALITY, type QualityName } from '@/config/quality'
import { useStore } from '@/store'
import type { Engine } from './engine'
/** A first guess from the graphics card's name; the frame timer corrects it. */
export function guessQuality(gl?: THREE.WebGLRenderer): QualityName {
  let n = ''; try { const c = (gl?.getContext() as WebGL2RenderingContext) ?? document.createElement('canvas').getContext('webgl2')!, x = c.getExtension('WEBGL_debug_renderer_info'); n = String(c.getParameter(x ? x.UNMASKED_RENDERER_WEBGL : c.RENDERER)) } catch { /* private mode hides it */ }
  if (/swiftshader|llvmpipe|software|basic render/i.test(n)) return 'low'
  if (/adreno|mali|powervr|apple gpu/i.test(n) || /Android|iPhone|iPad/i.test(navigator.userAgent)) return 'low'
  if (/rtx|radeon rx [679]|apple m\d+ (pro|max|ultra)|arc a7|arc b/i.test(n)) return 'high'
  if (/intel/i.test(n) && !/iris|arc|xe/i.test(n)) return 'low'
  return /apple m|gtx|radeon|nvidia/i.test(n) ? 'high' : 'medium'
}
const ORDER: QualityName[] = ['low', 'medium', 'high', 'ultra']
/** Keeps walking smooth: first softens the picture, then (on Automatic) steps the preset down; sharpens again when there is room. */
export class Adaptive {
  private acc = 0; private n = 0; private k = 1; private hold = 4; fps = 60; private last = ''
  constructor(private e: Engine, private setDpr: (n: number) => void) {}
  tick(dt: number) {
    if (dt > 0.5) return; this.acc += dt; this.n++; if (this.acc < 1.5) return; const ms = (this.acc / this.n) * 1000; this.fps = 1000 / ms; this.acc = this.n = 0
    const st = useStore.getState().settings; if ((this.hold -= 1.5) > 0 || !st.adaptive || document.hidden) return; if (this.last !== this.e.qn) { this.last = this.e.qn; this.k = 1 }
    const base = Math.min(devicePixelRatio, this.e.q.dpr)
    if (ms > 20.5) { if (this.k > 0.62) this.k *= 0.87; else { const i = ORDER.indexOf(this.e.qn); if (st.quality === 'auto' && i > 0) { this.e.setQuality(ORDER[i - 1]!); this.k = 1 } else return } this.hold = 3; this.setDpr(this.dpr()) }
    else if (ms < 17.3 && this.k < 1) { this.k = Math.min(1, this.k * 1.06); this.hold = 6; this.setDpr(base * this.k) }
  }
  private dpr() { return Math.min(devicePixelRatio, QUALITY[this.e.qn].dpr) * this.k }
}
