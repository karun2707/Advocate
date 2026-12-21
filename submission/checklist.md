# Devpost submission checklist — GenHacks (deadline Dec 26, 2026, 5:00 PM EST)

Submit by **Dec 26 noon EST** (5-hour buffer). Copy blocks: `devpost-copy.md`.

## Fields

- [ ] Project name: **Advocate**
- [ ] Elevator pitch pasted from devpost-copy.md (174 characters, under the 200 limit)
- [ ] **Track: Healthcare & Environmental** (choose exactly one on Devpost)
- [ ] Demo video URL pasted — YouTube (unlisted OK) or Vimeo, **embedding ON**
- [ ] Try-it link: live Deployxa URL resolves (open in incognito, full flow works)
- [ ] Code link: **public** GitHub repo (test in incognito — logged-out view works)
- [ ] Built With tags match devpost-copy.md (MedGemma only if live)
- [ ] Upload file: `submission/Advocate-GenHacks-Submission-Pack.zip` (both PDFs, about 1.4 MB; under the 35 MB limit). Use `Advocate-GenHacks-2026.pdf` directly if one file is allowed.
- [ ] Gallery images uploaded in order: banner, before-after, architecture, dashboard-real-1920, dashboard-real-phone, demo-translate.gif, demo-blocked.gif, staged reply/blocked, stat cards
- [ ] New features shown in the preview: editable drafts, next-step boxes, activity timeline, care-log download, one-click demo scenario, plain-English glossary, "Why this draft" reasoning trace, review-risk badges, Agentboxd labels on replies, "What Advocate did (last 7 days)" digest, audit JSON download
- [ ] Project thumbnail set (use `assets/brand/png/og-dark-1200x630.png` if Devpost asks)
- [ ] **Every team member added** (names/emails): [FILL IN]
- [ ] Sponsor opt-ins checked on the submit form (GenHacks page currently lists only **Best Use of Deployxa** — Agentboxd/OpenDesign are not listed as prizes)

## Before you hit submit

- [ ] Video final render used the REAL live URL + repo URL: set them in
      `video/render_config.json`, re-run `python video/make_audio.py && python video/render_film.py`,
      re-upload, confirm the close card (last 8s) shows real URLs — not the fallback line.
- [ ] If real screen capture replaced the reconstruction: confirm `video/CREDITS.md` updated.
- [ ] Demo video embeds and plays inside the Devpost preview (not just on YouTube).
- [ ] Click every link in the preview: live URL, repo, video, sponsor sites.
- [ ] `python -m pytest -q` passes (25 tests), `python -m compileall -q backend` passes, and `cd frontend && npm run build` passes on the exact commit you submit. The GitHub Actions CI workflow should be green on that commit.
- [ ] In demo mode, the live URL's **Load demo scenario** button fills every section; test **Edit**, **Approve**, **Download care log**, and **Pause Advocate** on the deployed instance.
- [ ] If deployed against real keys, do one real inbox round-trip before judging; do not leave `DEMO_TOOLS=1` on a live inbox unless intended.
- [ ] Stats read-back against `docs/impact-stats.md` (no paraphrase drift, no banned composite stat).
- [ ] No secrets, API keys, or real patient data anywhere in repo, screenshots, or video frames.
- [ ] `.env` is NOT committed; `.env.example` has all keys blank.

## After submitting

- [ ] Keep the Deployxa deployment + Agentboxd inbox alive through judging (Jan 7).
- [ ] Do not rotate keys or pause the inbox during judging.
- [ ] Screenshot the submitted Devpost page for your records.

## Judge-proofing (30 seconds each)

- [ ] Can a stranger state the one-sentence idea after the video? ("AI agent with its own inbox does the healthcare paperwork; you approve every email.")
- [ ] Is the security beat visible (Blocked log, "agent never saw this") in both film and gallery?
- [ ] Does the live URL load the dashboard header with `advocate-dad@homingbox.net`?
- [ ] Do the v1.1 features work on the live URL: editable draft saves, Next step box shows on the action-needed reply, Activity timeline lists events, care log downloads, glossary visible?
- [ ] Do the v1.2 features work on the live URL: demo seed shows weekly summary, tasks, care profile, care team, appeals panel; denial decoder returns a result; "Draft nudge" adds a pending draft; timeline shows "Chain verified"; search filters replies; print summary opens a clean sheet?
- [ ] Do the v1.3 features work on the live URL: each draft shows a review-risk badge and a "Why this draft looks like this" panel; editing a draft adds an SSN-looking string turns the badge high and fails a check; replies show risk badges and Agentboxd label chips; weekly summary lists "What Advocate did (last 7 days)" and the time-back estimate with its basis; "Download audit log" saves a valid JSON file; blocking `/api/*` and reloading shows the friendly error state and Try again recovers?
