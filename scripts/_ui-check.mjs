// Temporary UI smoke check via CDP against the running app (demo mode).
const url = 'http://127.0.0.1:8000/'
const target = await fetch(`http://127.0.0.1:9333/json/new?${encodeURIComponent(url)}`, { method: 'PUT' }).then((r) => r.json())
const ws = new WebSocket(target.webSocketDebuggerUrl)
let id = 1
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
  const n = id++; pending.set(n, { resolve, reject }); ws.send(JSON.stringify({ id: n, method, params }))
})
const evaluate = async (expression) => {
  const res = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })
  if (res.exceptionDetails) throw new Error(res.exceptionDetails.text + ' ' + (res.result?.description || ''))
  return res.result?.value
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
await send('Page.enable')
await send('Runtime.enable')
await send('Page.navigate', { url })
await sleep(2600)

// 1. Goal template chip fills the form and request type.
const tpl = await evaluate(`(() => {
  const chip = document.querySelector('.examples .example-chip');
  if (!chip) return 'no chip'; chip.click();
  return new Promise(r => setTimeout(() => r({
    text: document.querySelector('textarea.field')?.value.slice(0, 40),
    type: document.querySelector('.goal-type-select')?.value
  }), 300));
})()`)
console.log('template:', JSON.stringify(tpl))

// 2. Denial decoder fills sample and returns decoded result.
const denial = await evaluate(`(() => {
  const cards = document.querySelectorAll('.appeal-card');
  const card = cards[1];
  card.querySelector('.example-chip').click();
  return new Promise(r => setTimeout(() => {
    card.querySelector('button[type=submit]').click();
    setTimeout(() => r(document.querySelector('.decoded-box')?.innerText.slice(0, 120) || 'NO RESULT'), 900);
  }, 300));
})()`)
console.log('denial:', JSON.stringify(denial))

// 3. Toggle first task checkbox and confirm via API.
const task = await evaluate(`(() => {
  const box = document.querySelector('.task-item input[type=checkbox]');
  if (!box) return 'no task checkbox';
  box.click();
  return new Promise(r => setTimeout(async () => {
    const data = await fetch('/api/tasks').then(x => x.json());
    r({ done: data.tasks.filter(t => t.done).length, total: data.tasks.length, toast: document.querySelector('.toast')?.innerText || null });
  }, 800));
})()`)
console.log('task:', JSON.stringify(task))

// 4. Search filters replies.
const search = await evaluate(`(() => {
  const input = document.querySelector('.search-input');
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
  setter.call(input, 'pharmacy'); input.dispatchEvent(new Event('input', { bubbles: true }));
  return new Promise(r => setTimeout(() => {
    const sections = [...document.querySelectorAll('.section')].map(s => s.querySelector('h2')?.innerText.replace(/\\s+/g, ' ').trim());
    const inboxH = sections.find(s => s && s.startsWith('Replies'));
    const draftsH = sections.find(s => s && s.startsWith('Pending approval'));
    r({ inbox: inboxH, pending: draftsH });
  }, 400));
})()`)
console.log('search:', JSON.stringify(search))

// 5. Tab title reflects pending + urgent state after acknowledge.
const title = await evaluate(`document.title`)
console.log('title:', JSON.stringify(title))

// 6. Nudge button on stale sent draft creates a pending nudge.
const nudge = await evaluate(`(() => {
  const btn = [...document.querySelectorAll('button')].find(b => b.innerText === 'Draft nudge');
  if (!btn) return 'no nudge button';
  btn.click();
  return new Promise(r => setTimeout(async () => {
    const d = await fetch('/api/drafts').then(x => x.json());
    r({ nudges: d.drafts.filter(x => x.kind === 'nudge').length, toast: document.querySelector('.toast')?.innerText || null });
  }, 900));
})()`)
console.log('nudge:', JSON.stringify(nudge))

await fetch(`http://127.0.0.1:9333/json/close/${target.id}`)
ws.close()
process.exit(0)
