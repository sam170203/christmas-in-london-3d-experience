/** Written by tools/people/pack.py. Times in seconds, speeds in metres per second and strides in metres per cycle, for a person of scale 1. */
export interface ClipFacts { duration: number; walk: boolean; speed: Partial<Record<'woman' | 'man' | 'child', number>>; stride: Partial<Record<'woman' | 'man' | 'child', number>>; frames: Partial<Record<'woman' | 'man' | 'child', number>>; props: { L?: readonly string[]; R?: readonly string[] } }
export const CLIPS = {
  idle_a: { duration: 8.0, walk: false, speed: {}, stride: {}, frames: { woman: 240, man: 240, child: 240 }, props: {} },
  idle_b: { duration: 8.0, walk: false, speed: {}, stride: {}, frames: { woman: 240, man: 240, child: 240 }, props: {} },
  look_up: { duration: 8.0, walk: false, speed: {}, stride: {}, frames: { woman: 240, man: 240, child: 240 }, props: {} },
  walk_f: { duration: 1.033, walk: true, speed: { woman: 1.012, man: 1.109, child: 0.952 }, stride: { woman: 1.045, man: 1.146, child: 0.794 }, frames: { woman: 31, man: 31, child: 25 }, props: {} },
  walk_m: { duration: 1.133, walk: true, speed: { woman: 1.183, man: 1.296 }, stride: { woman: 1.34, man: 1.469 }, frames: { woman: 34, man: 34 }, props: {} },
  walk_bags: { duration: 1.067, walk: true, speed: { woman: 0.98, man: 1.074 }, stride: { woman: 1.045, man: 1.146 }, frames: { woman: 32, man: 32 }, props: {} },
  walk_couple: { duration: 1.133, walk: true, speed: { woman: 0.92, man: 0.92, child: 0.92 }, stride: { woman: 1.043, man: 1.043, child: 0.797 }, frames: { woman: 34, man: 34, child: 26 }, props: {} },
  walk_couple_b: { duration: 1.133, walk: true, speed: { woman: 0.92, man: 0.92, child: 0.92 }, stride: { woman: 1.043, man: 1.043, child: 0.797 }, frames: { woman: 34, man: 34, child: 26 }, props: {} },
  run: { duration: 0.8, walk: true, speed: { woman: 2.7, man: 2.959, child: 2.05 }, stride: { woman: 2.16, man: 2.368, child: 1.64 }, frames: { woman: 24, man: 24, child: 24 }, props: {} },
  talk_a: { duration: 8.0, walk: false, speed: {}, stride: {}, frames: { woman: 240, man: 240, child: 240 }, props: {} },
  talk_b: { duration: 8.0, walk: false, speed: {}, stride: {}, frames: { woman: 240, man: 240, child: 240 }, props: {} },
  photo: { duration: 6.0, walk: false, speed: {}, stride: {}, frames: { woman: 180, man: 180, child: 180 }, props: { R: ["phone"] } },
  pose: { duration: 5.0, walk: false, speed: {}, stride: {}, frames: { woman: 150, man: 150, child: 150 }, props: {} },
  sing: { duration: 6.0, walk: false, speed: {}, stride: {}, frames: { woman: 180, man: 180, child: 180 }, props: { L: ["songbook"] } },
  violin: { duration: 6.4, walk: false, speed: {}, stride: {}, frames: { woman: 192, man: 192 }, props: { L: ["violin"], R: ["bow"] } },
  sax: { duration: 6.0, walk: false, speed: {}, stride: {}, frames: { woman: 180, man: 180 }, props: { R: ["sax"] } },
  sit: { duration: 6.0, walk: false, speed: {}, stride: {}, frames: { woman: 180, man: 180, child: 180 }, props: {} },
  drive: { duration: 4.0, walk: false, speed: {}, stride: {}, frames: { woman: 120, man: 120 }, props: {} },
  wave: { duration: 3.0, walk: false, speed: {}, stride: {}, frames: { woman: 90, man: 90, child: 90 }, props: {} },
  drink: { duration: 6.0, walk: false, speed: {}, stride: {}, frames: { woman: 180, man: 180, child: 180 }, props: { R: ["cup"] } },
  phone: { duration: 6.0, walk: false, speed: {}, stride: {}, frames: { woman: 180, man: 180 }, props: { R: ["phone"] } },
  sell: { duration: 8.0, walk: false, speed: {}, stride: {}, frames: { woman: 240, man: 240 }, props: {  } },
  clap: { duration: 3.0, walk: false, speed: {}, stride: {}, frames: { woman: 90, man: 90, child: 90 }, props: {  } },
} as const satisfies Record<string, ClipFacts>
export type ClipName = keyof typeof CLIPS
