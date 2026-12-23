import type { RenderQuality } from '@/render/pipeline'
export type QualityName = 'low' | 'medium' | 'high' | 'ultra'
export interface Quality extends RenderQuality { dpr: number; near: number; lod0: number; lod1: number; crowd: number; traffic: number; far: number }
/** near = metres of fully modelled facades; lod0/1 = where detail steps down; crowd/traffic = how many are alive around you */
export const QUALITY: Record<QualityName, Quality> = {
  low: { dpr: 0.8, samples: 0, mirror: 0.25, mist: 0.25, mistSteps: 10, bloom: true, ao: false, grain: 0.02, near: 55, lod0: 0, lod1: 22, crowd: 110, traffic: 10, far: 900 },
  medium: { dpr: 1, samples: 2, mirror: 0.35, mist: 0.33, mistSteps: 14, bloom: true, ao: false, grain: 0.02, near: 80, lod0: 10, lod1: 34, crowd: 200, traffic: 18, far: 1400 },
  high: { dpr: 1.25, samples: 4, mirror: 0.5, mist: 0.5, mistSteps: 18, bloom: true, ao: false, grain: 0.02, near: 110, lod0: 16, lod1: 46, crowd: 330, traffic: 26, far: 2200 },
  ultra: { dpr: 1.75, samples: 4, mirror: 0.6, mist: 0.5, mistSteps: 28, bloom: true, ao: false, grain: 0.02, near: 150, lod0: 24, lod1: 70, crowd: 480, traffic: 34, far: 3200 },
}
