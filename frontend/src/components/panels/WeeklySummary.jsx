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
