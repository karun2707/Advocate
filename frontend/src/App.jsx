import React, { useCallback, useEffect, useState } from 'react'
import { api } from './api.js'
import StatusRow from './components/StatusRow.jsx'
import GoalInput from './components/GoalInput.jsx'
import DraftApproval from './components/DraftApproval.jsx'
import InboxView from './components/InboxView.jsx'
import BlockedLog from './components/BlockedLog.jsx'
import UrgentAlertBanner from './components/UrgentAlertBanner.jsx'
import ActivityTimeline from './components/ActivityTimeline.jsx'
import Glossary from './components/Glossary.jsx'

const DEFAULT_INBOX_ADDRESS = 'advocate-dad@homingbox.net'

const byNewest = (a, b) => (b.created_at || '').localeCompare(a.created_at || '')

export default function App() {
  const [drafts, setDrafts] = useState([])
  const [messages, setMessages] = useState([])
  const [events, setEvents] = useState([])
  const [config, setConfig] = useState({
    inbox_address: DEFAULT_INBOX_ADDRESS,
    demo_mode: false,
    demo_tools: false,
  })
  const [paused, setPaused] = useState(false)
  const [pausing, setPausing] = useState(false)
  const [pauseError, setPauseError] = useState(null)
  const [demoBusy, setDemoBusy] = useState(false)
  const [demoError, setDemoError] = useState(null)
  const [exportMsg, setExportMsg] = useState(null)
  const [acknowledgedIds, setAcknowledgedIds] = useState(() => new Set())
  const [lastRefreshedAt, setLastRefreshedAt] = useState(null)

  const refresh = useCallback(async () => {
    try {
      const [d, m, a] = await Promise.all([
        api.getDrafts(),
        api.getInbox(),
        api.getActivity(),
      ])
      setDrafts(d.drafts)
      setMessages(m.messages)
      setEvents(a.events || [])
      setLastRefreshedAt(Date.now())
    } catch (e) {
      console.log('refresh failed (keeping last known state)', e)
    }
  }, [])

  useEffect(() => {
    refresh()
    if (paused) return
    const t = setInterval(refresh, 5000)
    return () => clearInterval(t)
  }, [refresh, paused])

  useEffect(() => {
    api.getConfig()
      .then((c) => setConfig((prev) => ({ ...prev, ...c })))
      .catch(() => {})
  }, [])

  async function handlePause() {
    setPausing(true)
    setPauseError(null)
    try {
      await api.pauseAdvocate()
      setPaused(true)
      await refresh()
    } catch (e) {
      setPauseError('Could not pause Advocate. Try again or use the Agentboxd dashboard.')
    } finally {
      setPausing(false)
    }
  }

  async function handleSeed() {
    if (demoBusy) return
    setDemoBusy(true)
    setDemoError(null)
    try {
      await api.seedDemo()
      setPaused(false)
      setAcknowledgedIds(new Set())
      await refresh()
    } catch (e) {
      setDemoError('Could not load the demo scenario. Demo tools may be disabled.')
    } finally {
      setDemoBusy(false)
    }
  }

  async function handleReset() {
    if (demoBusy) return
    setDemoBusy(true)
    setDemoError(null)
    try {
      await api.resetDemo()
      setPaused(false)
      setAcknowledgedIds(new Set())
      await refresh()
    } catch (e) {
      setDemoError('Could not reset the demo. Demo tools may be disabled.')
    } finally {
      setDemoBusy(false)
    }
  }

  async function handleExport() {
    try {
      const text = await api.getExport()
      const blob = new Blob([text], { type: 'text/plain;charset=utf-8' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'advocate-care-log.txt'
      document.body.appendChild(a)
      a.click()
      a.remove()
      URL.revokeObjectURL(url)
      setExportMsg('Care log downloaded')
      setTimeout(() => setExportMsg(null), 2500)
    } catch (e) {
      setExportMsg('Could not download the care log')
      setTimeout(() => setExportMsg(null), 3000)
    }
  }

  const acknowledge = (id) =>
    setAcknowledgedIds((prev) => new Set(prev).add(id))

  const pendingDrafts = drafts.filter((d) => d.status === 'pending_approval')
  const sentDrafts = drafts.filter((d) => d.status === 'sent')
  const urgentMessages = messages.filter((m) => m.status === 'urgent').sort(byNewest)
  const blockedMessages = messages.filter((m) => m.status === 'blocked').sort(byNewest)
  const replies = messages
    .filter((m) => m.status === 'sent' || m.status === 'needs_human')
    .sort(byNewest)
  const inboxItems = [...urgentMessages, ...replies].sort(byNewest)

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <img className="brand-mark" src="/favicon-192.png" alt="Advocate logo" />
          <div>
            <h1>Advocate</h1>
            <p className="brand-tagline">Caregiver healthcare admin</p>
            <span className="inbox-chip">
              <span className="dot" />
              {config.inbox_address || DEFAULT_INBOX_ADDRESS}
            </span>
            {config.demo_mode && (
              <span className="badge badge-amber" style={{ marginLeft: 6 }}>Demo mode</span>
            )}
          </div>
        </div>
        <div className="top-actions">
          <button className="btn btn-ghost" onClick={handleExport} title="Download a plain-text care log">
            {exportMsg || 'Download care log'}
          </button>
          <button
            className="btn btn-danger"
            onClick={handlePause}
            disabled={pausing || paused}
            title="Pause Advocate — stops every send immediately"
          >
            {paused ? 'Paused' : pausing ? 'Pausing…' : 'Pause Advocate'}
          </button>
        </div>
      </header>

      {paused && (
        <div className="demo-bar">
          <span><strong>Paused.</strong> No emails will be sent. Use “Reset” in demo mode or restart the app to reactivate.</span>
        </div>
      )}
      {pauseError && <p className="form-error">{pauseError}</p>}

      <section className="hero">
        <h2>Healthcare paperwork, handled.</h2>
        <p>
          Advocate drafts the emails, tracks the replies, and turns insurance jargon into
          plain English. Nothing sends until you approve it.
        </p>
        <div className="hero-steps">
          <span className="hero-step"><b>01</b> Draft</span>
          <span className="hero-step"><b>02</b> You approve</span>
          <span className="hero-step"><b>03</b> Replies in plain English</span>
          <span className="hero-step"><b>04</b> Hostile mail blocked before the agent reads it</span>
        </div>
      </section>

      {config.demo_tools && (
        <div className="demo-bar">
          <span>
            <strong>{config.demo_mode ? 'Demo mode' : 'Demo tools'}.</strong>{' '}
            Load a complete caregiving scenario to try every section — pending drafts,
            replies, urgent alert, and blocked phishing mail.
          </span>
          <div className="demo-actions">
            <button className="btn btn-primary btn-sm" onClick={handleSeed} disabled={demoBusy}>
              {demoBusy ? 'Working…' : 'Load demo scenario'}
            </button>
            <button className="btn btn-ghost btn-sm" onClick={handleReset} disabled={demoBusy}>
              Reset
            </button>
          </div>
        </div>
      )}
      {demoError && <p className="form-error">{demoError}</p>}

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

      <section className="section">
        <h2>Sent <span className="count">{sentDrafts.length}</span></h2>
        {sentDrafts.length === 0 ? (
          <p className="section-empty">Nothing sent yet.</p>
        ) : (
          sentDrafts.map((d) => (
            <div key={d.id} className="item-card">
              <p className="meta-line"><strong>{d.subject}</strong> → {d.to}</p>
              <p className="meta-line">{d.summary}</p>
            </div>
          ))
        )}
      </section>

      <InboxView messages={inboxItems} />

      <BlockedLog blockedMessages={blockedMessages} />

      <ActivityTimeline events={events} />

      <Glossary />

      <footer className="footer">
        <div>
          {lastRefreshedAt
            ? `Last updated ${new Date(lastRefreshedAt).toLocaleTimeString()}`
            : 'Loading…'}
          {' · '}Auto-refreshes every 5 seconds
        </div>
        <div className="disclaimer">
          Advocate handles administrative paperwork only. It does not give medical advice.
          In an emergency, call 911.
        </div>
      </footer>
    </div>
  )
}
