// Build the submission PDFs from the branded HTML pages using Chrome CDP.
// Usage: node scripts/make_pdf.mjs
// Needs Chrome running with --remote-debugging-port=9333.
import { readFileSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

const jobs = [
  ['submission/pdf/dossier.html', 'submission/Advocate-GenHacks-2026.pdf', 'letter'],
  ['submission/pdf/one-pager.html', 'submission/Advocate-One-Pager.pdf', 'letter'],
]

for (const [html, out] of jobs) {
  const fileUrl = pathToFileURL(resolve(html)).href
  const target = await fetch(`http://127.0.0.1:9333/json/new?${encodeURIComponent(fileUrl)}`, { method: 'PUT' }).then((r) => r.json())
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
  await new Promise((resolveOpen, reject) => { ws.onopen = resolveOpen; ws.onerror = reject })
  const send = (method, params = {}) => new Promise((resolveSend, reject) => {
    const id = nextId++; pending.set(id, { resolve: resolveSend, reject }); ws.send(JSON.stringify({ id, method, params }))
  })
  const evaluate = async (expression) => {
    const res = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })
    if (res.exceptionDetails) throw new Error(res.exceptionDetails.text)
    return res.result?.value
  }

  await send('Page.enable')
  await send('Emulation.setDeviceMetricsOverride', { width: 816, height: 1056, deviceScaleFactor: 2, mobile: false })
  await send('Page.navigate', { url: fileUrl })
  await new Promise((r) => setTimeout(r, 800))
  const layout = await evaluate(`(async () => {
    await document.fonts.ready;
    await Promise.all([...document.images].map((img) => img.complete ? 0 : new Promise((res) => { img.onload = img.onerror = res; })));
    const pages = [...document.querySelectorAll('.page')];
    return {
      images: [...document.images].map((i) => ({ src: i.getAttribute('src'), ok: i.complete && i.naturalWidth > 0 })),
      pages: pages.map((p, i) => ({ index: i + 1, scrollHeight: p.scrollHeight, clientHeight: p.clientHeight, overflow: p.scrollHeight - p.clientHeight })),
    };
  })()`)
  const broken = layout.images.filter((i) => !i.ok)
  if (broken.length) console.log('BROKEN IMAGES:', broken)
  for (const p of layout.pages) {
    if (p.overflow > 1) console.log(`OVERFLOW page ${p.index}: content is ${p.overflow}px taller than the page (scrollHeight ${p.scrollHeight}, clientHeight ${p.clientHeight})`)
  }
  console.log(`${html}: ${layout.pages.length} page(s), overflow: ${layout.pages.map((p) => p.overflow).join(', ') || 'none'}`)

  const pdf = await send('Page.printToPDF', {
    printBackground: true,
    preferCSSPageSize: true,
    displayHeaderFooter: false,
    margin: { top: 0, right: 0, bottom: 0, left: 0 },
    paperWidth: 8.5,
    paperHeight: 11,
    scale: 1,
  })
  writeFileSync(out, Buffer.from(pdf.data, 'base64'))
  console.log(`wrote ${out} (${Math.round(readFileSync(out).length / 1024)} KB)`)

  await fetch(`http://127.0.0.1:9333/json/close/${target.id}`)
  ws.close()
}
process.exit(0)
