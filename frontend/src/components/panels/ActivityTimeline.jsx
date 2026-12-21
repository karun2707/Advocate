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

// Hash-chained audit trail: every draft, edit, approval, reply, alert, task,
// and block. Each event carries the previous event's hash, so edits are visible.
export default function ActivityTimeline({ events, verification, onExport }) {
  const sorted = [...(events || [])].sort((a, b) =>
    (b.created_at || '').localeCompare(a.created_at || '')
  )
  return (
    <section className="section">
      <div className="timeline-head">
        <h2>
          Activity timeline <span className="count">{sorted.length}</span>
          {verification && (
            <span
              className={`badge ${verification.valid ? 'badge-green' : 'badge-red'}`}
              title="Each event is sealed with a SHA-256 hash of the previous event"
            >
              {verification.valid ? 'Chain verified' : 'Chain broken'}
            </span>
          )}
        </h2>
        {onExport && (
          <button
            type="button"
            className="btn btn-ghost btn-sm no-print"
            onClick={onExport}
            title="Download the structured audit record (JSON) with the current chain check"
          >
            Download audit log
          </button>
        )}
      </div>
      <p className="section-note">
        An auditable record of everything Advocate did — sealed in a hash chain so edits are visible.
      </p>
      {sorted.length === 0 ? (
        <p className="section-empty">No activity yet.</p>
      ) : (
        <ol className="timeline">
          {sorted.slice(0, 60).map((ev) => (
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
