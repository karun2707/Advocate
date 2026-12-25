import React from 'react'

// 4 status tiles — the at-a-glance system state. A colored dot carries the
// meaning; the numbers stay quiet.
export default function StatusRow({ pendingCount, sentCount, repliesCount, blockedCount }) {
  const tiles = [
    { label: 'Pending approval', value: pendingCount, cls: 'stat-pending' },
    { label: 'Sent', value: sentCount, cls: 'stat-sent' },
    { label: 'Replies', value: repliesCount, cls: 'stat-replies' },
    { label: 'Blocked', value: blockedCount, cls: 'stat-blocked' },
  ]
  return (
    <div className="stats-grid">
      {tiles.map((t) => (
        <div key={t.label} className={`stat-card ${t.cls}`}>
          <div className="stat-label">
            <span className="stat-dot" aria-hidden="true" />
            {t.label}
          </div>
          <div className="stat-value">{t.value}</div>
        </div>
      ))}
    </div>
  )
}
