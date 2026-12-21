# Devpost Project Description (Ready to Paste)

**Headline:** Advocate — AI-powered healthcare admin for caregivers

**Tagline:** Your aging parent's insurance denials, refill chases, and records
requests — handled by an AI agent with its own email inbox, while you sleep.

---

## The Problem

69% of insured adults say prior authorizations are burdensome, and 34% call it
their single biggest healthcare burden — more than bill confusion, appointment
access, or finding in-network providers combined.

Nearly half (47%) of insured adults say they have had a service, treatment, or
medication either denied or delayed in the past two years — rising to 57%
among those with a chronic condition.

Physicians and their staff already spend 13 hours per week completing prior
authorizations. That burden flows downstream to patients and caregivers. For
an adult child managing an aging parent's care remotely, it means hours on
hold, tracking denial letters, and decoding insurance jargon at 10 PM — with
no support.

---

## What Advocate Does

Advocate is an AI agent with its own real email inbox
(`advocate-dad@agents.agentboxd.com`). The caregiver describes a goal in plain
English — "Dad's pharmacy says the metformin refill needs a prior auth from
his cardiologist. Can you handle this?" — and Advocate:

1. **Drafts** the outbound emails (pharmacy, insurer, provider office) with
   correct administrative language
2. **Waits** for caregiver approval before sending anything
3. **Monitors** the inbox for replies
4. **Translates** every reply into plain English — removing jargon, flagging
   urgency, never diagnosing
5. **Blocks** any inbound email that scores as phishing or prompt-injection
   before the agent ever sees its content

---

## Why It Needed Its Own Inbox

A real email identity means: pharmacies and insurers receive mail from a
consistent, authenticated address. Replies thread correctly. SPF/DKIM/DMARC
authentication is handled by Agentboxd's infrastructure. And critically —
every inbound message passes through an AI security scoring layer before the
agent reads it, so a malicious "ignore previous instructions" payload in a
fake insurance reply can't hijack the agent.

---

## Safety Design

The agent operates under strict rules it cannot override: translate but never
diagnose, present every draft for human approval before sending, and
immediately escalate any hint of clinical urgency to the caregiver with
"contact the patient's doctor or call 911 now." The human is never out of
the loop.

---

## Navigation Works — At Scale

UAB's patient navigation program (CMS-funded, published in JAMA Oncology)
generated $19 million per year in savings for a total of $57 million,
including a 55% reduction in hospitalizations and a 29% reduction in ER visits
in the navigated patient population. Advocate applies the same principle —
guided navigation through the administrative maze — with AI instead of a
full-time human navigator.

---

## Tech Stack

| Component | Tool |
|---|---|
| Agent brain | Claude API (primary), Gemini free tier (fallback), MedGemma E4B via Ollama (stretch) |
| Email inbox + security | Agentboxd |
| Dashboard | React / Vite |
| Backend | Python / FastAPI |
| Hosting | Deployxa (live HTTPS, auto TLS) |
| Demo video | OBS Studio + OpenDesign/OpenMotion |
