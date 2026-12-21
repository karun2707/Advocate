// Capture a real screenshot of the running dashboard with Chrome DevTools Protocol.
// Usage: node scripts/screenshot.mjs <url> <out.png> <width> <height> [--mobile] [--full]
// Requires Chrome already running with: --headless=new --remote-debugging-port=9333
const [url, out, widthArg, heightArg, ...flags] = process.argv.slice(2)
const width = Number(widthArg || 1600)
const height = Number(heightArg || 1000)
const mobile = flags.includes('--mobile')
const full = flags.includes('--full')

import { writeFileSync } from 'node:fs'

const target = await fetch(`http://127.0.0.1:9333/json/new?${encodeURIComponent(url)}`, { method: 'PUT' }).then((r) => r.json())
const ws = new WebSocket(target.webSocketDebuggerUrl)
let nextId = 1
const pending = new Map()
ws.onmessage = (ev) => {
  const msg = JSON.parse(ev.data)
  if (msg.id && pending.has(msg.id)) {
    const { resolve, reject } = pending.get(msg.id)
    pending.delete(msg.id)
    msg.error ? reject(new Error(msg.error.message)) : resolve(msg.result)
  }
}
await new Promise((resolve, reject) => { ws.onopen = resolve; ws.onerror = reject })
const send = (method, params = {}) => new Promise((resolve, reject) => {
  const id = nextId++
  pending.set(id, { resolve, reject })
  ws.send(JSON.stringify({ id, method, params }))
})

await send('Page.enable')
await send('Emulation.setDeviceMetricsOverride', {
  width,
  height,
  deviceScaleFactor: mobile ? 2 : 1,
  mobile,
})
await send('Page.navigate', { url })
await new Promise((r) => setTimeout(r, 2500))
const metrics = await send('Page.getLayoutMetrics')
const contentHeight = Math.ceil(metrics.cssContentSize?.height || metrics.contentSize.height)
const shotHeight = full ? Math.min(contentHeight, 10000) : height
const result = await send('Page.captureScreenshot', {
  format: 'png',
  captureBeyondViewport: full,
  clip: { x: 0, y: 0, width, height: shotHeight, scale: 1 },
})
writeFileSync(out, Buffer.from(result.data, 'base64'))
console.log(`saved ${out} (${width}x${shotHeight}${mobile ? ', mobile' : ''})`)
await fetch(`http://127.0.0.1:9333/json/close/${target.id}`)
ws.close()
process.exit(0)
