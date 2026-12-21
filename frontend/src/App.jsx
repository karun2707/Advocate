import React, { useCallback, useEffect, useState } from 'react'
import { api } from './api.js'
import StatusRow from './components/StatusRow.jsx'
import GoalInput from './components/GoalInput.jsx'
import DraftApproval from './components/DraftApproval.jsx'
import SentList from './components/SentList.jsx'
import InboxView from './components/InboxView.jsx'
import BlockedLog from './components/BlockedLog.jsx'
import UrgentAlertBanner from './components/UrgentAlertBanner.jsx'
import SearchFilterBar from './components/ui/SearchFilterBar.jsx'
import ToastHost from './components/ui/ToastHost.jsx'
import CareProfilePanel from './components/panels/CareProfilePanel.jsx'
import TasksPanel from './components/panels/TasksPanel.jsx'
import AppealPanel from './components/panels/AppealPanel.jsx'
import WeeklySummary from './components/panels/WeeklySummary.jsx'
import ActivityTimeline from './components/panels/ActivityTimeline.jsx'
import Glossary from './components/panels/Glossary.jsx'

const DEFAULT_INBOX_ADDRESS = 'advocate-dad@homingbox.net'

const byNewest = (a, b) => (b.created_at || '').localeCompare(a.created_at || '')

export default function App() {
  const [drafts, setDrafts] = useState([])
  const [messages, setMessages] = useState([])
  const [events, setEvents] = useState([])
  const [verification, setVerification] = useState(null)
  const [tasks, setTasks] = useState([])
  const [profile, setProfile] = useState(null)
  const [contacts, setContacts] = useState([])
  const [summary, setSummary] = useState(null)
  const [templates, setTemplates] = useState([])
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
  const [toasts, setToasts] = useState([])
  const [acknowledgedIds, setAcknowledgedIds] = useState(() => new Set())
  const [lastRefreshedAt, setLastRefreshedAt] = useState(null)
  const [search, setSearch] = useState('')
  const [replyFilter, setReplyFilter] = useState('all')

  const notify = useCallback((message, kind = 'success') => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`
    setToasts((prev) => [...prev.slice(-2), { id, message, kind }])
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id))
    }, 3200)
  }, [])

  const refresh = useCallback(async () => {
    try {
      const [d, m, a, v, t, p, c, s] = await Promise.all([
        api.getDrafts(),
        api.getInbox(),
        api.getActivity(),
        api.verifyActivity(),
        api.getTasks(),
        api.getProfile(),
        api.getContacts(),
        api.getSummary(),
      ])
      setDrafts(d.drafts)
      setMessages(m.messages)
      setEvents(a.events || [])
      setVerification(v)
      setTasks(t.tasks || [])
      setProfile(p)
      setContacts(c.contacts || [])
      setSummary(s)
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
    api.getTemplates()
      .then((t) => setTemplates(t.templates || []))
      .catch(() => {})
  }, [])

  // Browser tab title shows urgent and pending counts at a glance.
  const urgentOpen = messages.filter(
    (m) => m.status === 'urgent' && !acknowledgedIds.has(m.id)
  ).length
  const pendingTotal = drafts.filter((d) => d.status === 'pending_approval').length
  useEffect(() => {
    if (urgentOpen > 0) {
      document.title = `⚠️ ${urgentOpen} urgent — Advocate`
    } else if (pendingTotal > 0) {
      document.title = `${pendingTotal} to approve — Advocate`
    } else {
      document.title = 'Advocate — Healthcare admin for caregivers'
    }
  }, [urgentOpen, pendingTotal])

  async function handlePause() {
    setPausing(true)
    setPauseError(null)
    try {
      await api.pauseAdvocate()
      setPaused(true)
      notify('Advocate is paused. No emails will send.', 'warning')
      await refresh()
    } catch (e) {
      setPauseError('Could not pause Advocate. Try again or use the Agentboxd dashboard.')
      notify('Pause failed — check the Agentboxd dashboard', 'error')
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
      setSearch('')
      setReplyFilter('all')
      notify('Demo scenario loaded — every section is filled')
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
      setSearch('')
      setReplyFilter('all')
      notify('Demo reset — all state cleared')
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
      notify('Care log downloaded')
    } catch (e) {
      notify('Could not download the care log', 'error')
    }
  }

  const acknowledge = (id) =>
    setAcknowledgedIds((prev) => new Set(prev).add(id))

  // Totals for the status tiles (always show full state, not search results).
  const allPending = drafts.filter((d) => d.status === 'pending_approval')
  const allSent = drafts.filter((d) => d.status === 'sent')
  const allReplies = messages.filter((m) => m.status === 'sent' || m.status === 'needs_human')
  const allBlocked = messages.filter((m) => m.status === 'blocked')
  const urgentMessages = messages.filter((m) => m.status === 'urgent').sort(byNewest)
  const inboxItems = [...urgentMessages, ...allReplies].sort(byNewest)

  // Search + reply filter.
  const q = search.trim().toLowerCase()
  const matches = (...fields) =>
    !q || fields.some((f) => String(f || '').toLowerCase().includes(q))

  const pendingDrafts = allPending.filter((d) => matches(d.subject, d.summary, d.to, d.kind))
  const sentDrafts = allSent.filter((d) => matches(d.subject, d.summary, d.to, d.kind))
  const filteredInbox = inboxItems.filter((m) => {
    if (!matches(m.subject, m.from_address, m.plain_summary, m.next_step)) return false
    if (replyFilter === 'all') return true
    if (replyFilter === 'urgent') return m.status === 'urgent'
    if (replyFilter === 'review') return m.status === 'needs_human'
    if (replyFilter === 'action') return m.action_needed === true || m.status === 'urgent'
    if (replyFilter === 'processed') return m.status === 'sent' && !m.action_needed
    return true
  })
  const blockedMessages = allBlocked.filter((m) => matches(m.subject, m.from_address, m.blocked_reason))
  const filteredEvents = events.filter((ev) => matches(ev.title, ev.detail, ev.kind))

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
            Download care log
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
            replies, urgent alert, to-do list, care profile, and blocked phishing mail.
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
        pendingCount={allPending.length}
        sentCount={allSent.length}
        repliesCount={allReplies.length}
        blockedCount={allBlocked.length}
      />

      <WeeklySummary summary={summary} onPrint={() => window.print()} />

      <SearchFilterBar
        search={search}
        onSearch={setSearch}
        filter={replyFilter}
        onFilter={setReplyFilter}
      />

      <GoalInput onSubmitted={refresh} paused={paused} templates={templates} notify={notify} />

      <DraftApproval pendingDrafts={pendingDrafts} onAction={refresh} paused={paused} notify={notify} />

      <SentList
        sentDrafts={sentDrafts}
        messages={messages}
        allDrafts={drafts}
        onAction={refresh}
        notify={notify}
        paused={paused}
      />

      <TasksPanel tasks={tasks} onAction={refresh} notify={notify} paused={paused} />

      <InboxView messages={filteredInbox} />

      <BlockedLog blockedMessages={blockedMessages} />

      <AppealPanel onAction={refresh} notify={notify} paused={paused} />

      <CareProfilePanel
        profile={profile}
        contacts={contacts}
        onAction={refresh}
        notify={notify}
        paused={paused}
      />

      <ActivityTimeline events={filteredEvents} verification={verification} />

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

      <ToastHost toasts={toasts} />
    </div>
  )
}
