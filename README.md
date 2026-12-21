# Advocate — healthcare admin, handled

**An AI agent with its own real email inbox that handles healthcare paperwork for caregivers. Every email is approved by you. Hostile mail is blocked before the agent reads it.**

[![Tests](https://img.shields.io/badge/tests-9%20passed-brightgreen)](tests/test_advocate.py)
[![Backend](https://img.shields.io/badge/backend-FastAPI-0E7C7B?logo=fastapi&logoColor=white)](backend/)
[![Frontend](https://img.shields.io/badge/frontend-React%20%2B%20Vite-2BB3A3?logo=react&logoColor=white)](frontend/)
[![Inbox](https://img.shields.io/badge/inbox-Agentboxd-0E2233)](https://agentboxd.com)
[![Deploy](https://img.shields.io/badge/deploy-Docker%20%7C%20Deployxa-0E2233)](Dockerfile)
[![Hackathon](https://img.shields.io/badge/GenHacks-2026-F6F4EE?labelColor=0E2233)](#)

![Advocate dashboard](docs/assets/screenshots/dashboard-desktop.png)

> **Demo film (60 seconds):** [`advocate-genhacks-60s.mp4`](advocate-genhacks-60s.mp4) · **Full dashboard capture:** [`docs/assets/screenshots/dashboard-full.png`](docs/assets/screenshots/dashboard-full.png) · **Devpost copy:** [`submission/devpost-copy.md`](submission/devpost-copy.md)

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
| **One-click demo scenario** | Demo mode seeds two sent emails, two pending drafts, four replies (processed, action needed, needs review, urgent), two blocked attacks, and a 13-event timeline. |
| **Responsive + accessible** | Mobile layout at 390px, high-contrast brand palette, semantic buttons, and plain labels. |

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

The 9 tests in [`tests/test_advocate.py`](tests/test_advocate.py) run the full HTTP API in demo mode with FastAPI's `TestClient`:

- goal → draft → **edit** → approve → double-approve rejection → discard
- security gate: AI and local injection, phishing, DMARC failure, withheld mail, needs-human, unscreened, pending, AI-off, unscored; asserts blocked bodies never appear in the API
- translation: action-needed status + `next_step` + follow-up draft; urgent verbatim escalation; auto-reply guardrail
- `ai:urgent` label short-circuit
- demo seed, export contents, blocked bodies excluded from export
- HMAC webhook signature: valid, missing, stale, wrong secret
- pause kill switch (423) + demo reset; demo tools disabled (403)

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

## API reference

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Service status and current inbox address |
| `GET` | `/api/config` | Inbox address, demo mode, demo tools flag, LLM provider |
| `POST` | `/api/goals` | Goal description + optional patient context → one or more pending drafts (400 on validation, non-JSON, or uncertainty question) |
| `GET` | `/api/drafts` | All drafts with status `pending_approval` or `sent` |
| `PATCH` | `/api/drafts/{id}` | Edit `subject`, `summary`, and/or `body` while pending (400 on invalid state or empty field) |
| `POST` | `/api/drafts/{id}/approve` | Human approval → send via Agentboxd. 400 if not pending; 422 if recipient blocked; 423 if paused; 500 on an unexpected send failure (draft stays pending) |
| `DELETE` | `/api/drafts/{id}` | Discard a draft (404 if missing) |
| `GET` | `/api/inbox` | Replies, human-review holds, urgent alerts, and blocked records |
| `GET` | `/api/activity` | Append-only activity timeline |
| `GET` | `/api/export` | Download `advocate-care-log.txt` (plain text; blocked bodies excluded) |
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
  agent.py             Core brain: goal→draft, approval gate, edit/discard, polling, security gate, translation, seed/export
  agentboxd_client.py  Agentboxd API client (inbox, send, unread, mark-read, pause, webhook, message fetch)
  llm.py               One chat() wrapper across Claude, Gemini, Ollama, and demo
  prompts.py           System prompt + draft and translation prompts
  models.py            Pydantic models: Goal, DraftEmail, InboundMessage, ActivityEvent
frontend/
  src/App.jsx          Dashboard shell: polling, header, demo controls, export, pause
  src/components/      StatusRow, GoalInput, DraftApproval, InboxView, BlockedLog, UrgentAlertBanner, ActivityTimeline, Glossary
  src/styles.css       Brand stylesheet (palette from assets/brand/README.md)
  src/api.js           All HTTP calls
tests/test_advocate.py End-to-end API tests (pytest + TestClient)
scripts/screenshot.mjs CDP screenshot helper used for the real dashboard captures
docs/                  Master plan, verified impact stats, system prompt, API notes, competitor research, screenshots, GIFs
submission/            Devpost copy, checklist, gallery images
assets/brand/          Logo, palette, and brand exports
advocate-genhacks-60s.mp4  The 60-second demo film (render sources live in local video/, which is git-ignored)
```

## Verification

What was checked in this repo state:

- `python -m pytest -q` → **9 passed** (API end-to-end in demo mode).
- `python -m compileall -q backend` → clean.
- `cd frontend && npm run build` → Vite production build passes.
- The screenshots and GIFs in this README were captured from the running production build (`frontend/dist` served by FastAPI) with the demo scenario loaded, using headless Chrome.
- Webhook HMAC verification and pause behavior are covered by tests.

Not checked in this environment because keys or services were unavailable: a real Agentboxd inbox round-trip with live credentials, live Claude/Gemini calls, the Docker image build (Docker engine was not running), and the Deployxa deployment. Agentboxd paths and payloads were aligned with the current Agentboxd docs and exercised against a mock server; see [`docs/verification-report.md`](docs/verification-report.md).

## Docs & submission

- [`docs/master-plan.md`](docs/master-plan.md) — architecture, phases, and risk plan
- [`docs/impact-stats.md`](docs/impact-stats.md) — locked stats and sources
- [`docs/competitor-research.md`](docs/competitor-research.md) — patterns from similar projects and gaps we closed
- [`docs/demo-beat-sheet.md`](docs/demo-beat-sheet.md) — 60-second demo structure
- [`docs/system-prompt.md`](docs/system-prompt.md) — agent safety rules
- [`submission/devpost-copy.md`](submission/devpost-copy.md) — paste-ready Devpost text
- [`submission/checklist.md`](submission/checklist.md) — pre-submit checklist
- [`docs/README.md`](docs/README.md) — documentation index

## Built with

FastAPI · Pydantic · React · Vite · Axios · Agentboxd · Claude / Gemini / Ollama-compatible LLMs · Docker · Pillow · FFmpeg · Deployxa (single-service deploy target).

> Advocate handles administrative paperwork only. It does not give medical advice. In an emergency, call 911.
