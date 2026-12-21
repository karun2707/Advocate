// All network calls live here — nothing else in the codebase touches the API.
// In dev, Vite proxies /api and /webhooks -> FastAPI (see vite.config.js).
// In prod, VITE_API_URL points at the deployed backend.
//
// Contract: api.js does NOT catch errors — they propagate to the component,
// which has the context to display them (error.response.status /
// error.response.data.detail are available on axios errors).
import axios from 'axios'

const client = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '',
  timeout: 10000,
  headers: { 'Content-Type': 'application/json' },
})

export const api = {
  submitGoal: (description, patient_context) =>
    client.post('/api/goals', { description, patient_context }).then((r) => r.data),
  getDrafts: () => client.get('/api/drafts').then((r) => r.data),
  approveDraft: (draftId) => client.post(`/api/drafts/${draftId}/approve`).then((r) => r.data),
  discardDraft: (draftId) => client.delete(`/api/drafts/${draftId}`).then((r) => r.data),
  getInbox: () => client.get('/api/inbox').then((r) => r.data),
  getConfig: () => client.get('/api/config').then((r) => r.data),
  pauseAdvocate: () => client.post('/api/pause').then((r) => r.data),
}
