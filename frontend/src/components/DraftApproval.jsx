import React, { useState } from 'react'
import { api } from '../api.js'

// Pending drafts with per-card loading, inline errors, and caregiver editing.
// A failed approve keeps the card in place — the caregiver must never be
// uncertain whether an email was sent.
function DraftCard({ draft, onAction, paused, notify }) {
  const [actionInFlight, setActionInFlight] = useState(false)
  const [cardError, setCardError] = useState(null)
  const [editing, setEditing] = useState(false)
  const [editSubject, setEditSubject] = useState(draft.subject)
  const [editSummary, setEditSummary] = useState(draft.summary)
  const [editBody, setEditBody] = useState(draft.body)

  const suggested =
    draft.kind === 'follow_up' ||
    (draft.summary || '').includes('SUGGESTED FOLLOW-UP') ||
    (draft.summary || '').includes('Suggested follow-up')
  const kindLabel =
    draft.kind === 'appeal'
      ? 'Appeal letter — review before sending'
      : draft.kind === 'nudge'
        ? 'Suggested follow-up nudge — review before sending'
        : suggested
          ? 'Suggested by Advocate based on a reply'
          : null

  async function approve() {
    if (actionInFlight) return
    setActionInFlight(true)
    setCardError(null)
    try {
      await api.approveDraft(draft.id)
      notify?.('Email approved & sent')
      await onAction()
    } catch (e) {
      const status = e.response?.status
      if (status === 422) {
        setCardError('Could not send — recipient not on the allowed list. Check Agentboxd settings.')
      } else if (status === 423) {
        setCardError('Advocate is paused. Cannot send.')
      } else if (status === 400) {
        setCardError('Draft is no longer available.')
        await onAction()
      } else {
        setCardError('Something went wrong. Email was not sent. Try again.')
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
      notify?.('Draft discarded')
      await onAction()
    } catch (e) {
      setCardError('Could not discard — please try again.')
      setActionInFlight(false)
    }
  }

  async function saveEdit() {
    if (actionInFlight) return
    if (!editSubject.trim() || !editBody.trim() || !editSummary.trim()) {
      setCardError('Subject, summary, and body cannot be empty.')
      return
    }
    setActionInFlight(true)
    setCardError(null)
    try {
      await api.editDraft(draft.id, {
        subject: editSubject,
        summary: editSummary,
        body: editBody,
      })
      setEditing(false)
      notify?.('Draft changes saved')
      await onAction()
    } catch (e) {
      setCardError(e.response?.data?.detail || 'Could not save your edits. Try again.')
    } finally {
      setActionInFlight(false)
    }
  }

  function startEdit() {
    setEditSubject(draft.subject)
    setEditSummary(draft.summary)
    setEditBody(draft.body)
    setCardError(null)
    setEditing(true)
  }

  return (
    <div className={`item-card ${suggested ? 'suggested' : ''}`}>
      {kindLabel && (
        <p className="card-eyebrow">{kindLabel}</p>
      )}
      <p className="meta-line"><strong>To:</strong> {draft.to}</p>
      <p className="meta-line"><strong>Subject:</strong> {draft.subject}</p>

      {editing ? (
        <div className="edit-form">
          <div>
            <label htmlFor={`subject-${draft.id}`}>Subject</label>
            <input
              id={`subject-${draft.id}`}
              className="field"
              value={editSubject}
              onChange={(e) => setEditSubject(e.target.value)}
            />
          </div>
          <div>
            <label htmlFor={`summary-${draft.id}`}>Plain-English summary</label>
            <input
              id={`summary-${draft.id}`}
              className="field"
              value={editSummary}
              onChange={(e) => setEditSummary(e.target.value)}
            />
          </div>
          <div>
            <label htmlFor={`body-${draft.id}`}>Email body</label>
            <textarea
              id={`body-${draft.id}`}
              className="field"
              rows={8}
              value={editBody}
              onChange={(e) => setEditBody(e.target.value)}
            />
          </div>
        </div>
      ) : (
        <>
          <div className="summary-box">
            <strong>Plain-English summary</strong>
            {draft.summary}
          </div>
          <details className="details-toggle">
            <summary>Show full email</summary>
            <pre className="code-block">{draft.body}</pre>
          </details>
        </>
      )}

      <div className="card-actions">
        {editing ? (
          <>
            <button className="btn btn-success btn-sm" onClick={saveEdit} disabled={actionInFlight}>
              {actionInFlight ? 'Saving…' : 'Save changes'}
            </button>
            <button
              className="btn btn-ghost btn-sm"
              onClick={() => { setEditing(false); setCardError(null) }}
              disabled={actionInFlight}
            >
              Cancel
            </button>
          </>
        ) : (
          <>
            <button className="btn btn-success" onClick={approve} disabled={actionInFlight || paused}>
              {actionInFlight ? 'Sending…' : 'Approve & Send'}
            </button>
            <button className="btn btn-ghost btn-sm" onClick={startEdit} disabled={actionInFlight}>
              Edit
            </button>
            <button className="btn btn-outline-danger btn-sm" onClick={discard} disabled={actionInFlight}>
              Discard
            </button>
          </>
        )}
      </div>
      {cardError && <p className="form-error">{cardError}</p>}
    </div>
  )
}

export default function DraftApproval({ pendingDrafts, onAction, paused, notify }) {
  return (
    <section className="section sc-drafts">
      <h2>Pending approval <span className="count">{pendingDrafts.length}</span></h2>
      {pendingDrafts.length === 0 ? (
        <p className="section-empty">
          No drafts waiting for approval. Submit a goal above or load the demo scenario.
        </p>
      ) : (
        pendingDrafts.map((d) => (
          <DraftCard key={d.id} draft={d} onAction={onAction} paused={paused} notify={notify} />
        ))
      )}
    </section>
  )
}
