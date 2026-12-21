import React, { useState } from 'react'
import { api } from '../api.js'

// 4.3 DraftApproval — pending drafts with per-card loading state.
// A failed approve keeps the card in place with an inline error (the caregiver
// must never be uncertain whether an email was sent).
function DraftCard({ draft, onAction, paused }) {
  const [actionInFlight, setActionInFlight] = useState(false)
  const [cardError, setCardError] = useState(null)

  // Phase 2 marks these by appending "(SUGGESTED FOLLOW-UP …)" context into the
  // goal and the suffix "(Suggested follow-up — review before sending)" to the
  // summary — detect either marker so the amber label can't be missed.
  const suggested =
    (draft.summary || '').includes('SUGGESTED FOLLOW-UP') ||
    (draft.summary || '').includes('Suggested follow-up')

  async function approve() {
    if (actionInFlight) return
    setActionInFlight(true)
    setCardError(null)
    try {
      await api.approveDraft(draft.id)
      await onAction()
    } catch (e) {
      const status = e.response?.status
      if (status === 422) {
        setCardError('⚠ Could not send — recipient not on allowed list. Check Agentboxd settings.')
      } else if (status === 423) {
        setCardError('⚠ Advocate is paused. Cannot send.')
      } else if (status === 400) {
        setCardError('⚠ Draft is no longer available.')
        await onAction()  // refresh — draft is gone or already sent
      } else {
        setCardError('⚠ Something went wrong. Email was not sent. Try again.')
      }
    } finally {
      setActionInFlight(false)
    }
  }

  async function discard() {
    if (actionInFlight) return
    setActionInFlight(true)
    setCardError(null)
    try {
      await api.discardDraft(draft.id)
      await onAction()
    } catch (e) {
      setCardError('⚠ Could not discard — please try again.')
      setActionInFlight(false)
    }
  }

  return (
    <div
      style={{
        background: '#fff',
        border: `1px solid ${suggested ? '#f59e0b' : '#e5e7eb'}`,
        borderLeft: `4px solid ${suggested ? '#f59e0b' : '#2563eb'}`,
        borderRadius: 8,
        padding: 16,
        marginBottom: 12,
      }}
    >
      {suggested && (
        <p style={{ margin: '0 0 8px', fontSize: 11, fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em', color: '#b45309' }}>
          🤖 Suggested by Advocate based on a reply
        </p>
      )}
      <p style={{ margin: '0 0 4px', fontSize: 13, color: '#666' }}>
        <strong style={{ color: '#111' }}>📧 To:</strong> {draft.to}
      </p>
      <p style={{ margin: '0 0 10px', fontSize: 13, color: '#666' }}>
        <strong style={{ color: '#111' }}>Subject:</strong> {draft.subject}
      </p>
      {/* Summary box — the caregiver approves by reading this alone. */}
      <div style={{ background: '#fffbeb', border: '1px solid #fde68a', borderRadius: 6, padding: 10, marginBottom: 10 }}>
        <p style={{ margin: 0, fontSize: 14, lineHeight: 1.6 }}>💬 {draft.summary}</p>
      </div>
      <details style={{ marginBottom: 10 }}>
        <summary style={{ cursor: 'pointer', fontSize: 13, color: '#666' }}>▶ Show full email</summary>
        <pre
          style={{
            whiteSpace: 'pre-wrap',
            fontFamily: 'ui-monospace, monospace',
            fontSize: 13,
            background: '#f9fafb',
            border: '1px solid #e5e7eb',
            borderRadius: 6,
            padding: 10,
            marginTop: 8,
            maxHeight: 300,
            overflow: 'auto',
          }}
        >
          {draft.body}
        </pre>
      </details>
      <div style={{ display: 'flex', gap: 8 }}>
        <button
          onClick={approve}
          disabled={actionInFlight || paused}
          title={paused ? 'Advocate is paused — cannot send' : ''}
          style={{
            background: paused || actionInFlight ? '#9ca3af' : '#10b981',
            color: '#fff',
            border: 'none',
            borderRadius: 8,
            padding: '8px 16px',
            fontSize: 14,
            fontWeight: 600,
            cursor: actionInFlight || paused ? 'not-allowed' : 'pointer',
          }}
        >
          {actionInFlight ? 'Sending…' : '✓ Approve & Send'}
        </button>
        <button
          onClick={discard}
          disabled={actionInFlight}
          style={{
            background: 'transparent',
            color: '#dc2626',
            border: '1px solid #dc2626',
            borderRadius: 8,
            padding: '8px 16px',
            fontSize: 14,
            cursor: actionInFlight ? 'not-allowed' : 'pointer',
          }}
        >
          ✕ Discard
        </button>
      </div>
      {cardError && <p style={{ color: '#dc2626', fontSize: 13, margin: '8px 0 0' }}>{cardError}</p>}
    </div>
  )
}

export default function DraftApproval({ pendingDrafts, onAction, paused }) {
  return (
    <section style={{ background: '#fffbeb', border: '1px solid #e5e7eb', borderRadius: 8, padding: 16, marginBottom: 24 }}>
      <h2 style={{ fontSize: 16, fontWeight: 600, margin: '0 0 12px' }}>
        📋 Pending Approval ({pendingDrafts.length})
      </h2>
      {pendingDrafts.length === 0 ? (
        <p style={{ color: '#666', fontSize: 14, margin: 0 }}>
          No drafts waiting for approval. Submit a goal above to get started.
        </p>
      ) : (
        pendingDrafts.map((d) => <DraftCard key={d.id} draft={d} onAction={onAction} paused={paused} />)
      )}
    </section>
  )
}
