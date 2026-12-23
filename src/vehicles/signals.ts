/** Traffic lights share this clock with the shader that lights them (render/tri.ts). 0-0.5 red, red+amber, green, amber. */
export const CYCLE = 26
export const signalPhase = (x: number, z: number, ns: boolean, t: number) => { const h = Math.sin(Math.floor(x / 34) * 12.9898 + Math.floor(z / 34) * 78.233); return (((t / CYCLE + Math.abs(h) + (ns ? 0.5 : 0)) % 1) + 1) % 1 }
export const SIGNAL_GLSL = `float signalPhase(vec2 p,vec2 d,float t){ vec2 c=floor(p/34.0); return fract(t/${CYCLE}.0+abs(sin(c.x*12.9898+c.y*78.233))+(abs(d.y)>abs(d.x)?0.5:0.0)); }`
