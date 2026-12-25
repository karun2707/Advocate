# Advocate — healthcare admin, handled

**An AI agent with its own real email inbox that handles healthcare paperwork for caregivers. Every email is approved by you. Hostile mail is blocked before the agent reads it.**

[![Tests](https://img.shields.io/badge/tests-34%20passed-brightgreen)](tests/)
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

## What Advocate can do

One product, eight groups of features. Every piece ends in a human decision, a block, or a logged event.

### 1. Draft, review, and send

The whole loop: one goal, several drafts, one queue you control.

- **Goal to draft** — the caregiver types a goal in plain English; Advocate drafts the emails in correct administrative language, each with a one-sentence plain-English summary.
- **Draft editing** — `PATCH /api/drafts/{id}` while pending: fix subject, summary, or body. Every edit is logged and refreshes the review checks.
- **Human approval gate** — pending approval queue with per-card loading and inline errors. A failed send leaves the draft pending, so you are never unsure whether an email went out.
- **Discard** — remove a draft that no longer fits, with a logged event.
- **Kill switch** — `Pause Advocate` halts sends immediately (HTTP 423 while paused).
- **Suggested follow-ups** — actionable replies produce a marked "Suggested follow-up" draft. Auto-replies (`ai:auto-reply`) never trigger a draft, so two bots cannot loop.
- **Nudges** — sent mail shows "Reply received" or "No reply yet". One click drafts a polite follow-up nudge for your approval.

### 2. Understand the mail in plain English

Nothing hides behind insurance jargon, and nothing invents a diagnosis.

- **Reply translation** — real replies become plain English with a concrete **next step**, shown as a blue Next step box.
- **Bilingual reply summaries** — pick English or Spanish in the care profile. Spanish summaries come from a fixed word map, not a translator, and the English summary stays one click away. A reply that looks non-English is auto-summarized only when Agentboxd clearly scored it; otherwise it is held for a human.
- **Action Needed badge** — actionable replies stay visible in the feed with an "Action Needed" badge instead of disappearing into a generic review pile.
- **Urgent escalation** — two paths, same result: the LLM marks a reply urgent, or Agentboxd applies `ai:urgent`. The original text is shown verbatim, never summarized.
- **Denial letter decoder** — paste a denial letter; get a plain-English summary, insurance terms explained, next steps, and an "appeal likely" flag.
- **Appeal letter generator** — enter the service, insurer, and denial reason; Advocate drafts a formal appeal letter into the approval queue.
- **Plain-English glossary** — 12 insurance terms translated in the dashboard: prior auth, EOB, formulary, appeal, step therapy, and more.

### 3. Guard the mailbox

Email is hostile data. Advocate treats it that way.

- **Security gate + Blocked log** — injection, phishing, DMARC failures, and held mail are hard-blocked. The body is never extracted, stored, or rendered. Legitimate sensitive mail is held for human review with the original shown.
- **Agentboxd labels on replies** — reply cards show the real Agentboxd security labels (for example `ai:urgent`, `ai:needs-human`) that drove the gate decision. No invented score is used.
- **Automated review checks + risk badge** — four deterministic checks run on every draft: recipient address, sensitive IDs or secrets, medical advice, and instruction-like text. Every draft and reply shows a `low` / `medium` / `high` review-risk badge. Edits refresh the checks. These checks are a helper, not a guarantee.
- **Reasoning trace on every draft** — drafts store how they were shaped: specialist playbook, context source, trigger, guardrails, and the reply basis when a follow-up was suggested. Open "Why this draft looks like this" on any draft.
- **Specialist playbooks** — prompt profiles inside one agent for insurance and prior auth, refills, appointments, records, and appeals. Not separate autonomous agents.

### 4. Track what happened

An audit trail you can verify and share.

- **Activity timeline** — append-only audit trail of goals, drafts, edits, approvals, discards, replies, alerts, holds, and blocks.
- **Tamper-evident audit chain** — every timeline event is sealed with a SHA-256 hash of the previous event. `GET /api/activity/verify` checks the chain; the UI shows "Chain verified".
- **Audit log JSON export** — `GET /api/activity/export` and a Download audit log button return `advocate-audit-log.json` with export time, chain verification, and every event.
- **Care-log export** — `GET /api/export` downloads a plain-text record you can share with family or a doctor. Blocked content is excluded.
- **Weekly summary + print** — "This week at a glance" shows pending items, open tasks, urgent alerts, blocked mail, and the last 7 days of real counts from the audit log (emails approved, replies translated, hostile mail blocked, appeals and denials drafted, tasks added). Beside them, an admin-time-back estimate with its rates and basis printed on screen. The page says plainly: counts are real, the minutes are not measured. "Print summary" prints a clean care sheet.

### 5. Run the caregiver's care

The daily work of managing someone's care, in one place.

- **Care profile** — save patient name, plan, doctor, pharmacy, medications, and notes once. Blank goal context uses the saved profile.
- **Care team contacts** — save pharmacies, insurers, doctors, and billing offices with role labels; remove them when no longer needed.
- **Automatic to-do list** — action-needed replies create a task from `next_step` automatically. Check tasks off, reopen them, add new ones, or remove them.
- **Goal templates + types** — five one-click templates (prior auth, refill, appointment, records, appeal) and a request-type selector that guides the draft prompt.
- **Search + reply filters** — one search box filters drafts, replies, blocked mail, and timeline events. Chips filter replies: All, Needs action, Urgent, Needs review, Processed.
- **Durable state** — an optional JSON snapshot (`STATE_FILE`, default `data/state.json`) keeps drafts, replies, tasks, profile, contacts, and audit events across restarts.

### 6. Keep the dashboard working and clear

The screen stays useful when the network does not.

- **Loading and error states** — the dashboard shows a loading state instead of a blank screen. If the API is unreachable it explains the problem, offers a Retry button, and keeps the last known data with a visible connection banner.
- **Toasts + live tab title** — action confirmations appear as toasts. The browser tab shows urgent and pending counts.
- **Richer health check** — `/health` returns version, uptime, demo mode, and live state counts.
- **Responsive + accessible** — mobile layout at 390px, high-contrast brand palette, skip link, focus outlines, screen-reader labels, urgent `role="alert"`, reduced-motion support, semantic buttons, and plain labels.

### 7. Try it fast and share it easily

Getting a judge or a user to the product in one click.

- **One-click demo scenario** — demo mode seeds two sent emails, two pending drafts, four replies (processed, action needed, needs review, urgent), two blocked attacks, a care profile, four contacts, three tasks, and a 15-event timeline.
- **Configurable feature flags** — `/api/config` exposes the v1.3 switches (`review_trace`, `risk_badges`, `activity_export`, `digest_activity`) so a deploy can turn pieces off without a rebuild.
- **One track, public repo** — public GitHub repo, one track (Healthcare & Environmental), all team members credited, and the sponsor prize listed on the event page is **Best Use of Deployxa**.

### 8. Run and ship it

Getting the product into a judge's hands and onto a deploy target. The demo starts in a minute.

The demo starts in a minute.

- **Local demo mode** — no keys needed. The backend simulates the inbox, sends, and polling. Click **Load demo scenario** to fill every dashboard section.
- **Live services** — set the Agentboxd key and inbox, an LLM provider and key, and `PUBLIC_URL` so the webhook registers itself. The inbox must have the caregiver's recipients on its allow-list.
- **Docker** — a multi-stage image builds the React dashboard and serves it from FastAPI on `${PORT:-8000}`.
- **Deployxa** — one service from this repo's Dockerfile, with env vars from the table below. GenHacks note: the only sponsor prize listed on the event page is **Best Use of Deployxa**. See [`docs/competitor-research.md`](docs/competitor-research.md).
- **CI** — GitHub Actions runs backend compile, all 34 tests in demo mode, and the frontend production build on every push and pull request. It does not deploy; deploying to Deployxa is a manual step.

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
                              ▼
                           Security gate (most severe wins)
                              1. ai:injection-risk / local:injection-risk / ai:phishing / dmarc-fail / held
                                 → BLOCK (body never read or stored)
                              2. ai:urgent → URGENT (verbatim, no translation)
                              3. ai:needs-human / pending / unscreened / unscored / ai off
                                 → NEEDS_HUMAN (original shown, no auto-processing)
                              4. clean + scored → translate → next_step → optional follow-up draft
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
- **Language gate.** A reply that looks non-English is held for human review unless Agentboxd shows clear scoring evidence (`ai.enriched_at` or a human release). The Agentboxd docs say language scoring is checked on English, so Advocate does not guess.
- **Verbatim urgency.** When urgency is detected, the original excerpt is shown next to the 911 message — the LLM is not allowed to summarize it.
- **Webhook verification.** `POST /webhooks/agentboxd` verifies `X-Mailroom-Timestamp` + `X-Mailroom-Signature` = hex HMAC-SHA256(secret, `"<timestamp>.<raw body>"`), with a 300-second window. Bad signatures get HTTP 401.
- **No diagnosis.** The system prompt forbids medical advice; admin paperwork only.
- **Kill switch.** `POST /api/pause` pauses the Agentboxd inbox and returns 423 on approve.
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

The full developer reference — API endpoints, environment variables, project structure, and test and verification details — lives in [`docs/README.md`](docs/README.md).

