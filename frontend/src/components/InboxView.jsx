import React from 'react'

const RISK_LABEL = {
  low: 'Review risk: low',
  medium: 'Review risk: medium',
  high: 'Review risk: high',
}

// Translated replies + needs_human + urgent. Newest-first; badges by state.
function ReplyCard({ m }) {
  const isUrgent = m.status === 'urgent'
  const needsReview = m.status === 'needs_human'
  const actionNeeded = m.action_needed === true && !isUrgent && !needsReview

  const badge = isUrgent
    ? { text: 'Urgent', cls: 'badge-urgent' }
    : needsReview
      ? { text: 'Needs review', cls: 'badge-amber' }
      : actionNeeded
        ? { text: 'Action needed', cls: 'badge-amber' }
        : { text: 'Processed', cls: 'badge-green' }

  const risk = m.review_risk || (isUrgent ? 'high' : needsReview || actionNeeded ? 'medium' : 'low')
  const labels = m.labels || []

  const cardClass = isUrgent
    ? 'item-card urgent'
    : needsReview
      ? 'item-card reply-review'
      : actionNeeded
        ? 'item-card reply-action'
        : 'item-card reply-processed'

  return (
    <div className={cardClass}>
      <div className="card-head">
        <p className="meta-line"><strong>From:</strong> {m.from_address}</p>
        <div className="badge-group">
          <span className={`badge ${badge.cls}`}>{badge.text}</span>
          <span
            className={`badge risk-badge risk-${risk}`}
            title="How much attention this reply needs. High-risk replies include urgent or blocked mail."
          >
            {RISK_LABEL[risk] || `Review risk: ${risk}`}
          </span>
        </div>
      </div>
      <p className="meta-line"><strong>Subject:</strong> {m.subject}</p>
      {labels.length > 0 && (
        <div className="label-chips" aria-label="Agentboxd security labels">
          {labels.map((label) => (
            <span key={label} className="label-chip">{label}</span>
          ))}
        </div>
      )}
      {m.plain_summary ? (
        <p className="reply-summary">{m.plain_summary}</p>
      ) : (
        <p className="section-empty">No summary available.</p>
      )}
      {m.summary_language === 'es' && (
        <p className="excerpt-note">
          Spanish summary from a fixed word map, not a translator.
        </p>
      )}
      {m.summary_language === 'es' && m.summary_original && (
        <details className="details-toggle">
          <summary>Show English summary</summary>
          <p className="reply-summary">{m.summary_original}</p>
        </details>
      )}
      {m.next_step && (
        <p className="next-step"><strong>Next step:</strong> {m.next_step}</p>
      )}
      {actionNeeded && !m.next_step && (
        <p className="next-step">
          To follow up, describe what you need in the Goal box above.
        </p>
      )}
      {(needsReview || isUrgent) && m.raw_body && (
        <details className="details-toggle">
          <summary>
            {needsReview ? 'Show original message' : 'Show original message content'}
          </summary>
          <pre className={`code-block ${isUrgent ? 'urgent' : ''}`}>{m.raw_body}</pre>
          {isUrgent && (
            <p className="excerpt-note">Exact excerpt — not translated by AI</p>
          )}
        </details>
      )}
    </div>
  )
}

export default function InboxView({ messages }) {
  return (
    <section className="section">
      <h2>Replies — in plain English <span className="count">{messages.length}</span></h2>
      <p className="section-note">
        Every reply is summarized, never diagnosed. Urgent clinical language is shown verbatim.
        A reply that looks non-English is held for you unless Agentboxd clearly scored it.
      </p>
      {messages.length === 0 ? (
        <p className="section-empty">
          No replies yet. Sent emails will appear here when responses arrive.
        </p>
      ) : (
        messages.map((m) => <ReplyCard key={m.id} m={m} />)
      )}
    </section>
  )
}
