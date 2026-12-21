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
  // Goals + drafts
  getTemplates: () => client.get('/api/goals/templates').then((r) => r.data),
  submitGoal: (description, patient_context, goal_type = 'auto') =>
    client.post('/api/goals', { description, patient_context, goal_type }).then((r) => r.data),
  getDrafts: () => client.get('/api/drafts').then((r) => r.data),
  editDraft: (draftId, fields) =>
    client.patch(`/api/drafts/${draftId}`, fields).then((r) => r.data),
  approveDraft: (draftId) => client.post(`/api/drafts/${draftId}/approve`).then((r) => r.data),
  discardDraft: (draftId) => client.delete(`/api/drafts/${draftId}`).then((r) => r.data),
  nudgeDraft: (draftId) => client.post(`/api/drafts/${draftId}/nudge`).then((r) => r.data),

  // Appeals + denial decoding
  createAppeal: (fields) => client.post('/api/appeals', fields).then((r) => r.data),
  explainDenial: (text) => client.post('/api/denials/explain', { text }).then((r) => r.data),

  // Inbox + audit
  getInbox: () => client.get('/api/inbox').then((r) => r.data),
  getActivity: () => client.get('/api/activity').then((r) => r.data),
  verifyActivity: () => client.get('/api/activity/verify').then((r) => r.data),
  getAuditExport: () => client.get('/api/activity/export').then((r) => r.data),
  getSummary: () => client.get('/api/summary').then((r) => r.data),
  getConfig: () => client.get('/api/config').then((r) => r.data),
  getHealth: () => client.get('/health').then((r) => r.data),
  getExport: () => client.get('/api/export', { responseType: 'text' }).then((r) => r.data),
  pauseAdvocate: () => client.post('/api/pause').then((r) => r.data),

  // To-do list
  getTasks: () => client.get('/api/tasks').then((r) => r.data),
  createTask: (title, detail = '') => client.post('/api/tasks', { title, detail }).then((r) => r.data),
  updateTask: (taskId, fields) =>
    client.patch(`/api/tasks/${taskId}`, fields).then((r) => r.data),
  deleteTask: (taskId) => client.delete(`/api/tasks/${taskId}`).then((r) => r.data),

  // Care profile + care team
  getProfile: () => client.get('/api/profile').then((r) => r.data),
  updateProfile: (fields) => client.put('/api/profile', fields).then((r) => r.data),
  getContacts: () => client.get('/api/contacts').then((r) => r.data),
  addContact: (fields) => client.post('/api/contacts', fields).then((r) => r.data),
  deleteContact: (contactId) => client.delete(`/api/contacts/${contactId}`).then((r) => r.data),

  // Demo tools
  seedDemo: () => client.post('/api/demo/seed').then((r) => r.data),
  resetDemo: () => client.post('/api/demo/reset').then((r) => r.data),
}
