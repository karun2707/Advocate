import React from 'react'

// The security demo showpiece.
// RENDER RULE: only blocked_reason, subject, from_address and the
// "Content withheld" statement. The body was never stored and must never be
// rendered — no toggle, no details.
function BlockedCard({ m }) {
  const injection =
    m.blocked_reason === 'ai:injection-risk' ||
    m.blocked_reason === 'local:injection-risk'
  const reasonLabel = injection ? 'Prompt Injection Attempt' : 'Phishing Detected'
  const badgeClass = injection ? 'badge-purple' : 'badge-red'
  const cardClass = injection ? 'item-card blocked-injection' : 'item-card blocked-phishing'
  return (
    <div className={cardClass}>
      <span className={`badge ${badgeClass}`}>{reasonLabel}</span>
      <p className="meta-line" style={{ marginTop: 10 }}>
        <strong>Subject:</strong> {m.subject}
      </p>
      <p className="meta-line"><strong>From:</strong> {m.from_address}</p>
      <hr style={{ border: 'none', borderTop: '1px solid #e2e4e8', margin: '10px 0' }} />
      <p className="withheld-line">🔒 Content withheld — agent never saw this.</p>
      <p className="withheld-sub">
        Blocked by Agentboxd security layer before the agent could read it.
      </p>
    </div>
  )
}

export default function BlockedLog({ blockedMessages }) {
  return (
    <section className="section">
      <h2>Blocked <span className="count">{blockedMessages.length}</span></h2>
      <p className="section-note">
        Hostile mail is stopped before the agent reads a word. The body is never stored.
      </p>
      {blockedMessages.length === 0 ? (
        <p className="section-empty">No blocked messages. Security layer active.</p>
      ) : (
        blockedMessages.map((m) => <BlockedCard key={m.id} m={m} />)
      )}
    </section>
  )
}
