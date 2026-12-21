import React, { useState } from 'react'
import { api } from '../api.js'

function timeAgo(iso) {
  if (!iso) return 'sent recently'
  const then = new Date(iso).getTime()
  if (Number.isNaN(then)) return 'sent recently'
  const mins = Math.max(0, Math.round((Date.now() - then) / 60000))
  if (mins < 1) return 'just sent'
  if (mins < 60) return `sent ${mins} min ago`
  const hrs = Math.round(mins / 60)
  if (hrs < 24) return `sent ${hrs} hr${hrs > 1 ? 's' : ''} ago`
  const days = Math.round(hrs / 24)
  return `sent ${days} day${days > 1 ? 's' : ''} ago`
}

// Sent mail with reply status and a "Draft nudge" action for stale emails.
export default function SentList({ sentDrafts, messages, allDrafts, onAction, notify, paused }) {
  const [busyId, setBusyId] = useState(null)
  const [errors, setErrors] = useState({})

  const hasReply = (draft) =>
    messages.some(
      (m) =>
        m.status !== 'blocked' &&
        m.from_address === draft.to &&
        (!draft.sent_at || (m.created_at || '') > draft.sent_at)
    )

  const hasPendingNudge = (draft) =>
    allDrafts.some(
      (d) =>
        d.kind === 'nudge' &&
        d.source_draft_id === draft.id &&
        d.status === 'pending_approval'
    )

  async function nudge(draft) {
    if (busyId) return
    setBusyId(draft.id)
    setErrors((prev) => ({ ...prev, [draft.id]: null }))
    try {
      await api.nudgeDraft(draft.id)
      notify?.('Follow-up nudge added to Pending approval')
      await onAction()
    } catch (e) {
      setErrors((prev) => ({
        ...prev,
        [draft.id]: e.response?.data?.detail || 'Could not draft a nudge. Try again.',
      }))
    } finally {
      setBusyId(null)
    }
  }

  return (
    <section className="section">
      <h2>Sent <span className="count">{sentDrafts.length}</span></h2>
      {sentDrafts.length === 0 ? (
        <p className="section-empty">Nothing sent yet.</p>
      ) : (
        sentDrafts.map((d) => {
          const replied = hasReply(d)
          const nudgePending = hasPendingNudge(d)
          return (
            <div key={d.id} className="item-card">
              <div className="card-head">
                <p className="meta-line"><strong>{d.subject}</strong> → {d.to}</p>
                <span className={`badge ${replied ? 'badge-green' : d.kind === 'nudge' ? 'badge-amber' : 'badge-amber'}`}>
                  {replied ? 'Reply received' : nudgePending ? 'Nudge pending' : 'No reply yet'}
                </span>
              </div>
              <p className="meta-line">{d.summary}</p>
              <p className="meta-line sent-time">{timeAgo(d.sent_at)}</p>
              {!replied && !nudgePending && d.kind !== 'nudge' && (
                <div className="card-actions">
                  <button
                    className="btn btn-ghost btn-sm"
                    onClick={() => nudge(d)}
                    disabled={busyId === d.id || paused}
                    title="Draft a polite follow-up email for your approval"
                  >
                    {busyId === d.id ? 'Drafting…' : 'Draft nudge'}
                  </button>
                </div>
              )}
              {errors[d.id] && <p className="form-error">{errors[d.id]}</p>}
            </div>
          )
        })
      )}
    </section>
  )
}
