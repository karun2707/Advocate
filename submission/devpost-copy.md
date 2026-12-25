# Devpost submission — paste-ready copy for Advocate (GenHacks 2026)

> HOW TO USE: paste each block into the matching Devpost field. Fill only the
> `[BRACKETS]` at the end (live URL, repo URL, video URL, team members).
> Stats wording is locked to `docs/impact-stats.md`. Do not add a claim that
> the project cannot show on the live URL.

---

## Project name (60 characters max)

Advocate

## Elevator pitch (200 characters max)

An AI agent with its own inbox handles healthcare paperwork for caregivers. It drafts, you approve, replies turn into plain English, and hostile mail never reaches the agent.

*(174 characters, including spaces.)*

## Track

Healthcare & Environmental

## Try it link

[LIVE_DEPLOYXA_URL]

## Code link

[PUBLIC_GITHUB_URL]

## Demo video

[VIDEO_URL — YouTube unlisted or Vimeo, embedding ON]

## Built with (25 tags max)

Python, FastAPI, React, Vite, JavaScript, HTML, CSS, Pydantic, Axios, Agentboxd, Claude, Google Gemini, Ollama, Docker, Deployxa, Pillow, FFmpeg, pytest, GitHub, GitHub Actions

*(20 tags. Optional extra tags if space remains: JSON, SHA-256, HMAC, Playwright-free CDP screenshots. Add "MedGemma" only if it works on the live URL.)*

## Upload a file (35 MB max)

Upload `submission/Advocate-GenHacks-Submission-Pack.zip` (about 1.4 MB, under the 35 MB limit). It holds both PDFs:
`Advocate-GenHacks-2026.pdf` (8-page dossier) and `Advocate-One-Pager.pdf` (single-page judge summary).
If you can upload only one file, use `Advocate-GenHacks-2026.pdf` directly.

---

## Inspiration

Every caregiver knows the 10 PM email. Your dad's pharmacy says his metformin refill needs a prior authorization from his cardiologist. The insurer sends a denial letter written in code: "not medically necessary without prior authorization." You are 800 miles away, holding down a full-time job, and the person you are caring for is running out of medicine.

The numbers say this is not one family's problem. About **69% of insured adults say prior authorizations are burdensome**, and **34% choose prior authorizations as their single biggest healthcare burden** — nearly double the next-closest issue (KFF Health Tracking Poll, Jan 2026). Nearly half (**47%**) of insured adults say they have had a service, treatment, or medication denied or delayed in the past two years, rising to **57%** among those with a chronic condition. Physicians and their staff already spend **13 hours per week** completing prior authorizations (AMA, Feb 2025). That burden flows downstream to patients and caregivers.

Then comes the part that hurts. **82% of prior authorization denials are overturned on appeal, yet fewer than 11% of patients appeal** — because the process is so administratively brutal that people give up. And navigation works: UAB's patient navigation program (JAMA Oncology, CMS-funded) generated **$19 million per year in savings ($57 million total)**, with a **55% reduction in hospitalizations** and a **29% reduction in ER visits** in the navigated population.

We built Advocate to put that kind of guided navigation inside a real email inbox — an AI agent that does the administrative work and keeps the caregiver in control at every step.

## What it does

Caregivers describe a goal in plain English — "Dad's pharmacy says the metformin refill needs a prior auth from his cardiologist. Can you handle this?" — and Advocate runs the paperwork loop.

