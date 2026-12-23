import React from 'react'

// "At a glance" digest for the caregiver, plus a print-friendly summary.
export default function WeeklySummary({ summary, onPrint }) {
  if (!summary) return null
  const c = summary.counts || {}
  const m = summary.measured
  const highlights = summary.highlights || []
  const timeBack = summary.time_back
  const measuredKeys = m ? Object.keys(m.counts) : []
  const hasMeasured = Boolean(m && measuredKeys.some((k) => m.counts[k] > 0))
  const hasTime = Boolean(timeBack && timeBack.minutes > 0)
  // Counts are real, the minutes are still an estimate. One note, used twice.
  const note =
    "Counts are real events from the last 7 days, from Advocate's audit log. " +
    "The minutes are still an estimate: Advocate has not measured how long " +
    "any one action takes."
  const LABELS = {
    emails_approved: 'Emails approved',
    replies_translated: 'Replies translated',
    threats_blocked: 'Hostile mail blocked',
    appeals_drafted: 'Appeals drafted',
    denials_decoded: 'Denials decoded',
    tasks_added: 'Tasks added',
  }
  const measuredStats =
    m
      ? measuredKeys.map((key) => [LABELS[key] || key.replace(/_/g, ' '), m.counts[key]])
      : []
  const stats = [
    ['Pending', c.pending],
    ['Open tasks', c.open_tasks],
    ['Urgent', c.urgent],
    ['Blocked', c.blocked],
  ]
  const hasDidBlock = highlights.length > 0 || hasMeasured || hasTime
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
        {measuredStats.length > 0 && (
          <div className="summary-stat-divider" aria-hidden="true" />
        )}
        {measuredStats.map(([label, value]) => (
          <div key={label} className="summary-stat summary-stat-measured">
            <span className="summary-stat-value">{value ?? 0}</span>
            <span className="summary-stat-label">{label}</span>
          </div>
        ))}
      </div>
      <p className="summary-count-note">
        {hasMeasured
          ? "Counts are real events from the last 7 days, from Advocate's audit log."
          : "No admin actions recorded in the last 7 days yet."}
      </p>
      {hasDidBlock && (
        <div className="summary-did">
          {highlights.length > 0 && (
            <div>
              <p className="summary-subtitle">
                What Advocate did (last 7 days) · real counts
              </p>
              <ul className="did-list">
                {highlights.map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>
          )}
          {hasTime && (
            <div className="time-back">
              <span className="time-back-value">{timeBack.label}</span>
              <span className="time-back-label">estimated admin time back</span>
              <p className="time-back-note">
                {note} {timeBack.basis}
              </p>
            </div>
          )}
          {!hasMeasured && !hasTime && (
            <div className="time-back">
              <span className="time-back-value">0 actions</span>
              <span className="time-back-label">no admin time to report yet</span>
              <p className="time-back-note">
                {note} Advocate watches the inbox in the background.
              </p>
            </div>
          )}
        </div>
      )}
      {m && m.total_actions > 0 && (
        <p className="summary-measured">
          Measured actions this week: {m.total_actions} · {m.note}
        </p>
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
