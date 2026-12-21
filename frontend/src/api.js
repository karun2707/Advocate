// All network calls live here — nothing else in the codebase touches the API.
// In dev, Vite proxies /api and /webhooks -> FastAPI (see vite.config.js).
// In prod, FastAPI serves the built frontend on the same origin (or set VITE_API_URL).
import axios from 'axios'

const client = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
})

export const api = {
  submitGoal: (description, patient_context) =>
    client.post('/api/goals', { description, patient_context }).then((r) => r.data),
  getDrafts: () => client.get('/api/drafts').then((r) => r.data),
  editDraft: (draftId, fields) =>
    client.patch(`/api/drafts/${draftId}`, fields).then((r) => r.data),
  approveDraft: (draftId) => client.post(`/api/drafts/${draftId}/approve`).then((r) => r.data),
  discardDraft: (draftId) => client.delete(`/api/drafts/${draftId}`).then((r) => r.data),
  getInbox: () => client.get('/api/inbox').then((r) => r.data),
  getActivity: () => client.get('/api/activity').then((r) => r.data),
  getConfig: () => client.get('/api/config').then((r) => r.data),
  getExport: () => client.get('/api/export', { responseType: 'text' }).then((r) => r.data),
  pauseAdvocate: () => client.post('/api/pause').then((r) => r.data),
  seedDemo: () => client.post('/api/demo/seed').then((r) => r.data),
  resetDemo: () => client.post('/api/demo/reset').then((r) => r.data),
}
