import React from 'react'
import Icon from './ui/Icon.jsx'

// The most safety-critical UI element. Rendered in document flow at the top so
// the caregiver can never miss it. Acknowledgment is local UI state; the
// message stays in the Replies section after dismissal.
export default function UrgentAlertBanner({ urgentMessages, acknowledgedIds, onAcknowledge }) {
  const visible = urgentMessages.filter((m) => !acknowledgedIds.has(m.id))
  if (visible.length === 0) return null

  const latest = visible[0] // urgentMessages are sorted newest-first
  const others = visible.length - 1

  return (
    <div className="urgent-banner" role="alert" aria-live="assertive">
      <p className="urgent-title">
        <Icon name="alert" size={18} />
        Urgent medical alert
      </p>
      <div className="urgent-message">
        This may require immediate medical attention. Contact the patient's doctor or call 911 now.
      </div>
      <p className="urgent-meta">
        <strong>From:</strong> {latest.from_address} · <strong>Subject:</strong> {latest.subject}
      </p>
      {latest.raw_body && (
        <details className="details-toggle">
          <summary>Show original message content</summary>
          <pre className="code-block urgent">{latest.raw_body}</pre>
          <p className="excerpt-note">Exact excerpt — not translated by AI</p>
        </details>
      )}
      <button className="btn btn-success" onClick={() => onAcknowledge(latest.id)}>
        I have seen this — Acknowledge
      </button>
      {others > 0 && (
        <p className="urgent-more">
          + {others} other urgent message{others > 1 ? 's' : ''} — see the Inbox.
        </p>
      )}
    </div>
  )
}
