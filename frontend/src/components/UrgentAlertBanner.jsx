import React from 'react'

// 4.6 UrgentAlertBanner — the most safety-critical UI element.
// Rendered in document flow at the top (pushes content down — checklist
// requires the caregiver can never miss it). Acknowledgment is local UI
// state: the message persists in the inbox after the banner is dismissed.
export default function UrgentAlertBanner({ urgentMessages, acknowledgedIds, onAcknowledge }) {
  const visible = urgentMessages.filter((m) => !acknowledgedIds.has(m.id))
  if (visible.length === 0) return null

  const latest = visible[0]  // urgentMessages are sorted newest-first
  const others = visible.length - 1

  return (
    <div
      style={{
        background: '#fef2f2',
        borderBottom: '4px solid #dc2626',
        padding: 16,
        marginBottom: 24,
        borderRadius: 8,
      }}
    >
      <p style={{ margin: '0 0 8px', fontSize: 16, fontWeight: 700, color: '#b91c1c' }}>
        ⚠️ URGENT MEDICAL ALERT
      </p>
      <div style={{ background: '#fff', border: '2px solid #dc2626', borderRadius: 6, padding: 10, marginBottom: 10 }}>
        <p style={{ margin: 0, fontSize: 14, lineHeight: 1.6, color: '#b91c1c', fontWeight: 600 }}>
          ⚠️ This may require immediate medical attention. Contact the patient's doctor or call 911 now.
        </p>
      </div>
      <p style={{ margin: '0 0 8px', fontSize: 13, color: '#666' }}>
        <strong style={{ color: '#111' }}>From:</strong> {latest.from_address} | <strong style={{ color: '#111' }}>Subject:</strong> {latest.subject}
      </p>
      {latest.raw_body && (
        <details style={{ marginBottom: 10 }}>
          <summary style={{ cursor: 'pointer', fontSize: 13, color: '#666' }}>▶ Show original message content</summary>
          <pre
            style={{
              whiteSpace: 'pre-wrap',
              fontFamily: 'ui-monospace, monospace',
              fontSize: 13,
              background: '#fff',
              border: '2px dashed #dc2626',
              borderRadius: 6,
              padding: 10,
              marginTop: 8,
            }}
          >
            {latest.raw_body}
          </pre>
          <p style={{ margin: '6px 0 0', fontSize: 12, color: '#666', fontStyle: 'italic' }}>
            Exact excerpt — not translated by AI
          </p>
        </details>
      )}
      <button
        onClick={() => onAcknowledge(latest.id)}
        style={{
          background: '#10b981',
          color: '#fff',
          border: 'none',
          borderRadius: 8,
          padding: '10px 16px',
          fontSize: 14,
          fontWeight: 600,
          width: '100%',
          cursor: 'pointer',
        }}
      >
        ✓ I have seen this — Acknowledge
      </button>
      {others > 0 && (
        <p style={{ margin: '8px 0 0', fontSize: 13, color: '#b91c1c' }}>
          + {others} other urgent message{others > 1 ? 's' : ''} — see the Replies section below.
        </p>
      )}
    </div>
  )
}
