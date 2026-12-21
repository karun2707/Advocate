import React from 'react'

// 4.5 BlockedLog — the security demo showpiece.
// RENDER RULE: only blocked_reason, subject, from_address and the
// "Content withheld" statement. The body was never stored (Phase 3
// block_message) and must never be rendered — no <details>, no toggle.
function BlockedCard({ m }) {
  const injection = m.blocked_reason === 'ai:injection-risk' || m.blocked_reason === 'local:injection-risk'
  const color = injection ? '#7c3aed' : '#dc2626'
  const tint = injection ? '#faf5ff' : '#fef2f2'
  return (
    <div
      style={{
        background: tint,
        border: '1px solid #e5e7eb',
        borderLeft: `4px solid ${color}`,
        borderRadius: 8,
        padding: 16,
        marginBottom: 12,
      }}
    >
      <span
        style={{
          background: color,
          color: '#fff',
          borderRadius: 4,
          padding: '3px 10px',
          fontSize: 11,
          fontWeight: 700,
          textTransform: 'uppercase',
          letterSpacing: '0.05em',
        }}
      >
        {injection ? 'Prompt Injection Attempt' : 'Phishing Detected'}
      </span>
      <p style={{ margin: '10px 0 4px', fontSize: 14 }}>
        <strong>Subject:</strong> {m.subject}
      </p>
      <p style={{ margin: '0 0 10px', fontSize: 13, color: '#666' }}>
        <strong style={{ color: '#111' }}>From:</strong> {m.from_address}
      </p>
      <hr style={{ border: 'none', borderTop: '1px solid #e5e7eb', margin: '0 0 10px' }} />
      <p style={{ margin: 0, fontSize: 14, fontWeight: 600, color: '#111' }}>
        🔒 Content withheld — agent never saw this.
      </p>
      <p style={{ margin: '4px 0 0', fontSize: 13, color: '#666' }}>
        Blocked by Agentboxd security layer.
      </p>
    </div>
  )
}

export default function BlockedLog({ blockedMessages }) {
  return (
    <section style={{ background: '#fef2f2', border: '1px solid #e5e7eb', borderRadius: 8, padding: 16, marginBottom: 24 }}>
      <h2 style={{ fontSize: 16, fontWeight: 600, margin: '0 0 12px' }}>
        🚫 Blocked ({blockedMessages.length})
      </h2>
      {blockedMessages.length === 0 ? (
        <p style={{ color: '#666', fontSize: 14, margin: 0 }}>
          No blocked messages. Security layer active.
        </p>
      ) : (
        blockedMessages.map((m) => <BlockedCard key={m.id} m={m} />)
      )}
    </section>
  )
}
