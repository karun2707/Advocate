# Advocate — AI healthcare admin for caregivers

An AI agent with its own real email inbox that handles healthcare
administration for caregivers: prior authorizations, refill chases,
appointment confirmations, and records releases. Every outbound email is
gated by human approval. Every inbound email is screened for phishing and
prompt-injection before the agent ever sees it. **Translate, never diagnose.**

> Framing: an adult child managing care for an aging parent.
> Inbox: `advocate-dad@agents.agentboxd.com`

Full plan, stats, API reference, and Devpost copy live in [`docs/`](docs/).

## Run (Phase 1)

```bash
# backend
pip install -r backend/requirements.txt
uvicorn backend.main:app --host 0.0.0.0 --port 8000

# frontend (separate terminal)
cd frontend && npm install && npm run dev   # http://localhost:5173
```

Copy `.env.example` to `.env` and fill in your keys first. The backend loads
the single root-level `.env`; Vite only reads `VITE_*` variables.

## Layout

```
backend/   FastAPI app (main.py), agent loop (agent.py), LLM wrapper (llm.py),
           Agentboxd client (agentboxd_client.py), prompts (prompts.py),
           data models (models.py)
frontend/  React + Vite dashboard (full dashboard is Phase 4)
docs/      master plan, verified stats, API reference, Devpost copy
```

## Build plan

| Date | Phase | Done when |
|---|---|---|
| Dec 21 | 0 — Accounts, 1 — Backend Foundation | Inbox live, test send/receive works, repo initialized |
| Dec 22 | 2 — Agent Loop (MVP) | goal → draft → approve → send → reply → plain English |
| Dec 23 | 3 — Security Layer, 4 — Dashboard | Injection test hits Blocked log; 5 dashboard sections live |
| Dec 24 | 5 — MedGemma (stretch), 6 — Deploy | Live HTTPS URL; MedGemma dropped if not done by 5 PM |
| Dec 25 | 7 — Demo Video, 8 — Devpost draft | Video uploaded, Devpost page complete |
| Dec 26 noon EST | 8 — Final Submit | Submitted with 5-hour buffer |
