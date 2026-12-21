# Competitor research — caregiver & healthcare AI agents (Dec 21, 2026)

## What we could check

- **GenHacks Devpost gallery:** not published at research time
  ("The hackathon managers haven't published this gallery yet"). No
  GenHacks-specific competitor list was available to study.
- **Similar public Devpost projects** in healthcare admin / caregiving
  agents were reviewed at the feature level. Names seen in that space
  include ClinicalFlow, Care ON, Nuru Health, CareLoop, and FrontDesk.
  These are outside GenHacks; use them as design references, not as
  claims about the GenHacks field.

## Patterns that keep showing up

| Pattern | What similar projects do | What Advocate does |
|---|---|---|
| Human always decides | A person approves any outbound action | Every email waits in **Pending approval**; nothing sends without a click. Pause is a real kill switch. |
| Plain-language layer | Translate clinical or insurance text | **Translate, never diagnose.** Every reply gets a one-sentence summary and a concrete **Next step**. |
| Shared record | A timeline or history for the family | Append-only **Activity timeline** plus a downloadable plain-text **Care log** (blocked bodies never included). |
| Jargon support | Glossary or explainer | Built-in **Plain-English glossary** for prior auths, EOBs, formularies, and appeals. |
| Safe handling of bad input | Filter or flag suspicious content | Two independent layers: **Agentboxd security labels** (`ai:phishing`, `ai:injection-risk`, `local:injection-risk`, `ai:urgent`, `ai:needs-human`, `ai:auto-reply`) and an in-app security gate. Hostile bodies are never read or stored. |
| Urgency handling | Alert the user | **Urgent escalation** is checked first. Clinical urgency is shown **verbatim** with a call-doctor-or-911 message. `ai:urgent` short-circuits before translation. |

## Gaps we chose to close

1. **Editable drafts.** Most approval queues only allow approve or reject.
   Advocate lets the caregiver fix the subject, summary, or body before
   sending, and logs the edit.
2. **Suggested follow-up with guardrail.** When a reply needs a reply,
   Advocate drafts one, marks it "Suggested follow-up", and sends it back
   to the approval queue. It never drafts a reply to an `ai:auto-reply`
   address, so two bots cannot loop.
3. **Next-step guidance.** A translated reply is not useful if the
   caregiver still has to guess what to do. Every translated reply
   carries a `next_step`.
4. **Action-needed without losing the reply.** Replies with
   `action_needed=True` stay in the feed with an "Action Needed" badge
   instead of disappearing into a generic "Needs review" pile.
5. **Auditability.** Every goal, draft, edit, approval, discard, reply,
   alert, block, and human-review hold is recorded in the activity
   timeline and the care-log export.
6. **One-click judge demo.** `Load demo scenario` fills every dashboard
   section with a realistic caregiving case. No API keys are needed.
7. **Urgency label fast path.** An Agentboxd `ai:urgent` label escalates
   the message before any LLM translation call.

## Sponsor tools

The GenHacks page listed one sponsor prize at research time: **Best Use
of Deployxa**. Deployxa is supported by the single-service `Dockerfile`
and deployment notes in the README. **Agentboxd** is the inbox and
security layer the product depends on; it is used as core
infrastructure, not treated as a listed prize. No other sponsor prize
was listed on the page.
