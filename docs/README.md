# Advocate — Developer reference

This folder holds the technical material that the README keeps out of the way.

> Framing: an adult child managing care for an aging parent.
> Inbox: `advocate-dad@homingbox.net`
> Hard scope: **translate, never diagnose; escalate urgency verbatim.**

## Files

| File | Contents |
|---|---|
| `master-plan.md` | The complete end-to-end build plan — 9 phases, every sub-phase named |
| `impact-stats.md` | Every stat verified against primary sources (KFF, AMA, UAB/JAMA Oncology) |
| `system-prompt.md` | The hardened 6-rule system prompt (locked) |
| `agentboxd-api.md` | Verified Agentboxd API reference — endpoints, labels, security model |
| `verification-report.md` | What was actually run and checked, and what was not |
| `demo-beat-sheet.md` | 3-minute demo video beat sheet + demo data to pre-stage |
| `competitor-research.md` | Similar projects and the gaps Advocate closes |

## Environment variables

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
| `GET` | `/api/summary` | Weekly digest: current counts, headline, next actions, a **measured** last-7-days block (`measured`: counts per action type, `total_actions`, and the estimate `note` plus its basis), the legacy `time_back` estimate, highlights, and plain text |
| `GET` | `/api/export` | Download `advocate-care-log.txt` (plain text; blocked bodies excluded) |
| `GET` / `POST` | `/api/tasks` | List tasks / add a task (`title`, optional `detail`) |
| `PATCH` / `DELETE` | `/api/tasks/{id}` | Toggle done or rename a task / remove a task |
| `GET` / `PUT` | `/api/profile` | Read / update the care profile (`patient_name`, `plan`, `doctor`, `pharmacy`, `medications`, `notes`, `language`: `en` or `es`) |
| `GET` / `POST` | `/api/contacts` | List care-team contacts / add a contact (`name`, `role`, `address`, `phone`) |
| `DELETE` | `/api/contacts/{id}` | Remove a contact |
| `POST` | `/api/drafts/{id}/nudge` | Draft a polite follow-up for a sent email (400 if pending, duplicate, or missing) |
| `POST` | `/api/pause` | Pause the inbox (kill switch) |
| `POST` | `/api/demo/seed` | Load the full demo scenario — demo mode or `DEMO_TOOLS=1`, else 403 |
| `POST` | `/api/demo/reset` | Clear state and unpause — same guard, else 403 |
| `POST` | `/webhooks/agentboxd` | Signed Agentboxd events: `message.enriched`, `message.received`, `message.released`, `webhook.test` |

Agentboxd events use `type` (with `event` as a legacy fallback). Envelope events that carry only `message_id` trigger a `GET /v1/messages/:id` fetch for the body. Unread polling accepts `{data: [...]}` responses, marks mail read with `PATCH /v1/messages/:id`, and dedups by message id across webhook and polling paths.

## Project structure

```
backend/
  main.py              FastAPI app: REST API, webhook verification, static frontend, inbox lifecycle
  agent.py             Core brain: goal→draft, approval gate, edit/discard/nudge, polling, security gate,
                       translation, appeals, denial decoder, tasks, profile, contacts, seed/export, state restore
  agentboxd_client.py  Agentboxd API client (inbox, send, unread, mark-read, pause, webhook, message fetch)
  audit.py             SHA-256 hash chain over activity events (seal + verify)
  review.py            Draft reasoning trace, deterministic content checks, risk level
  care.py              Pure helpers: profile context line, weekly digest (real counts + time-back estimate)
  knowledge.py         Goal templates, request-type hints, specialist playbook labels
  storage.py           Optional JSON state snapshot (atomic write, graceful fallback)
  llm.py               One chat() wrapper across Claude, Gemini, Ollama, and demo
  prompts.py           System prompt + draft, translation, appeal, and denial prompts
  models.py            Pydantic models: Goal, DraftEmail, InboundMessage, ActivityEvent, Task, CareProfile, Contact
frontend/
  src/App.jsx          Dashboard shell: five views (Today, Approvals, Inbox, Care, Records), polling, search/filter, export, pause, toasts
  src/components/      Sidebar, StatusRow, GoalInput, DraftApproval, SentList, InboxView, BlockedLog, UrgentAlertBanner, LanguageSelect
  src/components/panels/  WeeklySummary, TasksPanel, AppealPanel, CareProfilePanel, ActivityTimeline, Glossary
  src/components/ui/   Icon, ToastHost, SearchFilterBar
  src/styles.css       Brand stylesheet (palette from assets/brand/README.md), responsive + print rules
  src/api.js           All HTTP calls
tests/                 test_advocate.py (core flows) + test_features.py (extended features, incl. measured counts) + test_bilingual.py (language gate) — pytest + TestClient
scripts/screenshot.mjs CDP screenshot helper used for the real dashboard captures
scripts/make_pdf.mjs   Rebuild the dossier and one-pager PDFs from submission/pdf/*.html via headless Chrome
scripts/capture_pdf_assets.mjs  Capture the dashboard sections used in the PDFs
scripts/finalize_pdfs.py  Set PDF metadata, validate page counts, and build the upload zip pack
.github/workflows/ci.yml  CI: backend compile + 34 tests, frontend npm ci + build
docs/                  Master plan, verified impact stats, system prompt, API notes, competitor research, screenshots, GIFs
submission/            Devpost copy, checklist, gallery images, dossier + one-pager PDFs, HTML sources in submission/pdf/, upload pack zip
assets/brand/          Logo, palette, and brand exports
advocate-genhacks-60s.mp4  The 60-second demo film (render sources live in local video/, which is git-ignored)
```

