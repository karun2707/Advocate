import React, { useCallback, useEffect, useState } from 'react'
import { api } from './api.js'
import StatusRow from './components/StatusRow.jsx'
import GoalInput from './components/GoalInput.jsx'
import DraftApproval from './components/DraftApproval.jsx'
import InboxView from './components/InboxView.jsx'
import BlockedLog from './components/BlockedLog.jsx'
import UrgentAlertBanner from './components/UrgentAlertBanner.jsx'

// Fallback while /api/config loads. The real inbox address comes from the
// backend (Agentboxd returns the actual address; domain may be homingbox.net).
const DEFAULT_INBOX_ADDRESS = 'advocate-dad@homingbox.net'

const byNewest = (a, b) => (b.created_at || '').localeCompare(a.created_at || '')

// Root: owns all state, runs the 5s refresh loop, filters once, passes down.
export default function App() {
  const [drafts, setDrafts] = useState([])
  const [messages, setMessages] = useState([])
  const [paused, setPaused] = useState(false)
  const [pausing, setPausing] = useState(false)
  const [pauseError, setPauseError] = useState(null)
  const [acknowledgedIds, setAcknowledgedIds] = useState(() => new Set())
  const [lastRefreshedAt, setLastRefreshedAt] = useState(null)
  const [inboxAddress, setInboxAddress] = useState(DEFAULT_INBOX_ADDRESS)

  // Stable reference (empty deps) — safe inside setInterval, no stale closure.
  const refresh = useCallback(async () => {
    try {
      const [d, m] = await Promise.all([api.getDrafts(), api.getInbox()])
      setDrafts(d.drafts)
      setMessages(m.messages)
      setLastRefreshedAt(Date.now())
    } catch (e) {
      // Transient poll failure: keep last known good state, no error banner.
      console.log('refresh failed (keeping last known state)', e)
    }
  }, [])

  // Poll every 5s; stop polling once paused (system is idle — nothing new to fetch).
  useEffect(() => {
    refresh()
    if (paused) return
    const t = setInterval(refresh, 5000)
    return () => clearInterval(t)
  }, [refresh, paused])

  // Load the real inbox address once at startup.
  useEffect(() => {
    api.getConfig()
      .then((c) => { if (c.inbox_address) setInboxAddress(c.inbox_address) })
      .catch(() => {})
  }, [])

  async function handlePause() {
    setPausing(true)
    setPauseError(null)
    try {
      await api.pauseAdvocate()
      setPaused(true)   // irreversible in this session — no unpause in the UI
      await refresh()
    } catch (e) {
      setPauseError('Could not pause Advocate. Try again or use the Agentboxd dashboard.')
    } finally {
      setPausing(false)
    }
  }

  const acknowledge = (id) =>
    setAcknowledgedIds((prev) => new Set(prev).add(id))

  // Derived — filtered once at App level, passed down as props.
  const pendingDrafts = drafts.filter((d) => d.status === 'pending_approval')
  const sentDrafts = drafts.filter((d) => d.status === 'sent')
  const urgentMessages = messages.filter((m) => m.status === 'urgent').sort(byNewest)
  const blockedMessages = messages.filter((m) => m.status === 'blocked').sort(byNewest)
  const replies = messages.filter((m) => m.status === 'sent' || m.status === 'needs_human').sort(byNewest)
  // Urgent stays visible in the inbox after banner acknowledgment.
  const inboxItems = [...urgentMessages, ...replies].sort(byNewest)

  return (
    <div style={{ maxWidth: 900, margin: '0 auto', padding: 24, fontFamily: 'system-ui, -apple-system, sans-serif' }}>
      {/* Header */}
      <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 16 }}>
        <div>
          <h1 style={{ fontSize: 28, fontWeight: 700, margin: 0 }}>🩺 Advocate</h1>
          <p style={{ fontSize: 14, color: '#666', margin: '4px 0 0' }}>{inboxAddress}</p>
        </div>
        <button
          onClick={handlePause}
          disabled={pausing || paused}
          style={{
            background: paused ? '#6b7280' : pausing ? '#9ca3af' : '#dc2626',
            color: '#fff',
            border: 'none',
            borderRadius: 8,
            padding: '10px 16px',
            fontSize: 14,
            fontWeight: 600,
            cursor: pausing || paused ? 'not-allowed' : 'pointer',
          }}
        >
          {paused ? '⏸ Paused' : pausing ? 'Pausing…' : '⏸ Pause Advocate'}
        </button>
      </header>

      {paused && (
        <div
          style={{
            background: '#f3f4f6',
            border: '1px solid #9ca3af',
            borderRadius: 8,
            padding: 12,
            marginBottom: 16,
            fontSize: 14,
          }}
        >
          ⏸ Advocate is paused. No emails will be sent. To reactivate, restart the application.
        </div>
      )}
      {pauseError && <p style={{ color: '#dc2626', fontSize: 13, margin: '0 0 16px' }}>{pauseError}</p>}

      {/* Safety interruption — renders above everything else, in flow. */}
      <UrgentAlertBanner
        urgentMessages={urgentMessages}
        acknowledgedIds={acknowledgedIds}
        onAcknowledge={acknowledge}
      />

      <StatusRow
        pendingCount={pendingDrafts.length}
        sentCount={sentDrafts.length}
        repliesCount={replies.length}
        blockedCount={blockedMessages.length}
      />

      <GoalInput onSubmitted={refresh} paused={paused} />

      <DraftApproval pendingDrafts={pendingDrafts} onAction={refresh} paused={paused} />

      <section style={{ background: '#f0fdf4', border: '1px solid #e5e7eb', borderRadius: 8, padding: 16, marginBottom: 24 }}>
        <h2 style={{ fontSize: 16, fontWeight: 600, margin: '0 0 12px' }}>
          ✉️ Sent ({sentDrafts.length})
        </h2>
        {sentDrafts.length === 0 ? (
          <p style={{ color: '#666', fontSize: 14, margin: 0 }}>Nothing sent yet.</p>
        ) : (
          sentDrafts.map((d) => (
            <div key={d.id} style={{ background: '#fff', border: '1px solid #e5e7eb', borderRadius: 8, padding: 12, marginBottom: 12 }}>
              <p style={{ margin: '0 0 4px', fontSize: 14 }}>
                <strong>{d.subject}</strong> → {d.to}
              </p>
              <small style={{ color: '#666' }}>{d.summary}</small>
            </div>
          ))
        )}
      </section>

      <InboxView messages={inboxItems} />

      <BlockedLog blockedMessages={blockedMessages} />

      <footer style={{ fontSize: 12, color: '#9ca3af', textAlign: 'center' }}>
        {lastRefreshedAt
          ? `Last updated ${new Date(lastRefreshedAt).toLocaleTimeString()}`
          : 'Loading…'}
        {' · '}Auto-refreshes every 5 seconds
      </footer>
    </div>
  )
}
