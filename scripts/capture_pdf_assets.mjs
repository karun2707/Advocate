// Capture individual dashboard sections for the PDF dossier.
// Usage: node scripts/capture_pdf_assets.mjs
// Needs the app on :8000 (demo scenario seeded) and Chrome CDP on :9333.
// The dashboard has five views (#today, #approvals, #inbox, #care, #records);
// the script visits each view and crops every matching section.
import { mkdirSync, writeFileSync } from 'node:fs'

const base = process.env.APP_URL || 'http://127.0.0.1:8000/'
mkdirSync('submission/assets/pdf', { recursive: true })
await fetch(`${base}api/demo/seed`, { method: 'POST' })

const target = await fetch(`http://127.0.0.1:9333/json/new?${encodeURIComponent(base)}`, { method: 'PUT' }).then((r) => r.json())
const ws = new WebSocket(target.webSocketDebuggerUrl)
let nextId = 1
const pending = new Map()
ws.onmessage = (ev) => {
  const msg = JSON.parse(ev.data)
  if (msg.id && pending.has(msg.id)) {
    const p = pending.get(msg.id); pending.delete(msg.id)
    msg.error ? p.reject(new Error(msg.error.message)) : p.resolve(msg.result)
  }
}
await new Promise((resolve, reject) => { ws.onopen = resolve; ws.onerror = reject })
const send = (method, params = {}) => new Promise((resolve, reject) => {
  const id = nextId++; pending.set(id, { resolve, reject }); ws.send(JSON.stringify({ id, method, params }))
})
const evaluate = async (expression) => {
  const res = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })
  if (res.exceptionDetails) throw new Error(res.exceptionDetails.text)
  return res.result?.value
}

await send('Page.enable')
await send('Emulation.setDeviceMetricsOverride', { width: 1600, height: 1000, deviceScaleFactor: 2, mobile: false })

const VIEWS = ['today', 'approvals', 'inbox', 'care', 'records']

const collect = `(() => {
  const map = [
    ['summary', 'This week'],
    ['goal', 'New goal'],
    ['drafts', 'Pending approval'],
    ['sent', 'Sent'],
    ['tasks', 'To-do list'],
    ['replies', 'Replies'],
    ['blocked', 'Blocked'],
    ['appeals', 'Appeals'],
    ['profile', 'Care profile'],
    ['timeline', 'Activity timeline'],
  ];
  const out = [];
  document.querySelectorAll('.section').forEach((el) => {
    const title = el.querySelector('h2')?.innerText || '';
    const found = map.find(([, prefix]) => title.startsWith(prefix));
    if (!found) return;
    if (out.some((o) => o.key === found[0])) return;
    const r = el.getBoundingClientRect();
    out.push({ key: found[0], x: r.left + window.scrollX, y: r.top + window.scrollY, width: r.width, height: r.height });
  });
  return out;
})()`

const seen = new Set()
for (const view of VIEWS) {
  await send('Page.navigate', { url: `${base}#${view}` })
  await new Promise((r) => setTimeout(r, 2500))
  // Open the first draft's reasoning trace so the PDF shows it.
  if (view === 'approvals') {
    await evaluate(`(() => { const d = document.querySelector('.sc-drafts .item-card details.why-draft'); if (d) d.open = true; })()`)
    await new Promise((r) => setTimeout(r, 250))
  }
  const sections = await evaluate(collect)
  for (const s of sections) {
    if (seen.has(s.key)) continue
    seen.add(s.key)
    const shot = await send('Page.captureScreenshot', {
      format: 'png',
      captureBeyondViewport: true,
      clip: { x: s.x, y: s.y, width: s.width, height: Math.min(s.height, 2600), scale: 1 },
    })
    const file = `submission/assets/pdf/${s.key}.png`
    writeFileSync(file, Buffer.from(shot.data, 'base64'))
    console.log(`saved ${file} (${Math.round(s.width)}x${Math.round(Math.min(s.height, 2600))} css px)`)
  }
}

await fetch(`http://127.0.0.1:9333/json/close/${target.id}`)
ws.close()
process.exit(0)
