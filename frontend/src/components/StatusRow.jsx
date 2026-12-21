import React from 'react'

// 4 status tiles — the judge's at-a-glance system state.
export default function StatusRow({ pendingCount, sentCount, repliesCount, blockedCount }) {
  const tiles = [
    { label: 'Pending approval', value: pendingCount, bg: '#fffbeb', color: '#b45309' },
    { label: 'Sent', value: sentCount, bg: '#f0fdf4', color: '#047857' },
    { label: 'Replies', value: repliesCount, bg: '#f0f9ff', color: '#1d4ed8' },
    { label: 'Blocked', value: blockedCount, bg: '#fef2f2', color: '#b91c1c' },
  ]
  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr 1fr', gap: 8, marginBottom: 24 }}>
      {tiles.map((t) => (
        <div
          key={t.label}
          style={{ background: t.bg, border: '1px solid #e5e7eb', borderRadius: 8, padding: '12px 8px', textAlign: 'center' }}
        >
          <div style={{ fontSize: 28, fontWeight: 700, color: t.color, lineHeight: 1.2 }}>{t.value}</div>
          <div style={{ fontSize: 12, color: '#666', fontWeight: 600, marginTop: 2 }}>{t.label}</div>
        </div>
      ))}
    </div>
  )
}
