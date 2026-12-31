import { spawn } from 'node:child_process'
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const [url, cookie, ready, runs = '7', shot = ''] = process.argv.slice(2)
const profile = mkdtempSync(join(tmpdir(), 'bench-'))
const chrome = spawn('google-chrome', ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--no-first-run', '--window-size=1567,1100', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] })
const address = await new Promise((done) => chrome.stderr.on('data', (d) => { const m = /ws:\/\/\S+/.exec(d); if (m) done(m[0]) }))
const base = `http://${new URL(address).host}`
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

async function open() {
  const tab = await (await fetch(`${base}/json/new?about:blank`, { method: 'PUT' })).json()
  const ws = new WebSocket(tab.webSocketDebuggerUrl)
  await new Promise((r) => (ws.onopen = r))
  let id = 0
  const waiting = new Map(), hooks = []
  ws.onmessage = ({ data }) => { const m = JSON.parse(data); if (m.id) { waiting.get(m.id)?.(m.result ?? m); waiting.delete(m.id) } else hooks.forEach((h) => h(m)) }
  const send = (method, params = {}) => new Promise((r) => { waiting.set(++id, r); ws.send(JSON.stringify({ id, method, params })) })
  return { send, hooks, close: () => { ws.close(); return fetch(`${base}/json/close/${tab.id}`) } }
}

async function measure(cold) {
  const { send, hooks, close } = await open()
  for (const d of ['Page', 'Network', 'Performance', 'Runtime']) await send(`${d}.enable`)
  if (cold) await send('Network.clearBrowserCache')
  for (const one of cookie.split('; ').filter(Boolean)) { const at = one.indexOf('='); await send('Network.setCookie', { url, name: one.slice(0, at), value: one.slice(at + 1) }) }
  let bytes = 0, requests = 0
  hooks.push((m) => { if (m.method === 'Network.loadingFinished') bytes += m.params.encodedDataLength; if (m.method === 'Network.requestWillBeSent') requests++ })
  await send('Page.addScriptToEvaluateOnNewDocument', { source: `(() => { const look = () => { let ok = false; try { ok = (${ready}) } catch {} ; if (ok) { requestAnimationFrame(() => { window.__ready = performance.now() }) } else setTimeout(look, 10) }; look() })()` })
  await send('Page.navigate', { url })
  let at = null
  for (let i = 0; i < 600 && at == null; i++) { await sleep(50); at = (await send('Runtime.evaluate', { expression: 'window.__ready ?? null' })).result?.value ?? null }
  await sleep(1500)
  const metrics = Object.fromEntries((await send('Performance.getMetrics')).metrics.map((m) => [m.name, m.value]))
  if (shot && !cold) writeFileSync(shot, Buffer.from((await send('Page.captureScreenshot')).data, 'base64'))
  await close()
  return { ready_ms: at, kb: bytes / 1024, requests, cpu_ms: metrics.TaskDuration * 1000, heap_mb: metrics.JSHeapUsedSize / 1048576, nodes: metrics.Nodes }
}
const show = (rows) => Object.fromEntries(Object.keys(rows[0]).map((k) => { const v = rows.map((r) => r[k]).sort((a, b) => a - b); return [k, { median: +v[v.length >> 1].toFixed(1), min: +v[0].toFixed(1), max: +v.at(-1).toFixed(1) }] }))
const good = async (cold) => { for (let i = 0; i < 3; i++) { const one = await measure(cold); if (one.ready_ms != null) return one; missed++ } throw new Error('the page never became ready') }
let missed = 0
await good(true)
const cold = [], warm = []
for (let i = 0; i < +runs; i++) cold.push(await good(true))
for (let i = 0; i < 3; i++) await good(false)
for (let i = 0; i < +runs; i++) warm.push(await good(false))
console.log(JSON.stringify({ cold: show(cold), warm: show(warm), missed }))
chrome.kill(); await sleep(400); rmSync(profile, { recursive: true, force: true })
