import * as THREE from 'three'
/** Road paint and ironwork atlas (4 x 4 cells), drawn once on a canvas. RGB = colour, A = coverage. */
export function markingAtlas(): THREE.CanvasTexture {
  const S = 512, c = document.createElement('canvas'); c.width = c.height = S * 4
  const g = c.getContext('2d')!
  const cell = (i: number, f: () => void) => { g.save(); g.beginPath(); g.rect((i % 4) * S, Math.floor(i / 4) * S, S, S); g.clip(); g.translate((i % 4) * S, Math.floor(i / 4) * S); f(); g.restore() }
  const text = (a: string, b: string) => { g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = '700 210px "Arial Narrow", "Helvetica Neue", Arial, sans-serif'; for (const [t, y] of [[a, 128], [b, 372]] as const) { g.save(); g.translate(S / 2, y); const w = g.measureText(t).width; g.scale(Math.min(1, 470 / w), 1.15); g.fillText(t, 0, 0); g.restore() } }
  cell(0, () => text('LOOK', 'RIGHT')); cell(1, () => text('LOOK', 'LEFT')); cell(9, () => text('SLOW', ''))
  const iron = (round: boolean, grid: number) => { g.fillStyle = '#23211f'; g.beginPath(); if (round) g.arc(S / 2, S / 2, S * 0.47, 0, 7); else g.rect(16, 16, S - 32, S - 32); g.fill(); g.strokeStyle = '#0c0b0b'; g.lineWidth = 14; g.beginPath(); if (round) g.arc(S / 2, S / 2, S * 0.4, 0, 7); else g.rect(56, 56, S - 112, S - 112); g.stroke(); g.save(); g.beginPath(); if (round) g.arc(S / 2, S / 2, S * 0.38, 0, 7); else g.rect(64, 64, S - 128, S - 128); g.clip(); g.fillStyle = '#4a4640'; const d = S / grid; for (let y = 0; y < grid; y++) for (let x = 0; x < grid; x++) { g.beginPath(); if ((x + y) % 2) g.roundRect(x * d + 5, y * d + d * 0.3, d - 10, d * 0.4, 5); else g.roundRect(x * d + d * 0.3, y * d + 5, d * 0.4, d - 10, 5); g.fill() } g.restore() }
  cell(2, () => iron(true, 12)); cell(8, () => iron(false, 9))
  cell(3, () => { g.fillStyle = '#1d1b1a'; g.fillRect(10, 10, S - 20, S - 20); g.fillStyle = '#050505'; for (let i = 0; i < 7; i++) { g.fillRect(48, 42 + i * 63, 190, 38); g.fillRect(274, 42 + i * 63, 190, 38) } })
  cell(4, () => { g.fillStyle = '#c9c9c9'; g.fillRect(0, 0, S, S); g.strokeStyle = '#6d6d6d'; g.lineWidth = 6; for (let i = 0; i <= 2; i++) { g.beginPath(); g.moveTo(i * 183, 0); g.lineTo(i * 183, S); g.moveTo(0, i * 256); g.lineTo(S, i * 256); g.stroke() } for (let y = 0; y < 10; y++) for (let x = 0; x < 17; x++) { const X = 16 + x * 30, Y = 26 + y * 51; const r = g.createRadialGradient(X - 3, Y - 4, 1, X, Y, 12); r.addColorStop(0, '#fff'); r.addColorStop(0.75, '#b5b5b5'); r.addColorStop(1, '#8a8a8a'); g.fillStyle = r; g.beginPath(); g.ellipse(X, Y, 8, 13, 0, 0, 7); g.fill() } })
  cell(7, () => { g.fillStyle = '#b8b6b0'; g.fillRect(20, 20, S - 40, S - 40) })
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 12; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter
  return t
}
