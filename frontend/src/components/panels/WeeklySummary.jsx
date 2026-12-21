import React from 'react'

// "At a glance" digest for the caregiver, plus a print-friendly summary.
export default function WeeklySummary({ summary, onPrint }) {
  if (!summary) return null
  const c = summary.counts || {}
  const stats = [
    ['Pending', c.pending],
    ['Open tasks', c.open_tasks],
    ['Urgent', c.urgent],
    ['Blocked', c.blocked],
  ]
  const highlights = summary.highlights || []
  const timeBack = summary.time_back
  const hasDidBlock = highlights.length > 0 || (timeBack && timeBack.minutes > 0)
  return (
    <section className="section sc-summary">
      <div className="summary-head">
        <div>
          <h2>This week at a glance</h2>
          <p className="summary-headline">{summary.headline}</p>
        </div>
        <button type="button" className="btn btn-ghost btn-sm no-print" onClick={onPrint}>
          Print summary
        </button>
      </div>
      <div className="summary-stats">
        {stats.map(([label, value]) => (
          <div key={label} className="summary-stat">
            <span className="summary-stat-value">{value ?? 0}</span>
            <span className="summary-stat-label">{label}</span>
          </div>
        ))}
      </div>
      {hasDidBlock && (
        <div className="summary-did">
          {highlights.length > 0 && (
            <div>
              <p className="summary-subtitle">What Advocate did (last 7 days)</p>
              <ul className="did-list">
                {highlights.map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>
          )}
          {timeBack && timeBack.minutes > 0 && (
            <div className="time-back">
              <span className="time-back-value">{timeBack.label}</span>
              <span className="time-back-label">estimated admin time back</span>
              <p className="time-back-note">
                {timeBack.note} {timeBack.basis}
              </p>
            </div>
          )}
        </div>
      )}
      {summary.next_actions?.length > 0 && (
        <div className="summary-actions">
          <p className="summary-subtitle">Next actions</p>
          <ul>
            {summary.next_actions.map((action, i) => (
              <li key={i}>{action}</li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}