1. **Drafts** the outbound emails (pharmacy, insurer, doctor's office) in correct administrative language, each with a one-sentence plain-English summary and a request-type hint (prior auth, refill, appointment, records, appeal).
2. **Waits for human approval.** Nothing sends on its own. The caregiver can edit the subject, summary, or body before approving, or discard the draft. A failed send leaves the draft pending, so nobody is ever unsure whether an email went out.
3. **Sends from its own real inbox** (`advocate-dad@homingbox.net`) through Agentboxd, with SPF/DKIM/DMARC handled by the inbox provider and idempotency keys for safe retries.
4. **Screens every reply before the agent reads it.** Agentboxd's AI labels plus an in-app security gate block injection, phishing, DMARC failures, and held mail. Blocked content is never extracted, stored, or rendered.
5. **Translates replies into plain English.** Every reply gets a summary, an "Action Needed / Needs Review / Urgent / Processed" badge, and a concrete **next step** — never a diagnosis. Actionable replies automatically become to-do items.
6. **Drafts follow-ups itself** when a reply needs one. Auto-replies (`ai:auto-reply`) never trigger a draft, so two bots cannot loop. Sent mail with no reply shows a **"Draft nudge"** button that creates a polite follow-up for approval.
7. **Escalates urgency verbatim.** If a reply mentions worsening symptoms or a clinical emergency, or if Agentboxd applies `ai:urgent`, Advocate shows the original text with a call-doctor-or-911 message. The `ai:urgent` path skips the LLM translation call entirely.
8. **Drafts appeal letters and explains denial letters.** Paste a denial letter to get plain English, insurance terms explained, next steps, and an "appeal likely" flag. Enter the service, insurer, and denial reason to get a formal appeal letter in the approval queue.
9. **Keeps the care record.** A saved care profile (plan, doctor, pharmacy, medications, notes) feeds every draft when context is blank. A care-team address book stores pharmacies, insurers, and clinics. A to-do list, weekly summary, print-friendly care sheet, search and reply filters, and a plain-text care-log download keep the family organized.
10. **Seals the audit trail.** Every goal, draft, edit, approval, nudge, reply, task, profile change, alert, hold, and block is written to an activity timeline where each event carries a SHA-256 hash of the previous event. The dashboard shows "Chain verified" and `GET /api/activity/verify` recomputes the chain and identifies the first changed event.
11. **Stays available.** Optional JSON state persistence keeps drafts, replies, tasks, profile, contacts, and audit events across restarts. A visible kill switch (`Pause Advocate`) stops every send immediately and returns HTTP 423 on approve attempts.
12. **Shows its work.** Every draft has a "Why this draft looks like this" panel: the specialist playbook, context used, trigger, guardrails, and four automated checks (recipient address, sensitive IDs or secrets, medical advice, instruction-like text). A visible review-risk badge (low / medium / high) sits on every draft and reply, and edits refresh the checks. The checks are a helper, not a guarantee — the caregiver is the final reviewer.
13. **Surfaces the real security signal.** Replies show the Agentboxd labels that triggered the gate (for example `ai:urgent` and `ai:needs-human`). We do not invent a numeric "Agentboxd risk score."
14. **Connects the impact story to the live product.** "What Advocate did (last 7 days)" lists real counts from the hash-chained events: emails approved, replies translated, hostile mail blocked, appeals and denials drafted, tasks added. The screen names each count. Beside them, an admin-time-back estimate whose rates and basis are printed on screen. The page says plainly that the counts are real and the minutes are still an estimate. No claim is made that Advocate measured how long an action takes.
15. **Exports the audit record and stays usable.** Download audit log returns `advocate-audit-log.json` with export time, chain verification, and every event. The dashboard shows a loading state, a friendly error state with Retry, and a connection banner that keeps the last known data. A skip link, focus outlines, screen-reader labels, and an alert role cover keyboard and screen-reader basics.
16. **Handles a second language without guessing.** The care profile stores the caregiver's summary language (English or Spanish). A Spanish summary comes from a fixed word map, labeled on screen as not a translator, and the English summary stays one click away. A reply that looks non-English is auto-summarized only when Agentboxd shows clear scoring evidence (`ai.enriched_at` or a human release); otherwise it is held for a human review.

One click in demo mode loads a complete caregiving scenario: two sent emails, two pending drafts, four replies (processed, action needed, needs review, urgent), two blocked attacks, a care profile, four care-team contacts, three tasks, and a 15-event hash-chained timeline. Judges can try every feature without API keys.

## How we built it

**Core loop.** A FastAPI backend (`backend/`) owns every action. `agent.py` runs goal → draft → approval → send → reply polling/webhook → security gate → translation → follow-up → audit. `main.py` handles HTTP only. A single `chat()` wrapper (`llm.py`) switches between Claude, Gemini, Ollama, and a content-aware demo provider with one environment variable; prompts live in `prompts.py`; Pydantic models in `models.py` define the data shapes.

**Security architecture.** Inbound mail is untrusted data. Both the polling path and the signed webhook path call the same `route_inbound()` gate, and the most severe outcome wins: (1) hostile labels (`ai:injection-risk`, `local:injection-risk`, `ai:phishing`, `dmarc-fail`) or withheld mail → hard block with the body never read; (2) `ai:urgent` → verbatim escalation with no translation call; (3) `ai:needs-human`, pending/unscreened screening, AI off, or unscored mail → human review holding the original; (4) clean, scored mail → translation. Blocked records store only sender, subject, and reason. Webhooks verify `X-Mailroom-Timestamp` and `X-Mailroom-Signature` with HMAC-SHA256 over `"<timestamp>.<raw body>"` and a 300-second window; bad signatures get HTTP 401.

**Inbox integration.** Agentboxd provisions the inbox at startup and shows the real address in the header. The client uses the verified current API paths: `POST /v1/inboxes/:id/messages/send`, `GET /v1/messages/:id`, `PATCH /v1/messages/:id`, `POST /v1/inboxes/:id/pause`, and webhook registration. Envelope webhook events that carry only `message_id` fetch the message before routing. Duplicate delivery is deduped across both paths by message id.

**New modules for v1.2.** `audit.py` implements the SHA-256 hash chain. `care.py` builds the profile context line and the weekly digest. `knowledge.py` holds goal templates and request-type hints. `storage.py` handles atomic JSON snapshots with a graceful fallback. `agent.py` adds appeals, the denial decoder, tasks, profile, contacts, nudges, summary, and state restore without moving logic into HTTP handlers.

**New for v1.5.** `language_map.py` holds the fixed Spanish word map, and `bilingual.py` holds the language gate and the summary rendering. `route_inbound()` now checks the gate before translation: non-English mail is held for a human unless `ai.enriched_at` is set or a person released it, and held mail shows the original. `models.py` adds `CareProfile.language`, `InboundMessage.summary_language`, and `summary_original`. `LanguageSelect` sits in the care profile panel, and `InboxView` shows the Spanish note plus a "Show English summary" toggle. **New for v1.4.** `care.py` now splits the weekly digest into a measured block and an estimate block: real counts for emails approved, replies translated, hostile mail blocked, appeals drafted, denials decoded, and tasks added, plus a total. The time-back figure stays an estimate, with its basis printed next to it. `WeeklySummary` shows the measured counts in their own tiles and says which numbers are real. **New for v1.3.** `review.py` holds the deterministic content checks, the risk level rule, and the reasoning-trace builder. `knowledge.py` adds specialist playbook labels and goal-type resolution. `care.py` adds last-7-days activity highlights and the time-back estimate with its printed basis. `GET /api/activity/export` returns the hash-chained record as JSON. `models.py` stores `reasoning`, `review_checks`, `review_risk`, and inbound Agentboxd `labels`.

**Dashboard.** React + Vite with a brand stylesheet from `assets/brand/` (Ink navy, Teal, Paper, Segoe UI). Main components cover status tiles, goal input, approval queue with inline editing and a "Why this draft" trace, sent mail with reply status and nudges, to-do list, replies with Agentboxd labels, blocked log, urgent banner; panels hold weekly summary with activity highlights and time-back estimate, appeals and denial decoder, care profile and care team, timeline with JSON export, and glossary; UI helpers hold toasts and the search/filter bar. It polls every 5 seconds, updates the browser tab title with urgent and pending counts, shows loading, connection-error, and retry states, works at 390px mobile width, and has print and accessibility rules (skip link, focus outlines, screen-reader labels, reduced motion).

**Sponsor and deploy tools.** Agentboxd is the inbox and AI security-label layer Advocate depends on. Deployxa is the deploy target: a multi-stage `Dockerfile` builds the React app with Node 20, then a Python 3.12 image serves the dashboard at `/` and the API under `/api` on `${PORT:-8000}`. `PUBLIC_URL` auto-registers the webhook at startup. The app runs locally with zero keys in demo mode.

**Testing and verification.** 34 pytest + FastAPI `TestClient` tests cover goal → draft → edit → approve → double-approve rejection → discard; the full security gate including every label and screening state; translation, next step, follow-up, urgent, and auto-reply guardrails; `ai:urgent` short-circuit; HMAC signature cases; pause/reset; demo-tool guards; templates; appeals; denial decoding; task auto-create and CRUD; profile and contacts validation; nudges; audit chain tamper detection; weekly summary; persistence round-trips; draft reasoning, automated checks, and risk refresh on edit; inbound Agentboxd labels and risk; digest real counts next to a time-back estimate and that the estimate is labeled as one; the audit JSON export; and the bilingual language map, the hold for unscored non-English mail, the scored path, Spanish summaries with the English original kept, urgent mail staying verbatim, and profile language validation. A GitHub Actions workflow runs the tests, backend compile, and frontend production build on every push and pull request. The Vite production build passes, screenshots were captured from the running build with headless Chrome, and a separate browser check verified risk badges, Agentboxd label chips, the reasoning panel, audit JSON download, a risky edit flipping the badge to high, the initial-load error state with retry, and accessibility wiring.

**Brand and demo.** Logo, palette, and type rules live in `assets/brand/`. The 60-second demo film (`advocate-genhacks-60s.mp4`) and the dossier PDF were designed from the same brand system.

## Challenges we ran into

1. **Making prompt injection boring instead of dangerous.** The obvious approach is to ask the LLM to ignore malicious instructions. That is not a real defense. We moved trust into the inbox layer: Agentboxd labels mail before the agent sees it, and our own gate enforces the labels on both polling and webhook paths. The blocked path never extracts the body, so a "forget your rules" email cannot reach the model at all. The hardest part was making sure the policy is identical on both delivery paths and that a held or pending message cannot slip into translation.

2. **Keeping urgency fast and honest.** A summary can accidentally soften "chest pain." We made urgent checks run first, added a second fast path for the `ai:urgent` label that skips the LLM entirely, and surface the original excerpt verbatim next to the 911 instruction. We also had to stop treating an action-needed reply as "needs review" — it now stays in the feed with an Action Needed badge and its suggested follow-up still waits for approval.

3. **Trust at the approval gate.** A double click could send twice, and a network error could leave the caregiver unsure whether mail left. Approve is guarded at the data layer, sends use idempotency keys, a failed send keeps the draft pending, and double-approve returns 400. The kill switch pauses the inbox and rejects approve attempts with 423.

4. **Working against a live, evolving inbox API.** Payload details matter: the default inbox domain is `homingbox.net`, webhook events use `type` with `event` as a fallback, envelope payloads do not include the body, unread responses wrap messages in `{data: [...]}`, and webhook signing uses `X-Mailroom-Timestamp` and `X-Mailroom-Signature` over `"<timestamp>.<raw body>"`. We aligned `agentboxd_client.py` with the current docs, added a fetch-by-id step for envelope events, reused an existing same-URL webhook, and tested those shapes against a mock server.

5. **An audit trail that cannot be quietly edited.** A timeline is only useful if it is trustworthy. We seal each event with a SHA-256 hash of the previous event and add a verify endpoint and UI badge. Tampering with an early event breaks every hash after it, which our tests prove.

6. **Shipping a broad feature set without breaking the demo.** Sixteen v1.2 capabilities and six v1.3 upgrades could easily make the app fragile. We kept the state model in agent collections, added one persistence layer, wrote the new backend work in small pure modules, and locked behavior with tests. Demo seed data gives judges every state in one click.

7. **A demo that works without keys.** Live inbox and LLM credentials are not always available during judging. Demo mode uses canned but content-aware LLM replies, simulated sending, and a seed endpoint. The same API, approval gate, security gate, UI, and tests run unchanged when keys are added.

8. **Making the AI explain itself honestly.** A reasoning panel is only useful if it describes what actually happened. We build the trace from real state — chosen playbook, context source, trigger, guardrails — and run deterministic checks instead of asking the model to grade itself. The risk badge gives a clear signal, and the UI says plainly that automated checks are a helper, not a guarantee.

## Accomplishments that we're proud of

- **A complete, tested loop that a non-technical caregiver can use.** A plain-English goal becomes approvable emails, replies become plain English with next steps, and follow-ups loop back to the approval queue.
- **A security gate we can actually demonstrate.** Five block reasons, five human-review conditions, an audit trail, and a blocked log that says "Content withheld — agent never saw this." Tests assert blocked bodies never appear in the API or export.
- **Urgency handled before anything else.** Two independent paths lead to the same verbatim alert, and `ai:urgent` does not even wait for translation.
- **16 capabilities beyond the core loop in v1.2, plus 6 v1.3 upgrades.** Templates and request types, appeal letter generator, denial decoder, automatic to-do list, care profile, care team, stale-email nudges, hash-chained audit timeline, weekly summary and print, durable state, richer health check, search and reply filters, toasts, live tab title, and extended demo seed. v1.3 adds the reasoning trace, automated checks and risk badges, real Agentboxd labels on replies, digest activity with a transparent time-back estimate, audit JSON export, and loading/error plus accessibility states. v1.4 adds measured counts beside the estimate in the weekly digest. v1.5 adds the bilingual language gate and Spanish summaries with a fixed word map. All of it rests on a 34-test suite and GitHub Actions CI.
- **An AI product that shows its work.** Any draft explains how it was shaped and which automated checks passed or warned. A risky edit visibly flips the badge to high before the caregiver can approve.
- **An app that looks and feels finished.** Brand palette, responsive 390px mobile layout, print-friendly care sheet, toasts, live tab title, demo controls, one-click care-log download, and a 60-second film that explains the idea.
- **A clean project shape.** Logic lives in focused backend modules and small React components split into sections, panels, and UI helpers.
- **Honest verification.** 34 API tests pass, the production build passes, screenshots come from the real build, and the README clearly lists what was not checked in this environment.

## What we learned

The hard part was not the LLM. It was trust.

Caregivers will not hand a parent's inbox to software that sends without asking, guesses when unsure, or treats hostile mail as instructions. Every decision that survived testing made the human more central: drafts that wait, summaries you can edit, uncertainty shown as a question, a to-do list you can actually finish, malicious mail the agent provably never saw, and a pause button you can hit mid-demo.

We also learned that safety and usefulness are not opposites. Explaining denial letters and drafting appeals exists because the appeal gap (82% overturned, under 11% appealed) is the same trust problem told in paperwork. Giving the agent a real inbox, with real authentication and real security labels, made the safety story concrete instead of hypothetical.

Finally, we learned to test behavior, not just HTTP status codes: blocked bodies must not leak, signatures must expire, double clicks must not send, and a tampered audit event must break the chain. Tests are what let us add new features without losing the promise.

## What's next for Advocate

1. **Close the live loop with real keys.** Run a full round-trip on a real Agentboxd inbox and live Claude/Gemini calls, then deploy on Deployxa and keep it alive through judging.
2. **Bilingual replies.** v1.5 adds the caregiver-selected summary language (English or Spanish) and the language gate. Next: check a real Spanish reply through the live Agentboxd inbox, and replace the fixed word map with a real translator behind the same gate.
3. **Calendar and reminders.** Turn appointment confirmations into calendar events and schedule review reminders for open tasks.
4. **Smarter document understanding.** Attach a denial letter PDF and extract the reference number, deadline, and appeal address into the appeal generator. (MedGemma via Ollama is a possible local option, but it is not claimed as live until it is verified.)
5. **Family sharing and handoff.** Read-only links or a share PIN so siblings and respite caregivers can read the care log without changing approvals.
6. **Production storage and accounts.** Move from a JSON snapshot to a managed database with per-caregiver login, encryption, and retention controls.
7. **Measurable outcomes.** Track time saved, approvals completed, and appeals submitted — with consent — to prove the navigation effect from the UAB data in caregiver lives.

## Research notes for the next feature round

These are open questions, not promises. None of them is claimed as shipped.

- **Bilingual replies.** The Agentboxd docs warn that language scoring is checked on English, so other languages get scores that deserve less trust. v1.5 builds the gate: non-English mail is held for a human unless `ai.enriched_at` is set or a person released it. Still open: send a real Spanish reply through the live Agentboxd inbox and confirm the score. The Spanish summary is a fixed word map, not a translator, and the screen says so.
- **Attachments.** Check whether the enriched webhook includes attachment metadata and whether the agent key can read a PDF. If it cannot, the next step is a manual upload in the dashboard, not an email attachment. Confirm the limits before building a denial-letter parser.
- **Calendar and reminders.** Check whether a calendar path exists without new credentials. If it does not, keep it as a plan. A calendar claim in the demo that cannot work on the live URL costs more than it adds.
- **Voice.** Check the real microphone path on the demo device. Do the 10-minute spike first. Voice is a nice layer, not a reason to rebuild the inbox loop.
- **Accounts and roles.** Decide whether per-caregiver login is needed for judging or only for production. A login that pretends to be secure is worse than no login. The current demo has one caregiver and no accounts on purpose.
- **Measure the estimate.** Done in v1.4: the weekly digest now prints real counts from the audit log beside the time-back estimate. The estimate still has no measured input, so it stays labeled as an estimate.

## Links

- Live demo: [LIVE_DEPLOYXA_URL]
- GitHub: [PUBLIC_GITHUB_URL]
- 60-second film: [VIDEO_URL]
- Dossier PDF: `submission/Advocate-GenHacks-2026.pdf`
- One-pager PDF: `submission/Advocate-One-Pager.pdf`

## Team

[TEAM MEMBER NAMES AND ROLES — add every team member on Devpost.]

---

## Gallery images (upload in this order)

1. `assets/brand/png/devpost-banner-1920x1080.png` — hero
2. `submission/assets/png/before-after.png` — jargon in, plain English out
3. `submission/assets/png/architecture.png` — system + security architecture
4. `submission/assets/png/dashboard-real-1920.png` — real dashboard capture (production build, demo scenario)
5. `submission/assets/png/dashboard-real-phone.png` — real mobile capture (390px)
6. `docs/assets/demo-translate.gif` — reply translated to plain English with next step
7. `docs/assets/demo-blocked.gif` — blocked phishing card
8. `submission/assets/png/dashboard-staged-reply.png` — plain-English reply moment (film still)
9. `submission/assets/png/dashboard-staged-blocked.png` — security beat (film still)
10. `submission/assets/png/stat-1.png` … `stat-4.png` — sourced stat cards

Full-page capture: `docs/assets/screenshots/dashboard-full.png`.

## Video script reminder

The uploaded video should show: the goal → draft → approve loop, the translated reply with a next step, the blocked phishing card, and the close card with the real live URL and repo URL. Re-render `video/render_film.py` after filling `video/render_config.json` so the close card is accurate.
