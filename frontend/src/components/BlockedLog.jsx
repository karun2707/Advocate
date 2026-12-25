import React from 'react'
import Icon from './ui/Icon.jsx'

// The security demo showpiece.
// RENDER RULE: only blocked_reason, subject, from_address and the
// "Content withheld" statement. The body was never stored and must never be
// rendered — no toggle, no details.
function BlockedCard({ m }) {
  const injection =
    m.blocked_reason === 'ai:injection-risk' ||
    m.blocked_reason === 'local:injection-risk'
  const reasonLabel = injection ? 'Prompt injection attempt' : 'Phishing detected'
  const badgeClass = injection ? 'badge-purple' : 'badge-red'
  const cardClass = injection ? 'item-card blocked-injection' : 'item-card blocked-phishing'
  return (
    <div className={cardClass}>
      <div className="card-head">
        <p className="meta-line"><strong>From:</strong> {m.from_address}</p>
        <span className={`badge ${badgeClass}`}>{reasonLabel}</span>
      </div>
      <p className="meta-line"><strong>Subject:</strong> {m.subject}</p>
      <div className="withheld">
        <span className="withheld-line">
          <Icon name="lock" size={14} />
          Content withheld — the agent never saw this.
        </span>
        <p className="withheld-sub">
          Blocked by the Agentboxd security layer before the agent could read it.
        </p>
      </div>
    </div>
  )
}

export default function BlockedLog({ blockedMessages }) {
  return (
    <section className="section sc-blocked">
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
