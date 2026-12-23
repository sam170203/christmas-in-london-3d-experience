// node tools/test/shot.cjs out.png x,y,z,yaw,pitch,fov [WxH] [quality] [dpr]
const { chromium } = require('playwright')
const [out, shot, size = '960x540', q = 'high', dpr = '1', extra = ''] = process.argv.slice(2), [w, h] = size.split('x').map(Number)
;(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] })
  const p = await b.newPage({ viewport: { width: w, height: h } }), t = Date.now(); let errs = 0
  p.on('console', (m) => { if ((m.type() === 'error' || m.type() === 'warning') && errs++ < 6) console.log(m.type(), m.text().slice(0, 1500)) }); p.on('pageerror', (e) => console.log('pageerror', String(e).slice(0, 800)))
  await p.goto(`http://localhost:${process.env.PORT || 5173}/?shot=${shot}&q=${q}&dpr=${dpr}${extra}`)
  await p.waitForFunction('window.__ready||window.__error', null, { timeout: 170000 }).catch((e) => console.log('timeout', e.message.split('\n')[0]))
  console.log(JSON.stringify(await p.evaluate('({s:window.__stats,e:window.__error})')), ((Date.now() - t) / 1000).toFixed(1) + 's')
  await p.screenshot({ path: out }); await b.close()
})()
