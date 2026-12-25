import React from 'react'
import Icon from './ui/Icon.jsx'

const NAV = [
  { id: 'today', label: 'Today', icon: 'today' },
  { id: 'approvals', label: 'Approvals', icon: 'approvals' },
  { id: 'inbox', label: 'Inbox', icon: 'inbox' },
  { id: 'care', label: 'Care', icon: 'care' },
  { id: 'records', label: 'Records', icon: 'records' },
]

// Left navigation: product identity, the five views, and system state.
// On small screens it becomes a top bar with the same items.
export default function Sidebar({
  view,
  onView,
  counts,
  urgentOpen,
  inboxAddress,
  demoMode,
  demoTools,
  paused,
  pausing,
  demoBusy,
  onPause,
  onSeed,
  onReset,
  onExport,
}) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <img className="brand-mark" src="/favicon-192.png" alt="" />
        <div>
          <div className="brand-name">Advocate</div>
          <div className="brand-sub">Caregiver admin</div>
        </div>
      </div>

      <nav className="nav" aria-label="Sections">
        {NAV.map((item) => {
          const active = view === item.id
          const count = counts[item.id] || 0
          const alert = item.id === 'inbox' && urgentOpen > 0
          return (
            <button
              key={item.id}
              type="button"
              className={`nav-item ${active ? 'active' : ''}`}
              onClick={() => onView(item.id)}
              aria-current={active ? 'page' : undefined}
            >
              <Icon name={item.icon} size={17} />
              <span>{item.label}</span>
              {count > 0 && (
                <span className={`nav-count ${alert ? 'alert' : ''}`}>{count}</span>
              )}
            </button>
          )
        })}
      </nav>

      <div className="side-foot">
        <div className="side-card">
          <div className="status-row">
            <span className={`status-dot ${paused ? 'paused' : ''}`} />
            {paused ? 'Paused — no mail sends' : 'Active — watching the inbox'}
          </div>
          <code className="side-address">{inboxAddress}</code>
          {demoMode && (
            <div className="side-tags">
              <span className="badge badge-amber">Demo mode</span>
            </div>
          )}
        </div>

        <div className="side-actions">
          <button
            type="button"
            className="btn btn-danger btn-sm"
            onClick={onPause}
            disabled={pausing || paused}
            title="Pause Advocate — stops every send immediately"
          >
            <Icon name="pause" size={14} />
            {paused ? 'Paused' : pausing ? 'Pausing…' : 'Pause Advocate'}
          </button>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={onExport}
            title="Download a plain-text care log"
          >
            <Icon name="download" size={14} />
            Care log
          </button>
        </div>

        {demoTools && (
          <div className="side-card side-demo">
            <span className="side-demo-label">Demo tools</span>
            <div className="side-actions">
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={onSeed}
                disabled={demoBusy}
              >
                {demoBusy ? 'Working…' : 'Load demo'}
              </button>
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={onReset}
                disabled={demoBusy}
              >
                Reset
              </button>
            </div>
          </div>
        )}
      </div>
    </aside>
  )
}