## Continuous integration

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs on every push and pull request. It installs backend requirements plus pytest, compiles `backend/`, runs all 34 tests in demo mode, then runs `npm ci` and `npm run build` in `frontend/` on Node 20. It does not deploy; deploying to Deployxa is still a manual step.

## Verification

What was checked in this repo state:

- `python -m pytest -q` → **34 passed** (API end-to-end in demo mode, including v1.3, v1.4, and v1.5). Three v1.4 tests check the measured counts, the estimate being labeled as one, and that events older than 7 days are excluded. Six v1.5 tests cover the fixed word map, the language hold for unscored non-English mail, the scored path, Spanish summaries with the English original kept, urgent mail staying verbatim, and profile language validation. The live Agentboxd scoring of a Spanish reply was not tested here — no key or inbox access in this environment.
- `python -m compileall -q backend` → clean.
- `cd frontend && npm run build` → Vite production build passes.
- Headless Chrome browser checks against the built dashboard and demo data: **17 of 17 passed**, covering the digest highlights and time-back estimate, the risk badge and reasoning trace, urgent and action-needed reply states, audit JSON download with a valid chain, a risky edit that raises the badge, a clean edit that restores it, the initial API-error state with retry, and accessibility wiring.
- The screenshots in this README were captured from the running production build (`frontend/dist` served by FastAPI) with the demo scenario loaded, using headless Chrome. All new panels (weekly summary, to-do list, appeals, care profile, timeline chain badge) render in the captures.
- Webhook HMAC verification and pause behavior are covered by tests.

Not checked in this environment because keys or services were unavailable: a real Agentboxd inbox round-trip with live credentials, live Claude/Gemini calls, the Docker image build (Docker engine was not running), the Deployxa deployment, and a green GitHub Actions run (the workflow is new and not yet run on GitHub). See [`verification-report.md`](verification-report.md).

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

GenHacks note: the only sponsor prize listed on the event page is **Best Use of Deployxa**. See [`competitor-research.md`](competitor-research.md).

## Docs & submission

- [`master-plan.md`](master-plan.md) — architecture, phases, and risk plan
- [`impact-stats.md`](impact-stats.md) — locked stats and sources
- [`competitor-research.md`](competitor-research.md) — patterns from similar projects and gaps we closed
- [`demo-beat-sheet.md`](demo-beat-sheet.md) — 60-second demo structure
- [`system-prompt.md`](system-prompt.md) — agent safety rules
- [`verification-report.md`](verification-report.md) — platform verification results
- [`submission/devpost-copy.md`](../submission/devpost-copy.md) — paste-ready Devpost text (project name, elevator pitch, all seven story sections, tags, gallery order)
- [`submission/Advocate-GenHacks-2026.pdf`](../submission/Advocate-GenHacks-2026.pdf) — 8-page submission dossier (problem, solution, feature tour, security, architecture, verification, roadmap)
- [`submission/Advocate-One-Pager.pdf`](../submission/Advocate-One-Pager.pdf) — single-page judge summary
- [`submission/Advocate-GenHacks-Submission-Pack.zip`](../submission/Advocate-GenHacks-Submission-Pack.zip) — upload pack with both PDFs (under 35 MB)
- [`submission/checklist.md`](../submission/checklist.md) — pre-submit checklist

## Built with

FastAPI · Pydantic · React · Vite · Axios · Agentboxd · Claude / Gemini / Ollama-compatible LLMs · Docker · Pillow · FFmpeg · Deployxa (single-service deploy target).

> Advocate handles administrative paperwork only. It does not give medical advice. In an emergency, call 911.
