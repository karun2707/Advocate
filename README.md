# Advocate — healthcare admin, handled

**An AI agent with its own real email inbox that handles healthcare paperwork for caregivers. Every email is approved by you. Hostile mail is blocked before the agent reads it.**

[![Tests](https://img.shields.io/badge/tests-25%20passed-brightgreen)](tests/)
[![Backend](https://img.shields.io/badge/backend-FastAPI-0E7C7B?logo=fastapi&logoColor=white)](backend/)
[![Frontend](https://img.shields.io/badge/frontend-React%20%2B%20Vite-2BB3A3?logo=react&logoColor=white)](frontend/)
[![Inbox](https://img.shields.io/badge/inbox-Agentboxd-0E2233)](https://agentboxd.com)
[![Deploy](https://img.shields.io/badge/deploy-Docker%20%7C%20Deployxa-0E2233)](Dockerfile)
[![Hackathon](https://img.shields.io/badge/GenHacks-2026-F6F4EE?labelColor=0E2233)](#)

![Advocate dashboard](docs/assets/screenshots/dashboard-desktop.png)

> **Demo film (60 seconds):** [`advocate-genhacks-60s.mp4`](advocate-genhacks-60s.mp4) · **Submission dossier (PDF):** [`submission/Advocate-GenHacks-2026.pdf`](submission/Advocate-GenHacks-2026.pdf) · **One-pager (PDF):** [`submission/Advocate-One-Pager.pdf`](submission/Advocate-One-Pager.pdf) · **Full dashboard capture:** [`docs/assets/screenshots/dashboard-full.png`](docs/assets/screenshots/dashboard-full.png) · **Devpost copy:** [`submission/devpost-copy.md`](submission/devpost-copy.md)

---

## The problem

- **69%** of insured adults say prior authorizations are burdensome; **34%** call them their single biggest healthcare burden.
- **47%** have had a service, treatment, or medication denied or delayed in the past two years — **57%** among people with a chronic condition.
- Physicians and staff already spend **13 hours per week** on prior authorizations. That work flows downstream to patients and caregivers.
- **82%** of denials are overturned on appeal, but **fewer than 11%** of patients ever appeal. The paperwork wins.

For an adult child managing an aging parent's care remotely, that means hours on hold, tracking denial letters, and decoding insurance jargon at 10 PM — alone. Stats and sources: [`docs/impact-stats.md`](docs/impact-stats.md).

## What Advocate does

The caregiver describes a goal in plain English:

> *"Dad's pharmacy says the metformin refill needs a prior auth from his cardiologist. Can you handle this?"*

Advocate takes it from there:

1. **Drafts** the emails (pharmacy, insurer, doctor's office) in correct administrative language, each with a one-sentence plain-English summary.
2. **Waits for your approval.** Nothing sends on its own. You can **edit** the subject, summary, or body first, or **discard** it.
3. **Sends** approved mail from its own real inbox (`advocate-dad@homingbox.net`) through Agentboxd.
4. **Screens every reply** through Agentboxd's security labels and an in-app security gate before the agent reads a word.
5. **Translates** real replies into plain English with a concrete **next step** — and never a diagnosis.
6. **Suggests a follow-up draft** when a reply needs one. The follow-up also waits for approval.
7. **Escalates clinical urgency verbatim** with a call-doctor-or-911 message. `ai:urgent` short-circuits before translation.

**Translate, never diagnose.**

## Feature tour

| Feature | What it does |
|---|---|
| **Human approval gate** | Pending approval queue with per-card loading and inline errors. A failed send leaves the draft pending — you are never unsure whether an email went out. |
| **Draft editing** | `PATCH /api/drafts/{id}` while pending: fix subject, summary, or body. Every edit is logged. |
| **Suggested follow-ups** | Actionable replies produce a marked "Suggested follow-up" draft. Auto-replies (`ai:auto-reply`) never trigger a draft, so two bots cannot loop. |
| **Next-step guidance** | Every translated reply carries `next_step`, shown as a blue Next step box. |
| **Action Needed badge** | Actionable replies stay visible in the feed with an "Action Needed" badge instead of disappearing into a generic review pile. |
| **Urgent escalation** | Two paths, same result: the LLM marks a reply urgent, or Agentboxd applies `ai:urgent`. Original text is shown verbatim, never summarized. |
| **Security gate + Blocked log** | Injection, phishing, DMARC failures, and held mail are hard-blocked. The body is never extracted, stored, or rendered. Legitimate sensitive mail is held for human review with the original shown. |
| **Activity timeline** | Append-only audit trail of goals, drafts, edits, approvals, discards, replies, alerts, holds, and blocks. |
| **Care-log export** | `GET /api/export` downloads a plain-text record you can share with family or a doctor. Blocked content is excluded. |
| **Plain-English glossary** | 12 insurance terms translated in the dashboard: prior auth, EOB, formulary, appeal, step therapy, and more. |
| **Kill switch** | `Pause Advocate` halts sends immediately (HTTP 423 while paused). |
| **One-click demo scenario** | Demo mode seeds two sent emails, two pending drafts, four replies (processed, action needed, needs review, urgent), two blocked attacks, and a 15-event timeline. |
| **Responsive + accessible** | Mobile layout at 390px, high-contrast brand palette, skip link, focus outlines, screen-reader labels, urgent `role="alert"`, reduced-motion support, semantic buttons, and plain labels. |
| **Goal templates + types** | Five one-click templates (prior auth, refill, appointment, records, appeal) and a request-type selector that guides the draft prompt. |
| **Appeal letter generator** | Enter the service, insurer, and denial reason; Advocate drafts a formal appeal letter into the approval queue. |
| **Denial letter decoder** | Paste a denial letter; get a plain-English summary, insurance terms explained, next steps, and an "appeal likely" flag. |
| **Automatic to-do list** | Action-needed replies create a task from `next_step` automatically. Check tasks off, reopen them, add new ones, or remove them. |
| **Care profile** | Save patient name, plan, doctor, pharmacy, medications, and notes once. Blank goal context uses the saved profile. |
| **Care team contacts** | Save pharmacies, insurers, doctors, and billing offices with role labels; remove them when no longer needed. |
| **Stale-email nudges** | Sent mail shows "Reply received" or "No reply yet". One click drafts a polite follow-up nudge for your approval. |
| **Tamper-evident audit chain** | Every timeline event is sealed with a SHA-256 hash of the previous event. `GET /api/activity/verify` checks the chain; the UI shows "Chain verified". |
| **Weekly summary + print** | "This week at a glance" shows pending items, open tasks, urgent alerts, blocked mail, and next actions. "Print summary" prints a clean care sheet. |
| **Durable state** | An optional JSON snapshot (`STATE_FILE`, default `data/state.json`) keeps drafts, replies, tasks, profile, contacts, and audit events across restarts. |
| **Search + reply filters** | One search box filters drafts, replies, blocked mail, and timeline events. Chips filter replies: All, Needs action, Urgent, Needs review, Processed. |
| **Toasts + live tab title** | Action confirmations appear as toasts. The browser tab shows urgent and pending counts. |
| **Richer health check** | `/health` returns version, uptime, demo mode, and live state counts. |
| **Extended demo scenario** | Demo mode now loads a care profile, four care-team contacts, three tasks (one done), and 15 timeline events in addition to the core case. |
| **Automated tests + CI** | 25 end-to-end API tests cover every endpoint above, the security gate, signature checks, persistence, and the v1.3 additions. GitHub Actions runs the tests and production build on every push and pull request. |
| **Reasoning trace on every draft** | Drafts store how they were shaped: specialist playbook, context source, trigger, guardrails, and the reply basis when a follow-up was suggested. Open "Why this draft looks like this" on any draft. |
| **Automated review checks + risk badge** | Four deterministic checks run on every draft: recipient address, sensitive IDs or secrets, medical advice, and instruction-like text. Every draft and reply shows a `low` / `medium` / `high` review-risk badge. Edits refresh the checks. Checks are a helper, not a guarantee. |
| **Agentboxd labels on replies** | Reply cards show the real Agentboxd security labels (for example `ai:urgent`, `ai:needs-human`) that drove the gate decision. No invented score is used. |
| **Digest: what Advocate did + time back** | The weekly summary lists what Advocate did in the last 7 days from the hash-chained events, plus a rough admin-time-back estimate with its rates printed. It is explicitly labeled as an estimate, not a measured outcome. |
| **Audit log JSON export** | `GET /api/activity/export` and a Download audit log button return `advocate-audit-log.json` with export time, chain verification, and every event. |
| **Loading and error states** | The dashboard shows a loading state instead of a blank screen. If the API is unreachable it explains the problem, offers a Retry button, and keeps the last known data with a visible connection banner. |

### What's new in v1.3

1. **Reasoning trace** — every draft explains itself: specialist playbook, context used, trigger, guardrails, and which checks ran.
2. **Risk badge + automated checks** — a visible `low` / `medium` / `high` badge on drafts and replies, backed by four deterministic checks and real Agentboxd labels.
3. **Digest activity + time back** — "What Advocate did (last 7 days)" highlights and a rough time-back estimate whose basis and rates are printed on screen.
4. **Structured audit export** — download the hash-chained timeline as JSON with the current chain check.
5. **Loading, error, and accessibility pass** — loading state, error state with retry, connection banner, skip link, focus outlines, screen-reader labels, and alert roles.
6. **CI + tests** — a GitHub Actions workflow runs backend tests and the frontend production build; 5 new tests cover the v1.3 features.

Specialist playbooks are prompt profiles inside one agent, not separate autonomous agents. Role-based accounts, voice input, a calendar view, and dark mode are not built yet.

### What's new in v1.2

Advocate now has 16 new capabilities on top of the core approve-and-send loop:

1. **Goal templates** — one-click starting points for common caregiver requests.
2. **Goal types** — a request-type hint that guides the draft prompt.
3. **Appeal letter generator** — drafts a formal appeal for a denied service or medicine.
4. **Denial letter decoder** — turns a denial letter into plain English, terms, and next steps.
5. **Automatic to-do list** — action-needed replies become tasks you can check off.
6. **Care profile** — one saved profile supplies context to every draft.
7. **Care team** — a saved address book of pharmacies, insurers, and clinics.
8. **Stale-email nudges** — a "Draft nudge" button for sent emails with no reply.
9. **Tamper-evident audit chain** — a SHA-256 hash chain over the activity timeline, with a verify endpoint and UI badge.
10. **Weekly summary + print** — an at-a-glance digest and a print-friendly care sheet.
11. **Durable state** — an optional JSON snapshot that survives restarts.
12. **Health details** — version, uptime, and live counts on `/health`.
13. **Search and reply filters** — filter the whole dashboard and narrow the replies feed.
14. **Toasts** — clear feedback after edit, approve, discard, nudge, task, and profile actions.
15. **Live tab title** — urgent and pending counts in the browser tab.
16. **Extended demo seed** — profile, contacts, tasks, and a longer timeline in one click.

### Reply translation in action

![Reply translated to plain English with next step](docs/assets/demo-translate.gif)

### Hostile mail stopped before the agent reads it

![Blocked phishing card — content withheld](docs/assets/demo-blocked.gif)

| Mobile (390px) | Full dashboard |
|---|---|
| <img src="docs/assets/screenshots/dashboard-mobile-top.png" width="260" alt="Advocate on mobile" /> | [Open full capture](docs/assets/screenshots/dashboard-full.png) |

## Architecture

![Architecture](submission/assets/png/architecture.png)

```
Caregiver
   │  goal (plain English)
   ▼
React dashboard ──REST──▶ FastAPI backend
                              │
                              ├─▶ LLM layer (Claude | Gemini | Ollama | demo)
                              │      draft JSON, reply translation, next_step
                              │
                              ├─▶ Pending approval queue ──(human click)──▶ Agentboxd send
                              │
                              ├─▶ Polling / signed webhook ◀── Agentboxd inbox
                              │      │
                              │      ▼
                              │   Security gate (most severe wins)
                              │      1. ai:injection-risk / local:injection-risk / ai:phishing / dmarc-fail / held
                              │         → BLOCK (body never read or stored)
                              │      2. ai:urgent → URGENT (verbatim, no translation)
                              │      3. ai:needs-human / pending / unscreened / unscored / ai off
                              │         → NEEDS_HUMAN (original shown, no auto-processing)
                              │      4. clean + scored → translate → next_step → optional follow-up draft
                              │
                              └─▶ Activity timeline + care-log export
```

Detailed design: [`docs/master-plan.md`](docs/master-plan.md) · system prompt: [`docs/system-prompt.md`](docs/system-prompt.md) · Agentboxd API notes: [`docs/agentboxd-api.md`](docs/agentboxd-api.md).

## Security model

Advocate assumes email is hostile data.

- **Nothing sends without a human click.** The agent can draft; it cannot send.
- **Two independent gates.** Agentboxd labels are checked by the in-app `route_inbound()` gate on both the polling and webhook paths. A message cannot bypass one path to reach the other.
- **No body on block.** `block_message()` deliberately never reads `text`, `html`, `body`, or `extracted_text`. Blocked records store sender, subject, and reason only.
- **Most severe outcome wins.** Blocks beat urgency, urgency beats translation, translation beats nothing.
- **Verbatim urgency.** When urgency is detected, the original excerpt is shown next to the 911 message — the LLM is not allowed to summarize it.
- **Webhook verification.** `POST /webhooks/agentboxd` verifies `X-Mailroom-Timestamp` + `X-Mailroom-Signature` = hex HMAC-SHA256(secret, `"<timestamp>.<raw body>"`), with a 300-second window. Bad signatures get HTTP 401.
- **No diagnosis.** The system prompt forbids medical advice; admin paperwork only.
- **Kill switch.** `POST /api/pause` pauses the Agentboxd inbox and returns 423 on approve attempts.
- **Tamper-evident history.** Activity events are hash-chained; `GET /api/activity/verify` recomputes the chain and reports the first changed event. The care-log export includes the same timeline.
- **Local state file.** Durable state is a local JSON snapshot (`data/`, git-ignored). Keep it on a trusted volume; never commit it.

## Quick start

### 1. Run locally (demo mode — no keys needed)

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
cp .env.example .env                                # defaults to LLM_PROVIDER=demo, blank keys

python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000**. If `frontend/dist` exists, FastAPI serves the dashboard at `/`. Otherwise build it (or use the Vite dev server with the proxy):

```bash
cd frontend
npm install
npm run dev            # http://localhost:5173  (proxies /api and /webhooks to :8000)
# or: npm run build    # writes frontend/dist, served by FastAPI at :8000
```

Click **Load demo scenario** to fill every dashboard section. Type a goal, approve or edit a draft, download the care log, and pause Advocate.

### 2. Run the tests

```bash
python -m pytest -q
```

The 25 tests in [`tests/test_advocate.py`](tests/test_advocate.py) and [`tests/test_features.py`](tests/test_features.py) run the full HTTP API in demo mode with FastAPI's `TestClient`:

- goal → draft → **edit** → approve → double-approve rejection → discard
- security gate: AI and local injection, phishing, DMARC failure, withheld mail, needs-human, unscreened, pending, AI-off, unscored; asserts blocked bodies never appear in the API
- translation: action-needed status + `next_step` + follow-up draft; urgent verbatim escalation; auto-reply guardrail
- `ai:urgent` label short-circuit
- demo seed, export contents, blocked bodies excluded from export
- HMAC webhook signature: valid, missing, stale, wrong secret
- pause kill switch (423) + demo reset; demo tools disabled (403)
- templates + goal types; appeal letter draft + validation; denial decoder + validation
- task auto-create from action-needed replies and task CRUD
- care profile validation, contacts CRUD and duplicate/email checks
- nudge creation, duplicate guard, and pending-draft rejection
- hash-chain verification and tamper detection
- weekly summary counts and text, plus v1.3 digest activity highlights and the time-back estimate
- draft reasoning trace, automated review checks, and risk refresh after an edit
- inbound Agentboxd labels and risk on the webhook path
- audit JSON export (chain proof, events, headers) and v1.3 config flags
- persistence round-trip and `STATE_FILE=off` behavior

### Continuous integration

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs on every push and pull request. It installs backend requirements plus pytest, compiles `backend/`, runs all 25 tests in demo mode, then runs `npm ci` and `npm run build` in `frontend/` on Node 20. It does not deploy; deploying to Deployxa is still a manual step.

### 3. Run with live services

Copy `.env.example` to `.env`, fill in the keys, and restart. No code changes.

- **Agentboxd:** set `AGENTBOXD_API_KEY`, `AGENTBOXD_INBOX_USERNAME`, and a `WEBHOOK_SECRET` (16–256 chars). The backend provisions or reuses the inbox at startup and shows the real address in the header. If `PUBLIC_URL` is set, it registers `https://<host>/webhooks/agentboxd` automatically and stores the returned signing secret for verification.
- **LLM:** set `LLM_PROVIDER=claude` (or `gemini`, or `ollama`) and the matching key. `ANTHROPIC_MODEL` defaults to `claude-opus-4-5`.
- The inbox must have the caregiver's recipients on its allow-list. Sends to other addresses return 422 `recipient_blocked`.

### Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `LLM_PROVIDER` | `claude` | `claude`, `gemini`, `ollama`, or `demo` (canned replies, no keys) |
| `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL` | —, `claude-opus-4-5` | Claude provider |
| `GOOGLE_API_KEY` | — | Gemini fallback |
| `OLLAMA_BASE_URL`, `OLLAMA_MODEL` | `http://localhost:11434`, `medgemma2:4b` | Local model provider |
| `AGENTBOXD_API_KEY` | — | Blank = demo mode, with simulated sending and polling |
| `AGENTBOXD_INBOX_USERNAME`, `AGENTBOXD_CLIENT_ID` | `advocate-dad`, `advocate-dad-v1` | Stable inbox identity |
| `PUBLIC_URL` | — | Public HTTPS URL; enables auto webhook registration |
| `WEBHOOK_SECRET` | — | HMAC secret for `/webhooks/agentboxd` verification |
| `FRONTEND_URL` | `http://localhost:5173` | Allowed CORS origin for a separate frontend host |
| `VITE_API_URL` | — | Only for a separately hosted frontend; blank = same origin |
| `DEMO_TOOLS` | — | Set `1` to allow seed/reset endpoints when not in demo mode |
| `STATE_FILE` | `data/state.json` | JSON state snapshot path; set `off` to disable persistence |

## API reference

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Service status, version, uptime, inbox address, and state counts |
| `GET` | `/api/config` | Version, inbox address, demo mode, demo tools flag, LLM provider, feature list |
| `GET` | `/api/goals/templates` | Five goal templates with sample description and context |
| `POST` | `/api/goals` | Goal description + optional patient context + `goal_type` → one or more pending drafts (400 on validation, unknown type, non-JSON, or uncertainty question) |
| `GET` | `/api/drafts` | All drafts with status `pending_approval` or `sent` |
| `PATCH` | `/api/drafts/{id}` | Edit `subject`, `summary`, and/or `body` while pending (400 on invalid state or empty field); refreshes review checks and risk |
| `POST` | `/api/drafts/{id}/approve` | Human approval → send via Agentboxd. 400 if not pending; 422 if recipient blocked; 423 if paused; 500 on an unexpected send failure (draft stays pending) |
| `DELETE` | `/api/drafts/{id}` | Discard a draft (404 if missing) |
| `GET` | `/api/inbox` | Replies, human-review holds, urgent alerts, and blocked records |
| `POST` | `/api/appeals` | Draft a formal appeal letter from service, denial reason, insurer, reference, deadline (400 on invalid input) |
| `POST` | `/api/denials/explain` | Decode a denial letter → plain summary, terms, next steps, `appeal_likely` |
| `GET` | `/api/activity` | Append-only, hash-chained activity timeline |
| `GET` | `/api/activity/verify` | Recompute the audit chain → `{valid, count, broken_at}` |
| `GET` | `/api/activity/export` | Download `advocate-audit-log.json` → `{exported_at, chain, events}` |
| `GET` | `/api/summary` | Weekly digest: counts, headline, next actions, last-7-days activity highlights, rough time-back estimate, and plain text |
| `GET` | `/api/export` | Download `advocate-care-log.txt` (plain text; blocked bodies excluded) |
| `GET` / `POST` | `/api/tasks` | List tasks / add a task (`title`, optional `detail`) |
| `PATCH` / `DELETE` | `/api/tasks/{id}` | Toggle done or rename a task / remove a task |
| `GET` / `PUT` | `/api/profile` | Read / update the care profile (`patient_name`, `plan`, `doctor`, `pharmacy`, `medications`, `notes`) |
| `GET` / `POST` | `/api/contacts` | List care-team contacts / add a contact (`name`, `role`, `address`, `phone`) |
| `DELETE` | `/api/contacts/{id}` | Remove a contact |
| `POST` | `/api/drafts/{id}/nudge` | Draft a polite follow-up for a sent email (400 if pending, duplicate, or missing) |
| `POST` | `/api/pause` | Pause the inbox (kill switch) |
| `POST` | `/api/demo/seed` | Load the full demo scenario — demo mode or `DEMO_TOOLS=1`, else 403 |
| `POST` | `/api/demo/reset` | Clear state and unpause — same guard, else 403 |
| `POST` | `/webhooks/agentboxd` | Signed Agentboxd events: `message.enriched`, `message.received`, `message.released`, `webhook.test` |

Agentboxd events use `type` (with `event` as a legacy fallback). Envelope events that carry only `message_id` trigger a `GET /v1/messages/:id` fetch for the body. Unread polling accepts `{data: [...]}` responses, marks mail read with `PATCH /v1/messages/:id`, and dedups by message id across webhook and polling paths.

## Deploy

### Docker (single service)

```bash
docker build -t advocate .
docker run --env-file .env -p 8000:8000 advocate
```

The multi-stage `Dockerfile` builds the React dashboard with Node 20, then copies `dist/` into a Python 3.12 image. FastAPI serves the dashboard at `/` and the API under `/api` on `${PORT:-8000}`.

### Deployxa

1. Create a new service from this GitHub repository (Dockerfile build).
2. Set the env vars from the table above. At minimum for a live demo: `LLM_PROVIDER`, the matching LLM key, `AGENTBOXD_API_KEY`, `WEBHOOK_SECRET`, and `PUBLIC_URL=https://<your-deployxa-host>`.
3. After the first deploy, open `https://<host>/health` and confirm `{"status":"ok", ...}`.
4. Set `PUBLIC_URL` to the final host and redeploy so the webhook registers itself. Confirm the webhook appears in Agentboxd with the same URL (the backend reuses an existing same-URL webhook).
5. Add caregivers' recipients to the Agentboxd inbox allow-list before approving drafts.

GenHacks note: the only sponsor prize listed on the event page is **Best Use of Deployxa**. See [`docs/competitor-research.md`](docs/competitor-research.md).

## Project structure

```
backend/
  main.py              FastAPI app: REST API, webhook verification, static frontend, inbox lifecycle
  agent.py             Core brain: goal→draft, approval gate, edit/discard/nudge, polling, security gate,
                       translation, appeals, denial decoder, tasks, profile, contacts, seed/export, state restore
  agentboxd_client.py  Agentboxd API client (inbox, send, unread, mark-read, pause, webhook, message fetch)
  audit.py             SHA-256 hash chain over activity events (seal + verify)
  review.py            Draft reasoning trace, deterministic content checks, risk level
  care.py              Pure helpers: profile context line, weekly digest + activity estimate
  knowledge.py         Goal templates, request-type hints, specialist playbook labels
  storage.py           Optional JSON state snapshot (atomic write, graceful fallback)
  llm.py               One chat() wrapper across Claude, Gemini, Ollama, and demo
  prompts.py           System prompt + draft, translation, appeal, and denial prompts
  models.py            Pydantic models: Goal, DraftEmail, InboundMessage, ActivityEvent, Task, CareProfile, Contact
frontend/
  src/App.jsx          Dashboard shell: polling, header, search/filter, demo controls, export, pause, toasts
  src/components/      StatusRow, GoalInput, DraftApproval, SentList, InboxView, BlockedLog, UrgentAlertBanner
  src/components/panels/  WeeklySummary, TasksPanel, AppealPanel, CareProfilePanel, ActivityTimeline, Glossary
  src/components/ui/   ToastHost, SearchFilterBar
  src/styles.css       Brand stylesheet (palette from assets/brand/README.md), responsive + print rules
  src/api.js           All HTTP calls
tests/                 test_advocate.py (core flows) + test_features.py (extended features) — pytest + TestClient
scripts/screenshot.mjs CDP screenshot helper used for the real dashboard captures
scripts/make_pdf.mjs   Rebuild the dossier and one-pager PDFs from submission/pdf/*.html via headless Chrome
scripts/capture_pdf_assets.mjs  Capture the dashboard sections used in the PDFs
scripts/finalize_pdfs.py  Set PDF metadata, validate page counts, and build the upload zip pack
.github/workflows/ci.yml  CI: backend compile + 25 tests, frontend npm ci + build
docs/                     Master plan, verified impact stats, system prompt, API notes, competitor research, screenshots, GIFs
submission/            Devpost copy, checklist, gallery images, dossier + one-pager PDFs, HTML sources in submission/pdf/, upload pack zip
assets/brand/          Logo, palette, and brand exports
advocate-genhacks-60s.mp4  The 60-second demo film (render sources live in local video/, which is git-ignored)
```

## Verification

What was checked in this repo state:

- `python -m pytest -q` → **20 passed** (API end-to-end in demo mode, including all new features).
- `python -m compileall -q backend` → clean.
- `cd frontend && npm run build` → Vite production build passes.
- The screenshots in this README were captured from the running production build (`frontend/dist` served by FastAPI) with the demo scenario loaded, using headless Chrome. All new panels (weekly summary, to-do list, appeals, care profile, timeline chain badge) render in the captures.
- A CDP browser smoke check exercised template fill, denial decoding, task toggling, search filtering, live tab title, and nudge creation against the running app; all six behaved as expected. The GIFs are cut from the 60-second film.
- Webhook HMAC verification and pause behavior are covered by tests.

Not checked in this environment because keys or services were unavailable: a real Agentboxd inbox round-trip with live credentials, live Claude/Gemini calls, the Docker image build (Docker engine was not running), and the Deployxa deployment. Agentboxd paths and payloads were aligned with the current Agentboxd docs and exercised against a mock server; see [`docs/verification-report.md`](docs/verification-report.md).

## Docs & submission

- [`docs/master-plan.md`](docs/master-plan.md) — architecture, phases, and risk plan
- [`docs/impact-stats.md`](docs/impact-stats.md) — locked stats and sources
- [`docs/competitor-research.md`](docs/competitor-research.md) — patterns from similar projects and gaps we closed
- [`docs/demo-beat-sheet.md`](docs/demo-beat-sheet.md) — 60-second demo structure
- [`docs/system-prompt.md`](docs/system-prompt.md) — agent safety rules
- [`submission/devpost-copy.md`](submission/devpost-copy.md) — paste-ready Devpost text (project name, elevator pitch, all seven story sections, 19 tags, gallery order)
- [`submission/Advocate-GenHacks-2026.pdf`](submission/Advocate-GenHacks-2026.pdf) — 8-page submission dossier (problem, solution, feature tour, security, architecture, verification, roadmap)
- [`submission/Advocate-One-Pager.pdf`](submission/Advocate-One-Pager.pdf) — single-page judge summary
- [`submission/Advocate-GenHacks-Submission-Pack.zip`](submission/Advocate-GenHacks-Submission-Pack.zip) — upload pack with both PDFs (under 35 MB)
- [`submission/checklist.md`](submission/checklist.md) — pre-submit checklist
- [`docs/README.md`](docs/README.md) — documentation index

## Built with

FastAPI · Pydantic · React · Vite · Axios · Agentboxd · Claude / Gemini / Ollama-compatible LLMs · Docker · Pillow · FFmpeg · Deployxa (single-service deploy target).

> Advocate handles administrative paperwork only. It does not give medical advice. In an emergency, call 911.
