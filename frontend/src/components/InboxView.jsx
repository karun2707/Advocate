import React from 'react'

// 4.4 InboxView — translated replies + needs_human + urgent (persisted after
// banner acknowledgment). Newest-first; badges by state.
function ReplyCard({ m }) {
  const isUrgent = m.status === 'urgent'
  const needsReview = m.status === 'needs_human'
  const actionNeeded = m.action_needed === true && !isUrgent && !needsReview

  const badge = isUrgent
    ? { text: '⚠ URGENT', bg: '#dc2626' }
    : needsReview
      ? { text: '👁 Needs Review', bg: '#f59e0b' }
      : actionNeeded
        ? { text: '⚡ Action Needed', bg: '#f59e0b' }
        : { text: '✓ Processed', bg: '#10b981' }

  return (
    <div
      style={{
        background: '#fff',
        border: isUrgent ? '2px solid #dc2626' : '1px solid #e5e7eb',
        borderRadius: 8,
        padding: 16,
        marginBottom: 12,
      }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 }}>
        <p style={{ margin: 0, fontSize: 13, color: '#666' }}>
          <strong style={{ color: '#111' }}>From:</strong> {m.from_address}
        </p>
        <span
          style={{
            background: badge.bg,
            color: '#fff',
            borderRadius: 999,
            padding: '2px 10px',
            fontSize: 11,
            fontWeight: 700,
            textTransform: 'uppercase',
            letterSpacing: '0.05em',
            whiteSpace: 'nowrap',
          }}
        >
          {badge.text}
        </span>
      </div>
      <p style={{ margin: '4px 0 10px', fontSize: 13, color: '#666' }}>
        <strong style={{ color: '#111' }}>Subject:</strong> {m.subject}
      </p>
      {m.plain_summary ? (
        <p style={{ margin: 0, fontSize: 14, lineHeight: 1.6 }}>{m.plain_summary}</p>
      ) : (
        <p style={{ margin: 0, fontSize: 14, color: '#666', fontStyle: 'italic' }}>No summary available.</p>
      )}
      {actionNeeded && (
        <p style={{ margin: '8px 0 0', fontSize: 13, color: '#b45309' }}>
          To follow up, describe what you need in the Goal box above.
        </p>
      )}
      {(needsReview || isUrgent) && m.raw_body && (
        <details style={{ marginTop: 10 }}>
          <summary style={{ cursor: 'pointer', fontSize: 13, color: '#666' }}>
            ▶ {needsReview ? 'Show original message' : 'Show original message content'}
          </summary>
          <pre
            style={{
              whiteSpace: 'pre-wrap',
              fontFamily: 'ui-monospace, monospace',
              fontSize: 13,
              background: '#fff',
              border: isUrgent ? '2px dashed #dc2626' : '1px solid #e5e7eb',
              borderRadius: 6,
              padding: 10,
              marginTop: 8,
            }}
          >
            {m.raw_body}
          </pre>
          {isUrgent && (
            <p style={{ margin: '6px 0 0', fontSize: 12, color: '#666', fontStyle: 'italic' }}>
              Exact excerpt — not translated by AI
            </p>
          )}
        </details>
      )}
    </div>
  )
}

export default function InboxView({ messages }) {
  return (
    <section style={{ background: '#f0fdf4', border: '1px solid #e5e7eb', borderRadius: 8, padding: 16, marginBottom: 24 }}>
      <h2 style={{ fontSize: 16, fontWeight: 600, margin: '0 0 12px' }}>
        📥 Replies — in plain English ({messages.length})
      </h2>
      {messages.length === 0 ? (
        <p style={{ color: '#666', fontSize: 14, margin: 0 }}>
          No replies yet. Sent emails will appear here when responses arrive.
        </p>
      ) : (
        messages.map((m) => <ReplyCard key={m.id} m={m} />)
      )}
    </section>
  )
}
