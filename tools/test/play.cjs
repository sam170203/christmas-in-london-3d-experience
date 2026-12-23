// Drives the real page like a visitor: node tools/test/play.cjs <outdir> [query] ; steps come from stdin as JS lines run with (page, shot, ev, sleep)
const { chromium } = require('playwright'), fs = require('fs')
const [out, query = 'q=low&free', size = '960x560'] = process.argv.slice(2), [w, h] = size.split('x').map(Number)
;(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] })
  const page = await b.newPage({ viewport: { width: w, height: h } }), log = [], t0 = Date.now()
  page.on('console', (m) => { if ((m.type() === 'error' || m.type() === 'warning') && !/Clock|ReadPixels|GPU stall/.test(m.text())) log.push(m.type() + ' ' + m.text().slice(0, 700)) }); page.on('pageerror', (e) => log.push('PAGEERROR ' + String(e.stack || e).slice(0, 900)))
  page.on('requestfailed', (r) => log.push('REQFAIL ' + r.url())); page.on('response', (r) => { if (r.status() >= 400) log.push(r.status() + ' ' + r.url()) })
  const sleep = (ms) => page.waitForTimeout(ms), ev = (s) => page.evaluate(s), say = (...a) => console.log(((Date.now() - t0) / 1000).toFixed(1) + 's', ...a), shot = async (n) => { await page.screenshot({ path: `${out}/${n}.png`, timeout: 60000 }); say('shot', n) }
  try { await page.goto(`http://localhost:${process.env.PORT || 5173}/?${query}`); await page.waitForFunction('window.__loaded||window.__error', null, { timeout: 150000 }); say('loaded', await ev('window.__error')); await new Function('page', 'shot', 'ev', 'sleep', 'say', 'return (async()=>{' + fs.readFileSync(0, 'utf8') + '})()')(page, shot, ev, sleep, say) } catch (e) { say('FAILED', String(e).slice(0, 600)) }
  console.log(log.slice(0, 14).join('\n') || 'console clean'); await b.close()
})()
