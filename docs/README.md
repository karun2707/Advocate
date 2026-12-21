# Advocate — Documentation

**Advocate** is an AI agent with its own real email inbox that handles
healthcare administration for caregivers — chasing prior authorizations,
refill requests, appointment confirmations, and records releases — translating
every dense reply into plain language, with every outbound email gated by
human approval and every inbound email screened for phishing and
prompt-injection before the agent ever sees it.

> Framing: an adult child managing care for an aging parent.
> Inbox: `advocate-dad@agents.agentboxd.com`
> Hard scope: **translate, never diagnose; escalate urgency verbatim.**

## What's in this folder

| File | Contents |
|---|---|
| `master-plan.md` | The complete end-to-end build plan — 9 phases, every sub-phase named |
| `impact-stats.md` | Every stat verified against primary sources (KFF, AMA, UAB/JAMA Oncology) |
| `system-prompt.md` | The hardened 6-rule system prompt (locked) |
| `agentboxd-api.md` | Verified Agentboxd API reference — endpoints, labels, security model |
| `devpost-description.md` | Ready-to-paste Devpost project description |
| `demo-beat-sheet.md` | 3-minute demo video beat sheet + demo data to pre-stage |
| `verification-report.md` | Platform verification: Agentboxd, Deployxa, MedGemma 2 |

## Decisions locked (Dec 21)

- **Framing:** Caregiver (adult child → aging parent)
- **Model:** Multi-provider — Claude (primary), Gemini (free fallback), Ollama/MedGemma (stretch). One env var to switch.
- **Dashboard:** React (Vite)
- **MedGemma:** Accept HAI-DEF terms today; stretch goal, hard cutoff Dec 24 5 PM

## Timeline

| Date | Phase | Done when |
|---|---|---|
| Dec 21 | 0 — Accounts, 1 — Backend Foundation | Inbox live, test send/receive works, repo initialized |
| Dec 22 | 2 — Agent Loop (MVP) | Full cycle: goal → draft → approve → send → reply → plain English |
| Dec 23 | 3 — Security Layer, 4 — Dashboard | Injection test hits Blocked log; all 5 dashboard sections live |
| Dec 24 | 5 — MedGemma (stretch), 6 — Deploy | Live HTTPS URL working; MedGemma dropped if not done by 5 PM |
| Dec 25 | 7 — Demo Video, 8 — Devpost draft | Video uploaded, Devpost page complete |
| Dec 26 noon EST | 8 — Final Submit | Submitted with 5-hour buffer (10:30 PM IST) |
