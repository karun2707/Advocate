import React, { useCallback, useEffect, useState } from 'react'
import { api } from './api.js'
import Sidebar from './components/Sidebar.jsx'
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

const VIEW_META = {
  today: {
    title: 'Today',
    subtitle:
      'Advocate drafts the emails, tracks the replies, and turns insurance jargon into plain English. Nothing sends until you approve it.',
  },
  approvals: {
    title: 'Approvals',
    subtitle:
      'Review every draft before it sends. Automated checks are a helper, not a guarantee — you are the final reviewer.',
  },
  inbox: {
    title: 'Inbox',
    subtitle:
      'Replies are summarized, never diagnosed. Urgent clinical language stays verbatim, and hostile mail is stopped before the agent reads it.',
  },
  care: {
    title: 'Care',
    subtitle: 'Saved once, used in every draft. Tasks, care profile, and appeal letters.',
  },
  records: {
    title: 'Records',
    subtitle: 'A sealed record of everything Advocate did. Any edit is visible in the chain.',
  },
}

const byNewest = (a, b) => (b.created_at || '').localeCompare(a.created_at || '')

function viewFromHash() {
  const name = window.location.hash.replace('#', '')
  return VIEW_META[name] ? name : 'today'
}

export default function App() {
  const [view, setView] = useState(viewFromHash)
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
  const [initialLoaded, setInitialLoaded] = useState(false)
  const [loadError, setLoadError] = useState(null)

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
      setLoadError(null)
      setInitialLoaded(true)
    } catch (e) {
      console.log('refresh failed (keeping last known state)', e)
      setLoadError('Could not reach the Advocate backend. Check the connection and try again.')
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

  // Views have plain links: /#approvals, /#inbox, /#care, /#records.
  useEffect(() => {
    const onHash = () => {
      setView(viewFromHash())
      setSearch('')
      setReplyFilter('all')
    }
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  // Browser tab title shows urgent and pending counts at a glance.
  const urgentOpen = messages.filter(
    (m) => m.status === 'urgent' && !acknowledgedIds.has(m.id)
  ).length
  const pendingTotal = drafts.filter((d) => d.status === 'pending_approval').length
  useEffect(() => {
    if (urgentOpen > 0) {
      document.title = `${urgentOpen} urgent — Advocate`
    } else if (pendingTotal > 0) {
      document.title = `${pendingTotal} to approve — Advocate`
    } else {
      document.title = 'Advocate — Healthcare admin for caregivers'
    }
  }, [urgentOpen, pendingTotal])

  function changeView(next) {
    setView(next)
    if (window.location.hash !== `#${next}`) {
      window.history.replaceState(null, '', `#${next}`)
    }
    setSearch('')
    setReplyFilter('all')
  }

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
      notify('Demo scenario loaded')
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

  function downloadText(filename, text, mime) {
    const blob = new Blob([text], { type: mime })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
  }

  async function handleExport() {
    try {
      const text = await api.getExport()
      downloadText('advocate-care-log.txt', text, 'text/plain;charset=utf-8')
      notify('Care log downloaded')
    } catch (e) {
      notify('Could not download the care log', 'error')
    }
  }

  async function handleAuditExport() {
    try {
      const data = await api.getAuditExport()
      downloadText('advocate-audit-log.json', JSON.stringify(data, null, 2), 'application/json;charset=utf-8')
      notify('Audit log downloaded')
    } catch (e) {
      notify('Could not download the audit log', 'error')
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
  const attentionCount = messages.filter(
    (m) => m.status === 'urgent' || m.status === 'needs_human'
  ).length
  const openTasks = tasks.filter((t) => !t.done).length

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

  const meta = VIEW_META[view] || VIEW_META.today
  const navCounts = {
    approvals: allPending.length,
    inbox: attentionCount,
    care: openTasks,
  }

  return (
    <div className="shell">
      <a className="skip-link" href="#main">Skip to main content</a>

      <Sidebar
        view={view}
        onView={changeView}
        counts={navCounts}
        urgentOpen={urgentOpen}
        inboxAddress={config.inbox_address || DEFAULT_INBOX_ADDRESS}
        demoMode={config.demo_mode}
        demoTools={config.demo_tools}
        paused={paused}
        pausing={pausing}
        demoBusy={demoBusy}
        onPause={handlePause}
        onSeed={handleSeed}
        onReset={handleReset}
        onExport={handleExport}
      />

      <main id="main" className="main" aria-busy={!initialLoaded}>
        {!initialLoaded ? (
          loadError ? (
            <div className="loading-state loading-error" role="alert">
              <h2>Could not load the dashboard</h2>
              <p>Check that the backend is running, then try again.</p>
              <button type="button" className="btn btn-primary" onClick={() => refresh()}>
                Try again
              </button>
            </div>
          ) : (
            <div className="loading-state" role="status" aria-live="polite">
              <span className="spinner" aria-hidden="true" />
              <div>
                <p className="loading-title">Loading your care dashboard…</p>
                <p className="loading-sub">Fetching drafts, replies, and your care record.</p>
              </div>
            </div>
          )
        ) : (
          <>
            {initialLoaded && loadError && (
              <div className="connection-banner" role="alert">
                <span>
                  <strong>Connection problem.</strong> {loadError} Showing the last known data.
                </span>
                <button type="button" className="btn btn-ghost btn-sm" onClick={() => refresh()}>
                  Retry now
                </button>
              </div>
            )}

            {paused && (
              <div className="notice-bar" role="status">
                <strong>Paused.</strong> No emails will be sent. Use Reset in demo mode or
                restart the app to reactivate.
              </div>
            )}
            {pauseError && <p className="form-error" role="alert">{pauseError}</p>}
            {demoError && <p className="form-error" role="alert">{demoError}</p>}

            <UrgentAlertBanner
              urgentMessages={urgentMessages}
              acknowledgedIds={acknowledgedIds}
              onAcknowledge={acknowledge}
            />

            <header className="page-head">
              <h1>{meta.title}</h1>
              <p>{meta.subtitle}</p>
              {view === 'today' && (
                <div className="page-steps">
                  <span><b>01</b>Draft</span>
                  <span><b>02</b>You approve</span>
                  <span><b>03</b>Replies in plain English</span>
                  <span><b>04</b>Hostile mail blocked before the agent reads it</span>
                </div>
              )}
            </header>

            {view === 'today' && (
              <>
                <StatusRow
                  pendingCount={allPending.length}
                  sentCount={allSent.length}
                  repliesCount={allReplies.length}
                  blockedCount={allBlocked.length}
                />
                <WeeklySummary summary={summary} onPrint={() => window.print()} />
                {messages.length === 0 && drafts.length === 0 && (
                  <div className="section">
                    <h2>Start here</h2>
                    <p className="section-empty">
                      No drafts or replies yet. Go to Approvals to describe what you need, or
                      load the demo scenario from the sidebar.
                    </p>
                  </div>
                )}
              </>
            )}

            {view === 'approvals' && (
              <>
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
              </>
            )}

            {view === 'inbox' && (
              <>
                <SearchFilterBar
                  search={search}
                  onSearch={setSearch}
                  filter={replyFilter}
                  onFilter={setReplyFilter}
                />
                <InboxView messages={filteredInbox} />
                <BlockedLog blockedMessages={blockedMessages} />
              </>
            )}

            {view === 'care' && (
              <>
                <TasksPanel tasks={tasks} onAction={refresh} notify={notify} paused={paused} />
                <CareProfilePanel
                  profile={profile}
                  contacts={contacts}
                  onAction={refresh}
                  notify={notify}
                  paused={paused}
                />
                <AppealPanel onAction={refresh} notify={notify} paused={paused} />
              </>
            )}

            {view === 'records' && (
              <>
                <ActivityTimeline
                  events={filteredEvents}
                  verification={verification}
                  onExport={handleAuditExport}
                />
                <Glossary />
              </>
            )}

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
          </>
        )}
      </main>

      <ToastHost toasts={toasts} />
    </div>
  )
}
