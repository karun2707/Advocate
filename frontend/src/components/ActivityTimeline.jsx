import React from 'react'

function formatTime(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return ''
  const today = new Date()
  const sameDay =
    d.getFullYear() === today.getFullYear() &&
    d.getMonth() === today.getMonth() &&
    d.getDate() === today.getDate()
  return sameDay
    ? d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    : d.toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })
}

// Append-only audit trail: every draft, approval, reply, alert, and block.
export default function ActivityTimeline({ events }) {
  const sorted = [...(events || [])].sort((a, b) =>
    (b.created_at || '').localeCompare(a.created_at || '')
  )
  return (
    <section className="section">
      <h2>Activity timeline <span className="count">{sorted.length}</span></h2>
      <p className="section-note">
        An auditable record of everything Advocate did — and everything it refused to do.
      </p>
      {sorted.length === 0 ? (
        <p className="section-empty">No activity yet.</p>
      ) : (
        <ol className="timeline">
          {sorted.slice(0, 40).map((ev) => (
            <li key={ev.id} className="timeline-item">
              <span className={`timeline-dot ${ev.kind || ''}`} />
              <div className="timeline-body">
                <p className="timeline-title">{ev.title}</p>
                {ev.detail && <p className="timeline-detail">{ev.detail}</p>}
              </div>
              <span className="timeline-time">{formatTime(ev.created_at)}</span>
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}
